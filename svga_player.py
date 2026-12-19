# Real SVGA player for Kivy (SVGA 1.x: zip with movie.spec JSON + PNG images).
# Every sprite is drawn on the GPU with its own matrix each frame, like the SVGA
# players in the big voice-chat apps - smooth and sharp at any size.
# Files come from our own server (GitHub "svga/" folder) and are cached on the phone.
import io
import json
import os
import threading
import traceback
import zipfile

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, MatrixInstruction, PopMatrix, PushMatrix, Rectangle
from kivy.graphics.transformation import Matrix
from kivy.uix.widget import Widget

SERVER = "https://raw.githubusercontent.com/hness028-blip/Voice-chat-app/main/svga/"
_MOVIES = {}        # name -> Movie
_LOADING = {}       # name -> [callbacks]


def cache_dir():
    try:
        from kivy.app import App
        d = os.path.join(App.get_running_app().user_data_dir, "svga")
    except Exception:
        d = os.path.join(os.getcwd(), ".svga_cache")
    os.makedirs(d, exist_ok=True)
    return d


def local_path(name):
    for p in (os.path.join("assets", "svga", name + ".svga"), os.path.join("svga", name + ".svga"),
              os.path.join(cache_dir(), name + ".svga")):
        if os.path.exists(p) and os.path.getsize(p) > 100:
            return p
    return None


class Movie:
    """Built in two steps so the app never freezes:
    1) parse(): unzip + read movie.spec in a background thread,
    2) textures are made on the main thread a few per frame (no big jank)."""

    def __init__(self, spec, pngs):
        m = spec["movie"]
        self.w, self.h = m["viewBox"]["width"], m["viewBox"]["height"]
        self.fps = m.get("fps", 20) or 20
        self.frames = m.get("frames", 1) or 1
        self.tex = {}
        self._pngs = pngs
        self.sprites = [(s.get("imageKey"), s.get("frames", [])) for s in spec.get("sprites", [])]

    @staticmethod
    def parse(raw):
        z = zipfile.ZipFile(io.BytesIO(raw))
        spec = json.loads(z.read("movie.spec"))
        names = set(z.namelist())
        pngs = []
        for k, fn in spec.get("images", {}).items():
            fn = fn if fn in names else fn + ".png"
            if fn in names:
                pngs.append((k, z.read(fn)))
        return spec, pngs

    def make_textures(self, done, per_frame=3):
        def step(dt):
            n = 0
            while self._pngs and n < per_frame:
                k, data = self._pngs.pop()
                try:
                    self.tex[k] = CoreImage(io.BytesIO(data), ext="png", mipmap=True).texture
                except Exception:
                    traceback.print_exc()
                n += 1
            if self._pngs:
                Clock.schedule_once(step, 0)
            else:
                done()
        step(0)


def _fire(name):
    for cb in _LOADING.pop(name, []):
        try:
            cb(_MOVIES.get(name))
        except Exception:
            traceback.print_exc()


def _ready(name, parsed):
    if not parsed:
        return _fire(name)
    try:
        mv = Movie(*parsed)
    except Exception:
        traceback.print_exc()
        return _fire(name)

    def done():
        _MOVIES[name] = mv
        # keep only the last few decoded movies in memory (rest stay on the phone)
        while len(_MOVIES) > 24:
            _MOVIES.pop(next(iter(_MOVIES)))
        _fire(name)
    mv.make_textures(done)


def _download(name):
    import ssl
    import urllib.request
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = None
    with urllib.request.urlopen(SERVER + name + ".svga", timeout=25, context=ctx) as r:
        raw = r.read()
    tmp = os.path.join(cache_dir(), name + ".part")
    with open(tmp, "wb") as f:
        f.write(raw)
    os.replace(tmp, os.path.join(cache_dir(), name + ".svga"))
    return raw


def get(name, cb):
    """cb(movie or None). Loads from the app, the phone cache, or our server.
    All file work happens in a background thread."""
    if name in _MOVIES:
        _MOVIES[name] = _MOVIES.pop(name)      # most recently used goes last
        return cb(_MOVIES[name])
    if name in _LOADING:
        _LOADING[name].append(cb)
        return
    _LOADING[name] = [cb]
    p = local_path(name)

    def run():
        parsed = None
        try:
            if p:
                with open(p, "rb") as f:
                    raw = f.read()
            else:
                raw = _download(name)
            parsed = Movie.parse(raw)
        except Exception as e:
            print("svga load failed", name, e)
        Clock.schedule_once(lambda dt: _ready(name, parsed))
    threading.Thread(target=run, daemon=True).start()


def is_ready(name):
    return name in _MOVIES or local_path(name) is not None


_PREFETCHING = set()


def prefetch(names):
    """Download files to the phone in the background (one at a time) without
    decoding them, so the first play starts instantly and memory stays low."""
    todo = [n for n in names if not is_ready(n) and n not in _PREFETCHING]
    if not todo:
        return
    _PREFETCHING.update(todo)

    def run():
        for n in todo:
            try:
                if local_path(n) is None:
                    _download(n)
            except Exception as e:
                print("svga prefetch failed", n, e)
            _PREFETCHING.discard(n)
    threading.Thread(target=run, daemon=True).start()


def warm(names):
    """Decode files that are already on the phone (e.g. when a room opens)."""
    for n in names:
        if n not in _MOVIES and n not in _LOADING and local_path(n):
            get(n, lambda m: None)


class SvgaView(Widget):
    """Plays an SVGA movie scaled to fit (contain) inside the widget.
    loops=0 -> forever. on_end called after the last loop."""

    def __init__(self, name, loops=0, on_end=None, on_fail=None, **kw):
        super().__init__(**kw)
        self.name_ = name
        self.loops = loops
        self.on_end = on_end
        self.on_fail = on_fail
        self.movie = None
        self.i = 0
        self.done_loops = 0
        self.ev = None
        self.items = []
        self.bind(pos=self._layout, size=self._layout)
        get(name, self._got)

    def _got(self, mv):
        if mv is None:
            if self.on_fail:
                self.on_fail(self)
            return
        self.movie = mv
        self.canvas.clear()
        with self.canvas:
            PushMatrix()
            self.base = MatrixInstruction()
            for key, frames in mv.sprites:
                tex = mv.tex.get(key)
                PushMatrix()
                col = Color(1, 1, 1, 0)
                mi = MatrixInstruction()
                rect = Rectangle(texture=tex, size=(1, 1),
                                 tex_coords=(0, 0, 1, 0, 1, 1, 0, 1))   # loaded textures are already flipped
                PopMatrix()
                self.items.append((frames, col, mi, rect, tex is not None))
            PopMatrix()
        self._layout()
        self._draw()
        self.t = 0.0
        self.ev = Clock.schedule_interval(self._tick, 0)   # every screen frame

    def _layout(self, *a):
        mv = self.movie
        if not mv:
            return
        s = min(self.width / float(mv.w), self.height / float(mv.h))
        ox = self.x + (self.width - mv.w * s) / 2.0
        oy = self.y + (self.height - mv.h * s) / 2.0 + mv.h * s
        # SVGA space (y down) -> widget space (y up)
        m = Matrix()
        m.set(flat=[s, 0, 0, 0,
                    0, -s, 0, 0,
                    0, 0, 1, 0,
                    ox, oy, 0, 1])
        self.base.matrix = m

    def _draw(self):
        i = self.i
        for frames, col, mi, rect, ok in self.items:
            f = frames[i] if i < len(frames) else {}
            a = f.get("alpha", 0) if ok else 0
            col.a = a
            if a <= 0.003:
                continue
            L = f.get("layout", {})
            t = f.get("transform", {})
            m = Matrix()
            m.set(flat=[t.get("a", 1), t.get("b", 0), 0, 0,
                        t.get("c", 0), t.get("d", 1), 0, 0,
                        0, 0, 1, 0,
                        t.get("tx", 0), t.get("ty", 0), 0, 1])
            mi.matrix = m
            rect.pos = (L.get("x", 0), L.get("y", 0))
            rect.size = (L.get("width", 0), L.get("height", 0))

    def _tick(self, dt):
        if not self.get_parent_window():
            if self.ev:
                self.ev.cancel()
            return False
        # follow real time: smooth at 60 Hz, and skips frames instead of slowing down
        self.t += min(dt, 0.25)
        i = int(self.t * self.movie.fps)
        if i == self.i:
            return
        if i >= self.movie.frames:
            self.done_loops += i // self.movie.frames
            if self.loops and self.done_loops >= self.loops:
                self.ev.cancel()
                if self.on_end:
                    self.on_end(self)
                elif self.parent:
                    self.parent.remove_widget(self)
                return False
            self.t -= (i // self.movie.frames) * self.movie.frames / float(self.movie.fps)
            i = i % self.movie.frames
        self.i = i
        self._draw()

    def stop(self):
        if self.ev:
            self.ev.cancel()

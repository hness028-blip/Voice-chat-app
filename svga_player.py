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
    def __init__(self, raw):
        z = zipfile.ZipFile(io.BytesIO(raw))
        d = json.loads(z.read("movie.spec"))
        m = d["movie"]
        self.w, self.h = m["viewBox"]["width"], m["viewBox"]["height"]
        self.fps = m.get("fps", 20) or 20
        self.frames = m.get("frames", 1) or 1
        names = set(z.namelist())
        self.tex = {}
        for k, fn in d.get("images", {}).items():
            fn = fn if fn in names else fn + ".png"
            if fn in names:
                ci = CoreImage(io.BytesIO(z.read(fn)), ext="png", mipmap=True)
                self.tex[k] = ci.texture
        self.sprites = [(s.get("imageKey"), s.get("frames", [])) for s in d.get("sprites", [])]


def _ready(name, raw, err=None):
    cbs = _LOADING.pop(name, [])
    if raw:
        try:
            _MOVIES[name] = Movie(raw)
        except Exception:
            traceback.print_exc()
    for cb in cbs:
        try:
            cb(_MOVIES.get(name))
        except Exception:
            traceback.print_exc()


def get(name, cb):
    """cb(movie or None). Loads from the app, the phone cache, or our server."""
    if name in _MOVIES:
        return cb(_MOVIES[name])
    if name in _LOADING:
        _LOADING[name].append(cb)
        return
    _LOADING[name] = [cb]
    p = local_path(name)
    if p:
        with open(p, "rb") as f:
            raw = f.read()
        return _ready(name, raw)

    def run():
        raw = None
        try:
            import ssl
            import urllib.request
            try:
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ctx = None
            with urllib.request.urlopen(SERVER + name + ".svga", timeout=25, context=ctx) as r:
                raw = r.read()
            with open(os.path.join(cache_dir(), name + ".svga"), "wb") as f:
                f.write(raw)
        except Exception as e:
            print("svga download failed", name, e)
        Clock.schedule_once(lambda dt: _ready(name, raw))
    threading.Thread(target=run, daemon=True).start()


def is_ready(name):
    return name in _MOVIES or local_path(name) is not None


def prefetch(names):
    for n in names:
        if not is_ready(n):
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
                                 tex_coords=(0, 1, 1, 1, 1, 0, 0, 0))
                PopMatrix()
                self.items.append((frames, col, mi, rect, tex is not None))
            PopMatrix()
        self._layout()
        self._draw()
        self.ev = Clock.schedule_interval(self._tick, 1.0 / mv.fps)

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
        self.i += 1
        if self.i >= self.movie.frames:
            self.i = 0
            self.done_loops += 1
            if self.loops and self.done_loops >= self.loops:
                self.ev.cancel()
                if self.on_end:
                    self.on_end(self)
                elif self.parent:
                    self.parent.remove_widget(self)
                return False
        self._draw()

    def stop(self):
        if self.ev:
            self.ev.cancel()

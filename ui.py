# Small building blocks used by every screen: colors, rounded cards,
# buttons, pictures with text, progress bars and the spinning picture.
from kivy.animation import Animation
from kivy.graphics import (Color, Ellipse, Line, PopMatrix, PushMatrix,
                           Rotate, RoundedRectangle, Scale)
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

# ---------- light, cute themes (user picks one in Settings) ----------
THEMES = {
    # VIBE WORLD default: deep navy/purple, glass cards, purple -> pink accents
    "Vibe Purple": {"bg": (0.055, 0.035, 0.15), "main": (0.70, 0.33, 1.00),
                    "soft": (0.24, 0.17, 0.46, 0.85), "two": (1.00, 0.36, 0.70),
                    "card": (0.22, 0.16, 0.46, 0.50), "text": (0.98, 0.97, 1.0),
                    "sub": (0.76, 0.72, 0.92), "edge": (1, 1, 1, 0.22),
                    "panel": (0.11, 0.07, 0.25, 0.98)},
    "Night Gold": {"bg": (0.04, 0.045, 0.10), "main": (0.96, 0.72, 0.22),
                   "soft": (0.15, 0.16, 0.27), "two": (0.56, 0.36, 0.98),
                   "card": (0.09, 0.10, 0.19), "text": (0.96, 0.96, 1.0),
                   "sub": (0.66, 0.69, 0.82)},
    "Night Purple": {"bg": (0.06, 0.03, 0.12), "main": (0.78, 0.40, 1.00),
                     "soft": (0.18, 0.12, 0.30), "two": (0.98, 0.70, 0.22),
                     "card": (0.11, 0.07, 0.21), "text": (0.97, 0.95, 1.0),
                     "sub": (0.70, 0.64, 0.84)},
    "Night Blue": {"bg": (0.03, 0.06, 0.12), "main": (0.22, 0.75, 1.00),
                   "soft": (0.11, 0.18, 0.30), "two": (0.98, 0.72, 0.22),
                   "card": (0.07, 0.12, 0.22), "text": (0.95, 0.97, 1.0),
                   "sub": (0.63, 0.72, 0.84)},
    "Neon Pink": {"bg": (0.07, 0.02, 0.09), "main": (1.00, 0.30, 0.70),
                  "soft": (0.22, 0.08, 0.24), "two": (0.30, 0.85, 1.00),
                  "card": (0.13, 0.05, 0.16), "text": (1.0, 0.95, 0.98),
                  "sub": (0.80, 0.62, 0.78)},
    "Galaxy":    {"bg": (0.03, 0.02, 0.08), "main": (0.55, 0.45, 1.00),
                  "soft": (0.14, 0.11, 0.30), "two": (1.00, 0.45, 0.75),
                  "card": (0.08, 0.06, 0.20), "text": (0.96, 0.95, 1.0),
                  "sub": (0.68, 0.66, 0.88)},
    "Ruby":      {"bg": (0.08, 0.02, 0.04), "main": (1.00, 0.28, 0.35),
                  "soft": (0.25, 0.08, 0.12), "two": (1.00, 0.78, 0.30),
                  "card": (0.15, 0.04, 0.08), "text": (1.0, 0.95, 0.95),
                  "sub": (0.82, 0.62, 0.66)},
    "Emerald Night": {"bg": (0.02, 0.07, 0.06), "main": (0.20, 0.95, 0.65),
                      "soft": (0.07, 0.20, 0.17), "two": (0.98, 0.80, 0.25),
                      "card": (0.04, 0.13, 0.11), "text": (0.94, 1.0, 0.97),
                      "sub": (0.60, 0.80, 0.74)},
    "Ocean":    {"bg": (0.955, 0.975, 1.00), "main": (0.16, 0.45, 0.90), "soft": (0.86, 0.92, 1.00),
                 "two": (0.05, 0.70, 0.75)},
    "Royal":    {"bg": (0.965, 0.96, 1.00), "main": (0.36, 0.27, 0.85), "soft": (0.90, 0.88, 1.00),
                 "two": (0.95, 0.65, 0.10)},
    "Emerald":  {"bg": (0.95, 0.99, 0.97), "main": (0.07, 0.62, 0.45), "soft": (0.84, 0.95, 0.90),
                 "two": (0.16, 0.45, 0.90)},
    "Sunset":   {"bg": (1.00, 0.975, 0.95), "main": (0.95, 0.45, 0.15), "soft": (1.00, 0.90, 0.82),
                 "two": (0.36, 0.27, 0.85)},
    "Teal":     {"bg": (0.95, 0.985, 0.99), "main": (0.03, 0.55, 0.62), "soft": (0.83, 0.94, 0.96),
                 "two": (0.95, 0.65, 0.10)},
}
DEFAULT_THEME = "Vibe Purple"


class C:
    """Current colors. Theme.apply() fills these in."""
    bg = main = soft = two = (1, 1, 1)
    card = (1, 1, 1)
    text = (0.23, 0.21, 0.31)
    sub = (0.52, 0.50, 0.60)
    gold = (1.00, 0.76, 0.25)
    mint = (0.37, 0.83, 0.71)
    red = (1.00, 0.42, 0.45)
    white = (1, 1, 1)
    edge = (0.86, 0.66, 0.26)
    panel = (1, 1, 1)

    @staticmethod
    def apply(name):
        t = THEMES.get(name, THEMES[DEFAULT_THEME])
        C.bg, C.main, C.soft, C.two = t["bg"], t["main"], t["soft"], t["two"]
        C.card = t.get("card", (1, 1, 1))
        C.text = t.get("text", (0.23, 0.21, 0.31))
        C.sub = t.get("sub", (0.52, 0.50, 0.60))
        C.edge = t.get("edge", (0.86, 0.66, 0.26))
        C.panel = t.get("panel", C.card)


C.apply(DEFAULT_THEME)


def rgba(c, a=None):
    if a is None:
        a = c[3] if len(c) > 3 else 1.0
    return (c[0], c[1], c[2], a)


def hexc(c):
    return "%02x%02x%02x" % tuple(int(v * 255) for v in c[:3])


_GLOSS = None


def _gloss():
    """A soft vertical light: gentle shine at the top, slight shade at the bottom,
    nothing in the middle - so there is no hard 'two colours' split line."""
    global _GLOSS
    if _GLOSS is None:
        from kivy.graphics.texture import Texture
        n = 64
        buf = bytearray()
        for y in range(n):                       # y = 0 is the bottom row
            f = y / float(n - 1)
            if f < 0.40:
                a = 0.22 * (1 - f / 0.40) ** 1.6
                buf += bytes((0, 0, 0, int(a * 255)))
            elif f > 0.50:
                a = 0.20 * ((f - 0.50) / 0.50) ** 1.8
                buf += bytes((255, 255, 255, int(a * 255)))
            else:
                buf += bytes((255, 255, 255, 0))
        t = Texture.create(size=(1, n), colorfmt="rgba")
        t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        t.mag_filter = t.min_filter = "linear"
        _GLOSS = t
    return _GLOSS


def round_bg(widget, color, radius=dp(18), shadow=False, line=None, depth=False):
    """Give any widget a rounded colored background (and optional soft shadow).
    A see-through colour (alpha ~0) gets no shine, edge or shadow at all, so no
    stray lines show on the screen."""
    base = rgba(color) if len(color) == 3 else tuple(color)
    clear = base[3] < 0.05
    if not line and 0.05 <= base[3] < 0.95:        # glass: a soft light border all round
        line = (1, 1, 1, 0.22)
    with widget.canvas.before:
        if shadow and not clear:
            sc = Color(0.45, 0.35, 0.55, 0.08)
            sr = RoundedRectangle(radius=[radius])
        if not depth and shadow:                   # cards get a 3D edge too
            depth = True
        depth = depth and not clear
        if depth:                                  # 3D: a darker edge under the button
            dc = Color(base[0] * 0.55, base[1] * 0.55, base[2] * 0.55, base[3])
            dr = RoundedRectangle(radius=[radius])
        col = Color(*base)
        rr = RoundedRectangle(radius=[radius])
        hl_c = Color(1, 1, 1, 0 if clear else 1)                   # smooth shine + shade
        try:
            hl = RoundedRectangle(radius=[radius], texture=_gloss())
        except Exception:
            hl = RoundedRectangle(radius=[radius])
            hl_c.a = 0
        gl_c = Color(1, 1, 1, 0 if clear else 0.18)                # thin glass edge at the top
        gl = Line(width=dp(1))
        if line:
            lc = Color(*rgba(line))
            ln = Line(width=dp(1.2))

    def upd(*a):
        rr.pos, rr.size = widget.pos, widget.size
        if depth:
            dr.pos = (widget.x, widget.y - dp(3.5))
            dr.size = widget.size
        big = widget.height > dp(240)              # big panels: very soft light
        a = col.rgba[3]
        hl_c.a = 0 if a < 0.05 else (0.45 if big else 1)
        gl_c.a = 0 if a < 0.05 else 0.18
        hl.pos, hl.size = widget.pos, widget.size
        if widget.width > 2 * radius:
            gl.points = [widget.x + radius, widget.top - dp(1.5), widget.right - radius, widget.top - dp(1.5)]
        else:
            gl.points = []
        if shadow and not clear:
            sr.pos = (widget.x, widget.y - dp(3))
            sr.size = widget.size
        if line:
            ln.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, radius)
    widget.bind(pos=upd, size=upd)
    upd()
    widget._bg_color = col
    widget._bg_upd = upd
    return col


class Card(BoxLayout):
    def __init__(self, color=None, radius=dp(20), shadow=True, line=None, **kw):
        kw.setdefault("padding", dp(12))
        kw.setdefault("spacing", dp(8))
        super().__init__(**kw)
        if line is None and sum(C.card[:3]) < 0.8:      # dark theme: thin edge (gold / glass)
            line = C.edge
        round_bg(self, color or C.card, radius, shadow, line)


FONT_K = 1.0             # whole-app font size (0.86 was too small)


_OWNER_COLS = [(0.86, 0.05, 0.18), (0.20, 0.42, 1.0), (0.05, 0.75, 0.42), (0.60, 0.25, 0.95), (0.95, 0.70, 0.05),
               (0.95, 0.15, 0.55), (0.05, 0.68, 0.78), (0.98, 0.42, 0.05), (0.45, 0.30, 1.0), (0.80, 0.05, 0.30)]


def owner_color_hex():
    """Owner name colour: a new random dark-shiny colour every 4 s, blended smoothly,
    with a soft slow shine (7 s)."""
    import time as _t, random as _r, math as _m
    ms = _t.time() * 1000
    hold = 4000.0
    k = int(ms // hold)
    f = (ms % hold) / hold
    f = f * f * (3 - 2 * f)
    def pick(n):
        return _OWNER_COLS[_r.Random(n * 104729 + 7).randrange(len(_OWNER_COLS))]
    a, b = pick(k), pick(k + 1)
    if a == b:
        b = _OWNER_COLS[(_OWNER_COLS.index(a) + 4) % len(_OWNER_COLS)]
    c = [a[i] + (b[i] - a[i]) * f for i in range(3)]
    sh = max(0.0, _m.sin((ms % 7000) / 7000.0 * 2 * _m.pi)) ** 6 * 0.55   # short soft flash
    c = [min(1.0, v + (1 - v) * sh) for v in c]
    return "%02x%02x%02x" % tuple(int(v * 255) for v in c)


class Text(Label):
    def __init__(self, text="", size=15, color=None, bold=False, halign="left", wrap=True, **kw):
        kw.setdefault("markup", True)
        super().__init__(text=text, font_size=sp(size * FONT_K), color=rgba(color or C.text),
                         bold=bold, halign=halign, valign="middle", **kw)
        if wrap:
            self.bind(size=lambda *a: setattr(self, "text_size", (self.width, None)))
            self.bind(texture_size=self._fit)
        if "SHUT UP[/color]" in (text or ""):
            from kivy.clock import Clock as _C
            self._own_ev = _C.schedule_interval(self._own_tick, 0.12)

    def _own_tick(self, dt):
        import re as _re
        if self.parent is None and getattr(self, "_own_seen", False):
            self._own_ev.cancel()          # label gone: stop
            return
        if self.parent is not None:
            self._own_seen = True
        self.text = _re.sub(r"\[color=[0-9a-fA-F]{6}\]SHUT UP", "[color=%s]SHUT UP" % owner_color_hex(), self.text)

    def _fit(self, *a):
        if self.size_hint_y is None:
            self.height = max(self.texture_size[1], dp(18))


class Btn(ButtonBehavior, Label):
    """Rounded pill button that gently shrinks when pressed."""

    def __init__(self, text="", color=None, text_color=None, size=15, radius=dp(22), **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(46))
        super().__init__(text=text, font_size=sp(size * FONT_K), bold=True, markup=True,
                         color=rgba(text_color or C.white), halign="center", valign="middle", **kw)
        self.bind(size=lambda *a: setattr(self, "text_size", self.size))
        self._col = round_bg(self, color or C.main, radius, depth=True)

    def on_press(self):
        self.opacity = 0.7

    def on_release(self):
        self.opacity = 1.0

    def set_color(self, c):
        self._col.rgba = rgba(c)
        if getattr(self, "_bg_upd", None):
            self._bg_upd()


class Tile(ButtonBehavior, BoxLayout):
    """Picture on top, text below, on a rounded card."""

    def __init__(self, src, text="", sub="", color=None, img=dp(54), size=13, plain=False, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("padding", dp(8))
        kw.setdefault("spacing", dp(2))
        super().__init__(**kw)
        if plain:                       # only the logo + name, no card colours behind it
            self._col = Color(0, 0, 0, 0)
        else:
            self._col = round_bg(self, color or C.card, dp(18), shadow=True)
        self.image = Image(source=src, size_hint=(1, None), height=img, fit_mode="contain")
        self.add_widget(self.image)
        self.label = Text(text, size, bold=True, halign="center", size_hint_y=None, height=dp(20))
        self.add_widget(self.label)
        if sub:
            self.sub = Text(sub, size - 2, C.sub, halign="center", size_hint_y=None, height=dp(18))
            self.add_widget(self.sub)

    def on_press(self):
        Animation.cancel_all(self, "opacity")
        self.opacity = 0.7

    def on_release(self):
        self.opacity = 1.0

    def set_color(self, c):
        self._col.rgba = rgba(c)
        if getattr(self, "_bg_upd", None):
            self._bg_upd()


class Bar(Widget):
    """Rounded progress bar, value 0..1."""
    value = NumericProperty(0)
    fill = ListProperty([1, 0.5, 0.7, 1])

    def __init__(self, fill=None, back=None, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(10))
        super().__init__(**kw)
        if fill:
            self.fill = rgba(fill)
        with self.canvas:
            Color(*rgba(back or C.soft))
            self._b = RoundedRectangle()
            self._fc = Color(*self.fill)
            self._f = RoundedRectangle()
        self.bind(pos=self._d, size=self._d, value=self._d, fill=self._d)
        self._d()

    def _d(self, *a):
        r = [self.height / 2]
        self._b.pos, self._b.size, self._b.radius = self.pos, self.size, r
        self._fc.rgba = self.fill
        w = max(self.height, self.width * max(0.0, min(1.0, self.value)))
        self._f.pos, self._f.size, self._f.radius = self.pos, (w, self.height), r


class SpinImage(Image):
    """Picture that can turn (angle) and grow (zoom) around its middle."""
    angle = NumericProperty(0)
    zoom = NumericProperty(1)

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            PushMatrix()
            self._rot = Rotate()
            self._sc = Scale()
        with self.canvas.after:
            PopMatrix()
        self.bind(pos=self._u, size=self._u, angle=self._u, zoom=self._u)

    def _u(self, *a):
        self._rot.origin = self.center
        self._rot.angle = self.angle
        self._sc.origin = self.center
        self._sc.x = self._sc.y = self.zoom


class Dot(Widget):
    """A small colored circle (used for sparkles and seat rings)."""

    def __init__(self, color, **kw):
        super().__init__(**kw)
        with self.canvas:
            self._c = Color(*rgba(color) if len(color) == 3 else color)
            self._e = Ellipse()
        self.bind(pos=self._u, size=self._u)
        self._u()

    def _u(self, *a):
        self._e.pos, self._e.size = self.pos, self.size


def fmt(n):
    n = int(n)
    if n >= 1000000:
        return ("%.2fM" % (n / 1e6)).replace(".00M", "M")
    if n >= 10000:
        return ("%.1fK" % (n / 1e3)).replace(".0K", "K")
    return "{:,}".format(n)

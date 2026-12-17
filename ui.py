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
DEFAULT_THEME = "Ocean"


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

    @staticmethod
    def apply(name):
        t = THEMES.get(name, THEMES[DEFAULT_THEME])
        C.bg, C.main, C.soft, C.two = t["bg"], t["main"], t["soft"], t["two"]


C.apply(DEFAULT_THEME)


def rgba(c, a=1.0):
    return (c[0], c[1], c[2], a)


def hexc(c):
    return "%02x%02x%02x" % tuple(int(v * 255) for v in c[:3])


def round_bg(widget, color, radius=dp(18), shadow=False, line=None):
    """Give any widget a rounded colored background (and optional soft shadow)."""
    with widget.canvas.before:
        if shadow:
            sc = Color(0.45, 0.35, 0.55, 0.08)
            sr = RoundedRectangle(radius=[radius])
        col = Color(*rgba(color) if len(color) == 3 else color)
        rr = RoundedRectangle(radius=[radius])
        if line:
            lc = Color(*rgba(line))
            ln = Line(width=dp(1.2))

    def upd(*a):
        rr.pos, rr.size = widget.pos, widget.size
        if shadow:
            sr.pos = (widget.x, widget.y - dp(3))
            sr.size = widget.size
        if line:
            ln.rounded_rectangle = (widget.x, widget.y, widget.width, widget.height, radius)
    widget.bind(pos=upd, size=upd)
    upd()
    widget._bg_color = col
    return col


class Card(BoxLayout):
    def __init__(self, color=None, radius=dp(20), shadow=True, line=None, **kw):
        kw.setdefault("padding", dp(12))
        kw.setdefault("spacing", dp(8))
        super().__init__(**kw)
        round_bg(self, color or C.card, radius, shadow, line)


class Text(Label):
    def __init__(self, text="", size=15, color=None, bold=False, halign="left", wrap=True, **kw):
        kw.setdefault("markup", True)
        super().__init__(text=text, font_size=sp(size), color=rgba(color or C.text),
                         bold=bold, halign=halign, valign="middle", **kw)
        if wrap:
            self.bind(size=lambda *a: setattr(self, "text_size", (self.width, None)))
            self.bind(texture_size=self._fit)

    def _fit(self, *a):
        if self.size_hint_y is None:
            self.height = max(self.texture_size[1], dp(18))


class Btn(ButtonBehavior, Label):
    """Rounded pill button that gently shrinks when pressed."""

    def __init__(self, text="", color=None, text_color=None, size=15, radius=dp(22), **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(46))
        super().__init__(text=text, font_size=sp(size), bold=True, markup=True,
                         color=rgba(text_color or C.white), halign="center", valign="middle", **kw)
        self.bind(size=lambda *a: setattr(self, "text_size", self.size))
        self._col = round_bg(self, color or C.main, radius)

    def on_press(self):
        self.opacity = 0.7

    def on_release(self):
        self.opacity = 1.0

    def set_color(self, c):
        self._col.rgba = rgba(c)


class Tile(ButtonBehavior, BoxLayout):
    """Picture on top, text below, on a rounded card."""

    def __init__(self, src, text="", sub="", color=None, img=dp(54), size=13, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("padding", dp(8))
        kw.setdefault("spacing", dp(2))
        super().__init__(**kw)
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

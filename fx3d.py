# 3D-style effects: a gift that really turns around (edge-on, with thickness), a gold coin
# shower with flipping coins, light rays and a floor shadow. Pure Kivy, no extra packages.
import math
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, PopMatrix, PushMatrix, Rotate, Scale
from kivy.metrics import dp
from kivy.properties import NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image

from ui import Dot, SpinImage

A = "assets/"


class Turner(FloatLayout):
    """A group of pictures that turns around its upright axis like a real object (ry in
    radians), can tilt (angle, degrees) and grow (zoom). Children are drawn inside."""
    ry = NumericProperty(0.0)
    angle = NumericProperty(0.0)
    zoom = NumericProperty(1.0)

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            PushMatrix()
            self._rot = Rotate()
            self._sc = Scale()
        with self.canvas.after:
            PopMatrix()
        self.bind(pos=self._u, size=self._u, ry=self._u, angle=self._u, zoom=self._u)
        self._u()

    def _u(self, *a):
        self._rot.origin = self.center
        self._rot.angle = self.angle
        self._sc.origin = self.center
        c = math.cos(self.ry)
        # never fully flat: keeps a thin edge so thickness stays visible
        self._sc.x = self.zoom * (c if abs(c) > 0.04 else (0.04 if c >= 0 else -0.04))
        self._sc.y = self.zoom


class FlipCoin(Image):
    ph = NumericProperty(0.0)

    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            PushMatrix()
            self._sc = Scale()
        with self.canvas.after:
            PopMatrix()
        self.bind(pos=self._u, size=self._u, ph=self._u)

    def _u(self, *a):
        self._sc.origin = self.center
        self._sc.x = max(0.12, abs(math.cos(self.ph)))
        self._sc.y = 1


def gift3d(fx, source, size, center, thickness=7, spins=1.0, big=False, duration=3.6):
    """Put a turning 3D gift on `fx`. Returns the widgets so the caller can clean up."""
    W = size
    t = Turner(size_hint=(None, None), size=(W, W))
    t.center = center
    t.zoom = 0.05
    t.angle = -20
    # thickness: dark copies stacked behind the front face
    for i in range(thickness, 0, -1):
        k = i / float(thickness)
        back = Image(source=source, size_hint=(None, None), size=(W, W), fit_mode="contain",
                     color=(0.30 + 0.25 * (1 - k), 0.22 + 0.2 * (1 - k), 0.12, 1))
        back.pos = (t.x + dp(1.1) * i, t.y - dp(1.4) * i)
        t.add_widget(back)
    front = Image(source=source, size_hint=(None, None), size=(W, W), fit_mode="contain")
    front.pos = t.pos
    t.add_widget(front)
    t.bind(pos=lambda *a: _follow(t))
    fx.add_widget(t)
    pop = (Animation(zoom=1.18, angle=6, d=0.45, t="out_back") +
           Animation(zoom=1.0, angle=0, d=0.2, t="in_out_sine"))
    # no more flat picture flipping: it floats, rocks gently, breathes and sparkles
    y0 = t.y
    bob = (Animation(y=y0 + dp(16), angle=-5, zoom=1.07, d=0.55, t="in_out_sine") +
           Animation(y=y0, angle=5, zoom=1.0, d=0.55, t="in_out_sine"))
    float_ = bob + bob + (Animation(y=y0 + dp(10), angle=0, zoom=1.05, d=0.4, t="in_out_sine"))
    seq = pop + float_ + Animation(d=0.2) + \
        Animation(y=center[1] + W * 1.2, zoom=0.5, opacity=0, d=0.6, t="in_quad")
    seq.start(t)
    sparkles(fx, center, W)
    return t


def sparkles(fx, center, w, n=14):
    """Little stars that twinkle around the gift while it floats."""
    import random
    for i in range(n):
        st = Image(source=A + "star.png" if __import__("os").path.exists(A + "star.png") else A + "halo.png",
                   size_hint=(None, None), size=(dp(14), dp(14)), opacity=0, color=(1, 0.95, 0.7, 1))
        st.center = (center[0] + random.uniform(-0.6, 0.6) * w, center[1] + random.uniform(-0.5, 0.6) * w)
        fx.add_widget(st)
        dl = random.uniform(0.3, 2.4)
        big = dp(random.uniform(12, 26))
        a = (Animation(d=dl) + Animation(opacity=1, size=(big, big), d=0.25, t="out_quad") +
             Animation(opacity=0, size=(dp(6), dp(6)), d=0.45, t="in_quad"))
        a.bind(on_complete=lambda *x, st=st: st.parent and st.parent.remove_widget(st))
        a.start(st)


def _follow(t):
    # keep stacked layers aligned when the group moves (it floats up at the end)
    kids = list(reversed(t.children))
    n = len(kids) - 1
    for i, ch in enumerate(kids):
        if i < n:
            depth = n - i
            ch.pos = (t.x + dp(1.1) * depth, t.y - dp(1.4) * depth)
        else:
            ch.pos = t.pos


def rays(fx, center, size, color=(1.0, 0.82, 0.35, 0.55)):
    r = SpinImage(source=A + "halo.png", size_hint=(None, None), size=(size, size), opacity=0)
    r.center = center
    r.color = color
    fx.add_widget(r)
    Animation(opacity=1, d=0.35).start(r)
    Animation(angle=-180, d=3.8).start(r)
    Clock.schedule_once(lambda dt: Animation(opacity=0, d=0.5).start(r), 3.0)
    Clock.schedule_once(lambda dt: r.parent and r.parent.remove_widget(r), 3.8)
    return r


def floor_shadow(fx, center, w):
    sh = Dot((0, 0, 0, 0.35), size_hint=(None, None), size=(w * 0.6, dp(16)))
    sh.center = (center[0], center[1] - w * 0.58)
    fx.add_widget(sh)
    a = (Animation(size=(w * 0.25, dp(10)), d=0.65, t="in_out_sine") +
         Animation(size=(w * 0.65, dp(18)), d=0.65, t="in_out_sine"))
    a.repeat = True
    a.start(sh)
    Clock.schedule_once(lambda dt: (Animation.cancel_all(sh), sh.parent and sh.parent.remove_widget(sh)), 3.4)
    return sh


def coin_shower(fx, width, height, n=26):
    """Gold coins that tumble down while flipping like real coins."""
    for i in range(n):
        s = random.uniform(dp(26), dp(46))
        c = FlipCoin(source=A + "coin.png", size_hint=(None, None), size=(s, s))
        c.center = (random.uniform(0, width), height + s)
        c.opacity = 0
        fx.add_widget(c)
        delay = random.uniform(0, 0.9)
        dur = random.uniform(1.3, 2.2)
        fall = Animation(center_y=-s, d=dur, t="in_quad") & \
            Animation(ph=random.uniform(10, 22), d=dur) & Animation(opacity=1, d=0.01)
        fall.bind(on_complete=lambda an, w: w.parent and w.parent.remove_widget(w))
        Clock.schedule_once(lambda dt, f=fall, w=c: f.start(w), delay)


def sparkle_burst(fx, center, radius, colors, count=18):
    for i in range(count):
        d = Dot(random.choice(colors), size_hint=(None, None), size=(dp(8), dp(8)))
        d.center = center
        fx.add_widget(d)
        ang = random.uniform(0, 6.283)
        dist = random.uniform(radius * 0.6, radius * 1.4)
        a = Animation(center_x=center[0] + math.cos(ang) * dist,
                      center_y=center[1] + math.sin(ang) * dist, d=0.95, t="out_quad") & \
            Animation(opacity=0, d=1.1, t="in_quad")
        a.bind(on_complete=lambda an, w: w.parent and w.parent.remove_widget(w))
        Clock.schedule_once(lambda dt, a=a, d=d: a.start(d), 0.3 + random.random() * 0.2)


def band(room):
    """The free area between the mic seats and the chat lines, in window coordinates.
    Every gift / entry effect plays here so the seats always stay visible.
    Returns (center_y, top, bottom, height)."""
    from kivy.core.window import Window
    H = Window.height
    top = H * 0.44
    try:
        seats = [s for s in getattr(room, "seats", []) if s.get_root_window() is not None]
        if seats:
            ys = [s.to_window(s.x, s.y)[1] for s in seats]
            top = max(dp(160), min(ys) - dp(4))
    except Exception:
        pass
    bottom = max(dp(70), top - max(dp(170), min(dp(320), H * 0.30)))
    h = max(dp(120), top - bottom)
    return (bottom + h / 2.0, top, bottom, h)

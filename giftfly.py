# Every gift flies to the person it was sent to: it starts at full size in the middle,
# then travels slowly, shrinking down to the size of their picture, with a glow and sparkles.
# Sending many (or fast boosts) makes a line of gifts, one behind the other.
import os
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.image import Image

A = "assets/"


def gift_src(pic):
    """Moving version of a gift when there is one (his MP4s), else its picture."""
    z = A + "%s_anim.zip" % pic
    return z if os.path.exists(z) else A + "%s.png" % pic


def _seat_center(seat):
    try:
        x, y = seat.to_window(seat.center_x, seat.center_y + dp(14))
        return x, y
    except Exception:
        return Window.width / 2, Window.height * 0.7


def fly(room, pic, seat, n=1, delay=2.6):
    """Launch the flight(s). [delay] leaves time for the big show first."""
    try:
        layer = getattr(room, "fx", None)
        if layer is None:
            return
        count = max(1, min(int(n or 1), 8))
        for k in range(count):
            Clock.schedule_once(lambda dt, k=k: _one(layer, pic, seat), delay + k * 0.38)
    except Exception:
        pass


def _one(layer, pic, seat):
    W, H = Window.size
    big = min(W * 0.55, dp(240))
    small = dp(48)
    sx, sy = W / 2, H * 0.5
    tx, ty = _seat_center(seat) if seat is not None else (W / 2, H * 0.75)
    glow = Image(source=A + "halo.png", size_hint=(None, None), size=(big * 1.2, big * 1.2), opacity=0.55)
    im = Image(source=gift_src(pic), anim_delay=1 / 15.0, size_hint=(None, None), size=(big, big), fit_mode="contain")
    glow.center = (sx, sy)
    im.center = (sx, sy)
    layer.add_widget(glow)
    layer.add_widget(im)
    # a slow curve: up a little, then down onto the seat, getting smaller all the way
    mid = ((sx + tx) / 2 + random.uniform(-dp(40), dp(40)), max(sy, ty) + dp(60))
    a = (Animation(center_x=mid[0], center_y=mid[1], width=(big + small) / 1.6, height=(big + small) / 1.6,
                   d=1.1, t="in_out_sine") +
         Animation(center_x=tx, center_y=ty, width=small, height=small, d=1.2, t="in_sine"))
    g = (Animation(center_x=mid[0], center_y=mid[1], width=big * 0.8, height=big * 0.8, opacity=0.45, d=1.1, t="in_out_sine") +
         Animation(center_x=tx, center_y=ty, width=small * 1.6, height=small * 1.6, opacity=0.9, d=1.2, t="in_sine"))

    def land(*x):
        # pop on the picture, then fade away
        pop = Animation(width=small * 1.35, height=small * 1.35, center_x=tx, center_y=ty, d=0.15) + \
            Animation(width=small, height=small, opacity=0, center_x=tx, center_y=ty, d=0.45)
        pop.bind(on_complete=lambda *y: im.parent and layer.remove_widget(im))
        pop.start(im)
        fade = Animation(opacity=0, width=small * 3, height=small * 3, center_x=tx, center_y=ty, d=0.5)
        fade.bind(on_complete=lambda *y: glow.parent and layer.remove_widget(glow))
        fade.start(glow)
    a.bind(on_complete=land)
    a.start(im)
    g.start(glow)
    # sparkle trail
    for i in range(8):
        Clock.schedule_once(lambda dt, i=i: _spark(layer, im), 0.15 + i * 0.25)


def _spark(layer, im):
    if im.parent is None:
        return
    s = Image(source=A + "fx_sparkle.png" if os.path.exists(A + "fx_sparkle.png") else A + "halo.png",
              size_hint=(None, None), size=(dp(14), dp(14)), opacity=0.9)
    s.center = im.center
    layer.add_widget(s)
    an = Animation(opacity=0, width=dp(4), height=dp(4), center_x=s.center_x, center_y=s.center_y - dp(6), d=0.6)
    an.bind(on_complete=lambda *x: s.parent and layer.remove_widget(s))
    an.start(s)


def rocket_launch(room):
    """Rocket gift: rises from the bottom of the room screen with fire and coloured sparks and
    crosses the whole screen."""
    try:
        layer = room.fx
        W, H = Window.size
        rw = W * 0.55
        src = A + "rocket_red.zip" if os.path.exists(A + "rocket_red.zip") else A + "gift_rocket.png"
        r = Image(source=src, anim_delay=1 / 12.0, size_hint=(None, None), size=(rw, rw), fit_mode="contain")
        r.center_x = W / 2
        r.y = -rw * 0.2
        flame = Image(source=A + "halo.png", size_hint=(None, None), size=(rw * 0.5, rw * 0.5), color=(1, 0.6, 0.1, 0.9))
        flame.center = (W / 2, r.y + rw * 0.05)
        layer.add_widget(flame)
        layer.add_widget(r)
        shake = Animation(x=r.x - dp(4), d=0.05) + Animation(x=r.x + dp(4), d=0.05)
        shake.repeat = True
        shake.start(r)

        def go(*a):
            shake.cancel(r)
            up = Animation(y=H + rw, d=2.6, t="in_cubic")
            up.bind(on_progress=lambda *x: setattr(flame, "center", (r.center_x, r.y + rw * 0.05)))
            up.bind(on_complete=lambda *x: (r.parent and layer.remove_widget(r), flame.parent and layer.remove_widget(flame)))
            up.start(r)
            cols = [(1, 0.83, 0.37, 1), (1, 0.31, 0.64, 1), (0.31, 0.76, 1, 1), (0.71, 0.48, 1, 1), (0.49, 1, 0.23, 1)]
            for i in range(30):
                Clock.schedule_once(lambda dt, i=i: _rspark(layer, r, cols[i % 5]), i * 0.08)
        Clock.schedule_once(go, 0.7)
    except Exception:
        pass


def _rspark(layer, r, col):
    if r.parent is None:
        return
    s = Image(source=A + "halo.png", size_hint=(None, None), size=(dp(16), dp(16)), color=col)
    s.center = (r.center_x + random.uniform(-dp(30), dp(30)), r.y + dp(10))
    layer.add_widget(s)
    an = Animation(opacity=0, center_y=s.center_y - dp(80), width=dp(4), height=dp(4), d=0.9)
    an.bind(on_complete=lambda *x: s.parent and layer.remove_widget(s))
    an.start(s)

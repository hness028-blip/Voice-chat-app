# Worldwide gifts for VIBE WORLD: big gifts (and every rocket) are announced to everyone in the app
# with a colourful glass pill at the very top of the screen: gift in a circle, clean bold text, Join.
import threading
import time

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle, Ellipse
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

A = "assets/"
WORLD_PRICE = 19999
_seen = {"t": 0}
_queue = []
_busy = {"on": False}


def send(store, gift, pic, count, to, room, rid):
    """Post a worldwide gift (big gifts and rockets)."""
    def run():
        try:
            store._post("/vc/world/post", {"from": store["name"], "gift": gift, "pic": pic, "count": count,
                                           "to": to, "room": room, "rid": rid})
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


def on_ping(r):
    """Called with every ping answer: queue world gifts that are new since the app opened."""
    try:
        items = r.get("world") or []
        if not _seen["t"]:
            _seen["t"] = max([it.get("t", 0) for it in items] + [int(time.time() * 1000)])
            return
        new = [it for it in items if it.get("t", 0) > _seen["t"]]
        if new:
            _seen["t"] = max(it.get("t", 0) for it in new)
            _queue.extend(sorted(new, key=lambda it: it.get("t", 0)))
            _next()
    except Exception:
        pass


class _Pill(ButtonBehavior, FloatLayout):
    pass


def _next():
    if _busy["on"] or not _queue:
        return
    it = _queue.pop(0)
    _busy["on"] = True
    W, H = Window.size
    w, h = min(W * 0.94, dp(420)), dp(56)
    pill = _Pill(size_hint=(None, None), size=(w, h))
    with pill.canvas.before:
        # glass tinted with flowing colours
        cols = [(1.0, 0.24, 0.5), (0.61, 0.3, 1.0), (0.17, 0.61, 1.0), (1.0, 0.69, 0.18)]
        c = Color(*cols[0], 0.55)
        bg = RoundedRectangle(radius=[h / 2])
        Color(1, 1, 1, 0.14)
        sheen = RoundedRectangle(radius=[h / 2])
        Color(1, 1, 1, 0.4)
        edge = Line(width=1)
        Color(0, 0, 0, 0.25)
        circ = Ellipse()

    def lay(*a):
        bg.pos, bg.size = pill.pos, pill.size
        sheen.pos, sheen.size = (pill.x, pill.y + pill.height / 2), (pill.width, pill.height / 2)
        edge.rounded_rectangle = (pill.x, pill.y, pill.width, pill.height, h / 2)
        circ.pos, circ.size = (pill.x + dp(6), pill.y + dp(6)), (h - dp(12), h - dp(12))
    pill.bind(pos=lay, size=lay)
    step = {"i": 0}

    def flow(dt):
        step["i"] += 1
        a = cols[(step["i"] // 10) % 4]
        b = cols[(step["i"] // 10 + 1) % 4]
        f = (step["i"] % 10) / 10.0
        c.rgb = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
    ev = Clock.schedule_interval(flow, 0.08)
    pic = it.get("pic") or "gift_rocket"
    pill.add_widget(Image(source=A + pic + ".png", size_hint=(None, None), size=(h - dp(16), h - dp(16)),
                          pos_hint={"x": dp(8) / w, "center_y": 0.5}))
    txt = "[b]%s[/b] sent [b]%s[/b] x%s%s%s" % (
        it.get("from", ""), it.get("gift", ""), it.get("count", 1),
        (" to [b]%s[/b]" % it["to"]) if it.get("to") else "",
        ("  in %s" % it["room"]) if it.get("room") else "")
    lb = Label(text=txt, markup=True, font_size=dp(13.5), color=(1, 1, 1, 1), halign="left", valign="middle",
               shorten=True, shorten_from="right", size_hint=(None, 1), width=w - h - dp(80),
               pos_hint={"x": h / w, "y": 0})
    lb.bind(size=lambda l, *a: setattr(l, "text_size", (l.width, None)))
    pill.add_widget(lb)
    jb = Label(text="[b]Join[/b]", markup=True, font_size=dp(14), color=(1, 1, 1, 1),
               size_hint=(None, None), size=(dp(62), dp(36)), pos_hint={"right": 1 - dp(8) / w, "center_y": 0.5})
    with jb.canvas.before:
        Color(1, 1, 1, 0.2)
        jr = RoundedRectangle(radius=[dp(18)])
    jb.bind(pos=lambda w_, *a: setattr(jr, "pos", w_.pos), size=lambda w_, *a: setattr(jr, "size", w_.size))
    pill.add_widget(jb)

    def join(*a):
        rid = it.get("rid") or ""
        try:
            import main as M
            if rid:
                M.app().enter_room(it.get("room") or "Room", rid, 15)
        except Exception:
            pass
    pill.bind(on_release=join)
    win = Window
    pill.x = (W - w) / 2
    pill.y = H + h
    win.add_widget(pill)
    top_y = H - h - dp(34)

    def done(*a):
        ev.cancel()
        if pill.parent:
            win.remove_widget(pill)
        _busy["on"] = False
        _next()
    an = Animation(y=top_y, d=0.45, t="out_back") + Animation(d=6) + Animation(y=H + h, d=0.4, t="in_cubic")
    an.bind(on_complete=done)
    an.start(pill)

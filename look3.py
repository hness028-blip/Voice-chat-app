# SVIP extras: entry show (banner + vehicle) when an SVIP user opens a room,
# and SVIP chat bubbles in the room chat. Everything is crash-safe.
import traceback

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image

from ui import Text

M = None
A = "assets/"


def svip_of(store):
    try:
        return max(0, min(8, int(store.svip())))
    except Exception:
        return 0


def entry_show(room):
    """Entry banner with the name + the level's vehicle sliding across the room."""
    try:
        s = M.app().store
        lv = svip_of(s)
        if lv < 1:
            return
        fx = room.fx
        W = fx.width or Window.width
        H = fx.height or Window.height
        import fx3d
        cy, top, bot, bh = fx3d.band(room)
        layer = FloatLayout(size_hint=(None, None), size=(W, dp(170)),
                            pos=(W, max(bot, cy - dp(85))))
        car = Image(source=A + "vehicle_%d.png" % min(lv, 6), size_hint=(None, None),
                    size=(dp(190), dp(110)), pos_hint={"x": 0.02, "y": 0.34})
        ban = FloatLayout(size_hint=(None, None), size=(dp(250), dp(62)),
                          pos_hint={"right": 0.98, "y": 0.0})
        ban.add_widget(Image(source=A + "entry_svip%d.png" % lv, size_hint=(1, 1),
                             pos_hint={"x": 0, "y": 0}, fit_mode="fill"))
        ban.add_widget(Text("[b]%s[/b] joined" % s["name"], 13, (1, 0.95, 0.8), halign="center",
                            wrap=False, size_hint=(0.7, 1), pos_hint={"x": 0.27, "y": 0},
                            outline_width=1, outline_color=(0, 0, 0, 0.8)))
        layer.add_widget(car)
        layer.add_widget(ban)
        fx.add_widget(layer)
        a = Animation(x=0, d=0.9, t="out_cubic") + Animation(d=1.6) + \
            Animation(x=-W, d=0.8, t="in_cubic")
        a.bind(on_complete=lambda *x: fx.remove_widget(layer))
        a.start(layer)
    except Exception:
        traceback.print_exc()


def bubble_line(room, markup, lv):
    """A chat line drawn on this SVIP level's bubble picture."""
    row = BoxLayout(size_hint_y=None, height=dp(46), padding=(dp(18), dp(6), dp(30), dp(6)))
    with row.canvas.before:
        Color(1, 1, 1, 1)
        r = Rectangle(source=A + "bubble_svip%d.png" % lv)

    def upd(*a):
        r.pos, r.size = row.pos, (min(row.width, dp(320)), row.height)
    row.bind(pos=upd, size=upd)
    t = Text(markup, 14, (1, 1, 1), size_hint_x=None, width=dp(270))
    row.add_widget(t)

    def fit(*a):
        row.height = max(dp(46), t.texture_size[1] + dp(16))
    t.bind(texture_size=fit)
    room.chat.add_widget(row)
    Clock.schedule_once(lambda dt: setattr(room.chat_sv, "scroll_y", 0), 0.05)


def install(main):
    global M
    M = main
    RS = main.RoomScreen
    old_open = RS.open_room

    def open_room(self, *a, **kw):
        old_open(self, *a, **kw)
        Clock.schedule_once(lambda dt: entry_show(self), 0.6)
    RS.open_room = open_room

    old_send = RS.send_text

    def send_text(self):
        try:
            s = M.app().store
            lv = svip_of(s)
            msg = self.inp.text.strip()
            if lv < 1 or not msg:
                return old_send(self)
            self.inp.text = ""
            bubble_line(self, "[b]%s:[/b] %s" % (M.name_markup(s["name"], s), msg), lv)
        except Exception:
            traceback.print_exc()
            try:
                old_send(self)
            except Exception:
                pass
    RS.send_text = send_text

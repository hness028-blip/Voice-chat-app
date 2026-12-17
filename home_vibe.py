# VIBE WORLD home: search bar, three big cards (New Friends, Games, Events),
# "Top Rooms" pill, category tabs that filter the room cards, glass room cards.
import random

from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from ui import Btn, C, Text, round_bg

M = None
A = "assets/"
PINK = (1.00, 0.36, 0.70)
CATS = ["All", "Chat", "Games", "Newcomers", "Events", "Party"]
ROOMS = [  # name, seats, flag, category, cover
    ("Chill Vibes", 15, "PK", "Chat", "bg_vibe_stage.jpg"),
    ("Shayari Night", 20, "PK", "Chat", "room_moon2.jpg"),
    ("Quiz Arena", 15, "IN", "Games", "bg_space.jpg"),
    ("Music Party", 20, "AE", "Party", "bg_stage.jpg"),
    ("New Friends Club", 15, "PK", "Newcomers", "bg_galaxy.jpg"),
    ("Weekend Event", 20, "SA", "Events", "vibe_bg.jpg"),
    ("Late Night Talk", 15, "PK", "Chat", "room_moon.jpg"),
    ("Tic Tac Toe Squad", 15, "TR", "Games", "bg_aurora.jpg"),
    ("Dance Floor", 20, "PK", "Party", "bg_city.jpg"),
    ("Hello World", 15, "IN", "Newcomers", "bg_sunset.jpg"),
]
EVENTS = [("Quiz Night", "Every day  9:00 PM", "Quiz Arena"),
          ("Music Party", "Every day 10:00 PM", "Music Party"),
          ("Weekend Tournament", "Saturday 8:00 PM", "Weekend Event"),
          ("Newcomers Welcome", "Every day 7:00 PM", "New Friends Club")]


def room_card(nm, rid, flag, cover, online, cat, on_join):
    from look2 import Tap, pill
    c = Tap(orientation="vertical", size_hint_y=None, height=dp(186))
    fl = FloatLayout()
    fl.add_widget(Image(source=A + cover, fit_mode="cover", size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    shade = Widget(size_hint=(1, 0.42), pos_hint={"x": 0, "y": 0})
    with shade.canvas:
        Color(0.10, 0.05, 0.25, 0.78)
        sr = Rectangle()
    shade.bind(pos=lambda w, *a: setattr(sr, "pos", w.pos), size=lambda w, *a: setattr(sr, "size", w.size))
    fl.add_widget(shade)
    with fl.canvas.after:
        Color(1, 1, 1, 0.28)
        ln = Line(width=dp(1.2))
    fl.bind(pos=lambda w, *a: setattr(ln, "rounded_rectangle", (w.x, w.y, w.width, w.height, dp(18))),
            size=lambda w, *a: setattr(ln, "rounded_rectangle", (w.x, w.y, w.width, w.height, dp(18))))
    top = BoxLayout(size_hint=(1, None), height=dp(24), pos_hint={"x": 0, "top": 1}, padding=(dp(6), dp(4)))
    top.add_widget(pill(flag, (0.20, 0.15, 0.45), size=10))
    top.add_widget(Widget())
    top.add_widget(pill("%d" % online, (0.10, 0.08, 0.25), size=10))
    fl.add_widget(top)
    tag = pill(cat, (0.75, 0.30, 0.85), size=10)
    tag.pos_hint = {"x": 0.04, "y": 0.44}
    fl.add_widget(tag)
    info = BoxLayout(orientation="vertical", size_hint=(1, 0.4), pos_hint={"x": 0, "y": 0}, padding=(dp(8), dp(4)))
    info.add_widget(Text("[b]%s[/b]" % nm, 14, (1, 1, 1), wrap=False, shorten=True))
    info.add_widget(Text("ID %s" % rid, 11, (0.85, 0.82, 0.95), wrap=False))
    fl.add_widget(info)
    c.add_widget(fl)
    c.bind(on_release=lambda *a: on_join())
    return c


def big_card(title, pic, colr, fn):
    from look2 import Tap
    t = Tap(orientation="vertical", padding=(dp(10), dp(8)), size_hint_y=None, height=dp(120))
    round_bg(t, colr, dp(22))
    t.add_widget(Text("[b]%s[/b]" % title, 15, wrap=True, size_hint_y=None, height=dp(38)))
    t.add_widget(Image(source=A + pic + ".png"))
    t.bind(on_release=lambda *a: fn())
    return t


def open_events():
    a = M.app()
    mv, box = M.sheet("Events", 0.6)
    for nm, when, room in EVENTS:
        r = BoxLayout(size_hint_y=None, height=dp(70), padding=(dp(10), dp(6)), spacing=dp(10))
        round_bg(r, C.card, dp(16))
        r.add_widget(Image(source=A + "rw_star.png", size_hint_x=None, width=dp(46)))
        r.add_widget(Text("[b]%s[/b]\n%s" % (nm, when), 14))
        b = Btn("Join", PINK, size=13, size_hint=(None, None), width=dp(70), height=dp(40))
        idx = [i for i, x in enumerate(ROOMS) if x[0] == room]
        k = idx[0] if idx else 0

        def join(*x, k=k):
            mv.dismiss()
            nm_, n_, *_ = ROOMS[k]
            a.enter_room(nm_, str(880100 + k), n_)
        b.bind(on_release=join)
        r.add_widget(b)
        box.add_widget(r)
    box.add_widget(Text("Event times are shown in your phone's time.", 11, C.sub, size_hint_y=None, height=dp(20)))
    box.add_widget(Widget())
    mv.open()


class HomeTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        a = M.app()
        s = a.store
        import social
        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12),
                        padding=(dp(12), dp(4), dp(12), dp(12)))
        col.bind(minimum_height=col.setter("height"))
        # search bar
        from look2 import Tap
        sb = Tap(size_hint_y=None, height=dp(46), padding=(dp(14), dp(8)), spacing=dp(10))
        round_bg(sb, (0.24, 0.17, 0.46, 0.6), dp(23))
        sb.add_widget(Image(source=A + "ic_search.png", size_hint_x=None, width=dp(22), opacity=0.8))
        sb.add_widget(Text("Search people by ID", 13, C.sub))
        sb.bind(on_release=lambda *x: social.search_user())
        col.add_widget(sb)
        # three big cards
        row = BoxLayout(size_hint_y=None, height=dp(120), spacing=dp(10))
        row.add_widget(big_card("New Friends", "emo_v1", (1.0, 0.55, 0.35, 0.95),
                                lambda: social.my_profile_lists("friends")))
        row.add_widget(big_card("Games", "g_spin", (0.85, 0.35, 0.95, 0.95), lambda: a.home.show("Games")))
        row.add_widget(big_card("Events", "rw_star", (0.30, 0.50, 1.0, 0.95), open_events))
        col.add_widget(row)
        col.add_widget(M.banner_carousel())
        # my room
        mine = Tap(size_hint_y=None, height=dp(66), padding=(dp(10), dp(6)), spacing=dp(10))
        round_bg(mine, C.card, dp(18))
        mine.add_widget(Image(source=A + "vw_logo.png", size_hint_x=None, width=dp(54)))
        mb = BoxLayout(orientation="vertical")
        mb.add_widget(Text("[b]My Room[/b]", 15, wrap=False))
        mb.add_widget(Text("%s  |  ID %s" % (s["room_name"], s["uid"]), 12, C.sub, wrap=False, shorten=True))
        mine.add_widget(mb)
        go = Btn("ENTER", PINK, size=12, size_hint=(None, None), width=dp(76), height=dp(38))
        go.bind(on_release=lambda *x: a.enter_room(s["room_name"], s["uid"], s["seats"]))
        mine.add_widget(go)
        mine.bind(on_release=lambda *x: a.enter_room(s["room_name"], s["uid"], s["seats"]))
        col.add_widget(mine)
        # top rooms pill
        tp = Tap(size_hint_y=None, height=dp(44), padding=(dp(16), dp(6)))
        round_bg(tp, (0.75, 0.35, 1.0, 0.9), dp(22))
        tp.add_widget(Text("[b]Top Rooms[/b]", 15))
        tp.add_widget(Text(">", 18, halign="right"))
        tp.bind(on_release=lambda *x: fill("All", top=True))
        col.add_widget(tp)
        # category tabs (scroll sideways)
        tsv = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(40), bar_width=0)
        trow = BoxLayout(size_hint_x=None, spacing=dp(6))
        trow.bind(minimum_width=trow.setter("width"))
        btns = {}
        for c_ in CATS:
            b = Btn(c_, PINK if c_ == "All" else (0.24, 0.17, 0.46, 0.6), size=12, size_hint=(None, None),
                    width=dp(96), height=dp(36))
            b.bind(on_release=lambda *x, c_=c_: fill(c_))
            btns[c_] = b
            trow.add_widget(b)
        tsv.add_widget(trow)
        col.add_widget(tsv)
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        col.add_widget(grid)

        def fill(cat, top=False):
            for k, b in btns.items():
                b.set_color(PINK if k == cat else (0.24, 0.17, 0.46, 0.6))
            grid.clear_widgets()
            rnd = random.Random(7)
            rooms = [(k, r, rnd.randint(8, 160)) for k, r in enumerate(ROOMS)]
            if top:
                rooms.sort(key=lambda x: -x[2])
            if cat != "All":
                rooms = [x for x in rooms if x[1][3] == cat]
            if not rooms:
                grid.add_widget(Text("No rooms here yet", 13, C.sub, size_hint_y=None, height=dp(40)))
            for k, (nm, n, flag, ct, cover), online in rooms:
                rid = str(880100 + k)
                grid.add_widget(room_card(nm, rid, flag, cover, online, ct,
                                          lambda nm=nm, rid=rid, n=n: a.enter_room(nm, rid, n)))
        fill("All")
        sv = ScrollView(do_scroll_x=False, bar_width=0)
        sv.add_widget(col)
        self.add_widget(sv)


def install(main):
    global M
    M = main
    main.RoomsTab = HomeTab

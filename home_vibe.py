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


INK = (0.16, 0.10, 0.06)
SOFT = (0.54, 0.48, 0.43)
TEAL = (0.07, 0.71, 0.65)
COUNTRIES = [("Hot", ""), ("Pakistan", "PK"), ("India", "IN"), ("UAE", "AE"), ("Saudi", "SA"), ("Turkey", "TR")]
FRAMES = ["gold", "amethyst", "rose", "crystal", "emerald"]
NOTICES = ["Welcome everyone!", "Be kind, enjoy the music", "Shayari every night", "Games and fun all day",
           "New friends welcome", "Party time!"]


def _gradient(widget, cols):
    """Soft vertical gradient behind a widget (top colour first)."""
    from kivy.graphics.texture import Texture
    tex = Texture.create(size=(1, len(cols)), colorfmt="rgb")
    buf = bytes([int(c * 255) for col in reversed(cols) for c in col])
    tex.blit_buffer(buf, colorfmt="rgb", bufferfmt="ubyte")
    with widget.canvas.before:
        Color(1, 1, 1, 1)
        r = Rectangle(texture=tex)
    widget.bind(pos=lambda w, *a: setattr(r, "pos", w.pos), size=lambda w, *a: setattr(r, "size", w.size))


def room_row(nm, rid, flag, cover, fire, lv, frame, notice, on_join):
    """One room line like the big apps: framed picture, name, flag + level + Room:ID, notice, fire."""
    from look2 import Tap
    tint = {"gold": (1, 0.96, 0.86, 1), "amethyst": (0.95, 0.92, 1, 1), "rose": (1, 0.93, 0.95, 1),
            "crystal": (0.92, 0.96, 1, 1)}.get(frame, (1, 1, 1, 1))
    r = Tap(size_hint_y=None, height=dp(96), padding=(dp(2), dp(2), dp(10), dp(2)), spacing=dp(8))
    round_bg(r, tint, dp(18), shadow=True)
    pic = FloatLayout(size_hint_x=None, width=dp(92))
    pic.add_widget(Image(source=A + cover, fit_mode="cover", size_hint=(0.72, 0.72),
                         pos_hint={"center_x": 0.5, "center_y": 0.5}))
    pic.add_widget(Image(source=A + "rframe_%s.png" % frame, size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    r.add_widget(pic)
    info = BoxLayout(orientation="vertical", padding=(0, dp(8)))
    info.add_widget(Text("[b]%s[/b]" % nm, 16, INK, wrap=False, shorten=True))
    line = BoxLayout(spacing=dp(6))
    line.add_widget(Text("[b]%s[/b]" % flag, 11, (1, 1, 1), size_hint_x=None, width=dp(30), halign="center"))
    round_bg(line.children[0], (0.10, 0.55, 0.25, 1), dp(6))
    lvl = Text("[b]%d[/b]" % lv, 11, (1, 1, 1), size_hint_x=None, width=dp(34), halign="center")
    round_bg(lvl, (0.13, 0.55, 0.95, 1), dp(9))
    line.add_widget(lvl)
    line.add_widget(Text("Room:%s" % rid, 13, TEAL, wrap=False, shorten=True))
    info.add_widget(line)
    bottom = BoxLayout(spacing=dp(6))
    bottom.add_widget(Text(notice, 12, SOFT, wrap=False, shorten=True))
    f = Text("%d" % fire, 11, SOFT, size_hint_x=None, width=dp(48), halign="center")
    round_bg(f, (0, 0, 0, 0.07), dp(10))
    bottom.add_widget(f)
    info.add_widget(bottom)
    r.add_widget(info)
    r.bind(on_release=lambda *a: on_join())
    return r


def top_cards():
    """Wealth / CP / Family TOP1 cards: his moving crown-and-wings cards (colours a little different
    from Second), the TOP1 picture inside the ring, the title on the gold plate."""
    from kivy.uix.floatlayout import FloatLayout
    row = BoxLayout(size_hint_y=None, height=dp(124), spacing=dp(6))
    for title, art in (("Wealth", "v_top_wealth"), ("CP", "v_top_cp"), ("Family", "v_top_family")):
        f = FloatLayout()
        ph = Image(source=A + "avatar.png", fit_mode="cover", size_hint=(0.42, 0.42 * 1.0),
                   pos_hint={"center_x": 0.5, "center_y": 0.57})
        try:
            from look4 import make_round
            make_round(ph)
        except Exception:
            pass
        f.add_widget(ph)
        f.add_widget(Image(source=A + art + ".zip", anim_delay=1 / 12.0, fit_mode="contain",
                           size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
        f.add_widget(Text("[b]%s TOP1[/b]" % title, 10, (0.35, 0.12, 0.0), halign="center", wrap=False,
                          size_hint=(1, None), height=dp(16), pos_hint={"x": 0, "y": 0.05}))
        row.add_widget(f)
    return row


def top3_banners():
    """His moving TOP banners (Rank 1-2-3, CP No.1 couple, Family 1-2-3), sliding by themselves,
    pictures in the round holes."""
    from kivy.uix.carousel import Carousel
    from kivy.uix.floatlayout import FloatLayout
    from kivy.clock import Clock
    from kivy.core.window import Window
    holes = {"v_top3_rank": [(0.504, 0.569, 0.158), (0.27, 0.605, 0.122), (0.734, 0.605, 0.122)],
             "v_top3_cp": [(0.296, 0.571, 0.23), (0.704, 0.569, 0.23)],
             "v_top3_family": [(0.511, 0.491, 0.225), (0.196, 0.529, 0.173), (0.816, 0.529, 0.175)]}
    w = Window.width - dp(28)
    h = w * 250 / 400.0
    car = Carousel(direction="right", loop=True, size_hint_y=None, height=h)
    for art, hs in holes.items():
        f = FloatLayout()
        for (x, y, d) in hs:
            ph = Image(source=A + "avatar.png", fit_mode="cover", size_hint=(d * 1.06, d * 1.06 * w / h),
                       pos_hint={"center_x": x, "center_y": 1 - y})
            try:
                from look4 import make_round
                make_round(ph)
            except Exception:
                pass
            f.add_widget(ph)
        f.add_widget(Image(source=A + art + ".zip", anim_delay=1 / 12.0, fit_mode="fill", size_hint=(1, 1),
                           pos_hint={"x": 0, "y": 0}))
        car.add_widget(f)
    ev = Clock.schedule_interval(lambda dt: car.load_next(), 5)
    car.bind(parent=lambda w_, p: ev.cancel() if p is None else None)
    return car


def gift_banner():
    """Custom Gift banner: his moving treasure banner with the words on top."""
    from kivy.uix.floatlayout import FloatLayout
    f = FloatLayout(size_hint_y=None, height=dp(124))
    f.add_widget(Image(source=A + "v_home_gift_banner.zip", anim_delay=1 / 12.0, fit_mode="fill",
                       size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    f.add_widget(Text("[b]Come and get your[/b]", 15, (1, 0.95, 0.75), halign="left", wrap=False,
                      outline_width=2, outline_color=(0.35, 0.05, 0.0, 1),
                      size_hint=(0.6, None), height=dp(24), pos_hint={"x": 0.05, "top": 0.86}))
    f.add_widget(Text("[b]Custom Gift ![/b]", 26, (1, 0.85, 0.30), halign="left", wrap=False,
                      outline_width=2, outline_color=(0.35, 0.05, 0.0, 1),
                      size_hint=(0.6, None), height=dp(40), pos_hint={"x": 0.05, "top": 0.64}))
    return f


class HomeTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        a = M.app()
        s = a.store
        import social
        _gradient(self, [(1.0, 0.69, 0.40), (1.0, 0.85, 0.68), (1.0, 0.95, 0.90), (1.0, 0.97, 0.94)])
        st = {"tab": 1, "country": 0}
        # top tabs: My  Popular  New  Video   + home + search
        head = BoxLayout(size_hint_y=None, height=dp(52), padding=(dp(12), dp(4), dp(8), 0), spacing=dp(14))
        tabs = []
        for i, nm in enumerate(["My", "Popular", "New", "Video"]):
            t = Btn(nm, (0, 0, 0, 0), text_color=INK, size=14, size_hint=(None, None), width=dp(72), height=dp(40))
            t.bind(on_release=lambda *x, i=i: pick_tab(i))
            tabs.append(t)
            head.add_widget(t)
        head.add_widget(Widget())
        from look2 import Tap
        for ic, fn in (("nav_home", lambda: a.enter_room(s["room_name"], s["uid"], s["seats"])),
                       ("ic_search", social.search_user)):
            b = Tap(size_hint=(None, None), size=(dp(40), dp(40)))
            b.add_widget(Image(source=A + ic + ".png", color=(0.16, 0.10, 0.06, 1)))
            b.bind(on_release=lambda *x, fn=fn: fn())
            head.add_widget(b)
        self.add_widget(head)

        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                        padding=(dp(12), dp(4), dp(12), dp(90)))
        col.bind(minimum_height=col.setter("height"))
        top_part = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        top_part.bind(minimum_height=top_part.setter("height"))
        top_part.add_widget(gift_banner())
        top_part.add_widget(top3_banners())   # his moving Rank / CP / Family TOP banners
        top_part.add_widget(top_cards())
        col.add_widget(top_part)
        # country chips
        csv = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(40), bar_width=0)
        crow = BoxLayout(size_hint_x=None, spacing=dp(8))
        crow.bind(minimum_width=crow.setter("width"))
        chips = []
        for i, (nm, code) in enumerate(COUNTRIES):
            c = Tap(size_hint=(None, None), width=dp(96), height=dp(36))
            c.add_widget(Text(("%s  %s" % (code, nm)) if code else "[b]Hot[/b]", 13, INK, halign="center", wrap=False))
            c.bind(on_release=lambda *x, i=i: pick_country(i))
            chips.append(c)
            crow.add_widget(c)
        csv.add_widget(crow)
        col.add_widget(csv)
        rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
        rows.bind(minimum_height=rows.setter("height"))
        col.add_widget(rows)

        def paint():
            for i, t in enumerate(tabs):
                t.set_color((1, 1, 1, 0.55) if i == st["tab"] else (0, 0, 0, 0))
            for i, c in enumerate(chips):
                c.canvas.before.clear()
                round_bg(c, (1, 1, 1, 1), dp(18), line=TEAL + (1,) if i == st["country"] else (0.93, 0.89, 0.85, 1))

        def fill():
            paint()
            rows.clear_widgets()
            top_part.opacity = 0 if st["tab"] == 0 else 1
            top_part.height = 0 if st["tab"] == 0 else top_part.minimum_height
            if st["tab"] == 3:
                rows.add_widget(Text("Video rooms: open a room and tap Menu > Video", 13, SOFT,
                                     size_hint_y=None, height=dp(60), halign="center"))
                return
            rnd = random.Random(7)
            lst = []
            for k, (nm, n, flag, ct, cover) in enumerate(ROOMS):
                fire = rnd.randint(80, 2400)
                lst.append((k, nm, n, flag, cover, fire))
            if st["tab"] == 0:
                lst = []
                rows.add_widget(room_row(s["room_name"], s["uid"], "PK", "vibe_bg.jpg", 0, 1, "gold",
                                         "My room", lambda: a.enter_room(s["room_name"], s["uid"], s["seats"])))
            elif st["tab"] == 1:
                lst.sort(key=lambda x: -x[5])
            code = COUNTRIES[st["country"]][1]
            if code:
                lst = [x for x in lst if x[3] == code]
            if st["tab"] != 0 and not lst:
                rows.add_widget(Text("No rooms here yet", 13, SOFT, size_hint_y=None, height=dp(40), halign="center"))
            for k, nm, n, flag, cover, fire in lst:
                rid = str(880100 + k)
                lv = 1 + fire // 300
                rows.add_widget(room_row(nm, rid, flag, cover, fire, lv, FRAMES[min(4, max(0, 4 - lv // 2))],
                                         NOTICES[k % len(NOTICES)],
                                         lambda nm=nm, rid=rid, n=n: a.enter_room(nm, rid, n)))

        def pick_tab(i):
            st["tab"] = i
            fill()

        def pick_country(i):
            st["country"] = i
            fill()
        fill()
        sv = ScrollView(do_scroll_x=False, bar_width=0)
        sv.add_widget(col)
        self.add_widget(sv)


def install(main):
    global M
    M = main
    main.RoomsTab = HomeTab

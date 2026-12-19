# VIBE WORLD look: splash screen, floating particles on the home screen,
# new top bar (logo, coins, bell) and the new bottom bar
# (Home, Games, big round Live mic button, Chat, Me).
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.widget import Widget

from ui import C, Text, fmt, rgba, round_bg

M = None
A = "assets/"
PINK = (1.00, 0.36, 0.70)
PURPLE = (0.62, 0.32, 1.00)
BLUE = (0.30, 0.45, 1.00)


class Tap(ButtonBehavior, BoxLayout):
    def on_press(self):
        self.opacity = 0.7

    def on_release(self):
        self.opacity = 1.0


class TapFloat(ButtonBehavior, FloatLayout):
    def on_press(self):
        self.opacity = 0.8

    def on_release(self):
        self.opacity = 1.0


# ------------------------------------------------------------------ particles
class Particles(Widget):
    """Soft glowing dots that float up slowly behind the home screen."""

    def __init__(self, n=28, **kw):
        super().__init__(**kw)
        self.dots = []
        with self.canvas:
            for i in range(n):
                col = random.choice([PINK, PURPLE, BLUE, (1, 1, 1)])
                c = Color(col[0], col[1], col[2], random.uniform(0.15, 0.55))
                r = random.uniform(dp(2), dp(6))
                e = Ellipse(size=(r * 2, r * 2))
                self.dots.append([c, e, random.random(), random.random(),
                                  random.uniform(0.008, 0.03), random.uniform(0, 6.28), r])
        self.ev = None
        self.bind(parent=self._on_parent)

    def _on_parent(self, w, p):
        if p is not None and self.ev is None:
            self.ev = Clock.schedule_interval(self.tick, 1 / 24.0)
        elif p is None and self.ev is not None:
            self.ev.cancel()
            self.ev = None

    def tick(self, dt):
        import math
        w, h = self.width, self.height
        for d in self.dots:
            c, e, x, y, sp, ph, r = d
            y += sp * dt
            ph += dt
            if y > 1.05:
                y = -0.05
                x = random.random()
            d[3], d[5] = y, ph
            e.pos = (self.x + (x + 0.02 * math.sin(ph)) * w - r, self.y + y * h - r)


# ------------------------------------------------------------------ splash
def show_splash(app):
    try:
        root = app.root_box
    except Exception:
        return
    sp = FloatLayout(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
    with sp.canvas.before:
        Color(1, 1, 1, 1)
        bg = Rectangle(source=A + "vibe_bg.jpg")
    sp.bind(pos=lambda w, *a: setattr(bg, "pos", w.pos), size=lambda w, *a: setattr(bg, "size", w.size))
    sp.add_widget(Particles(40, size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    mark = Image(source=A + "vw_logo.png", size_hint=(None, None), size=(dp(80), dp(80)),
                 pos_hint={"center_x": 0.5, "center_y": 0.58})
    sp.add_widget(mark)
    from ui import SpinImage
    ring = SpinImage(source=A + "load_ring.png", size_hint=(None, None), size=(dp(54), dp(54)),
                     pos_hint={"center_x": 0.5, "center_y": 0.2})
    sp.add_widget(ring)
    spin = Animation(angle=-360 * 3, d=1.9)
    spin.start(ring)
    word = Image(source=A + "vibe_logo.png", size_hint=(0.78, None), height=dp(56),
                 pos_hint={"center_x": 0.5, "center_y": 0.38}, opacity=0)
    sp.add_widget(word)
    tag = Text("Talk  -  Play  -  Vibe", 14, (0.85, 0.80, 1.0), halign="center", wrap=False,
               size_hint=(1, None), height=dp(24), pos_hint={"x": 0, "center_y": 0.31}, opacity=0)
    sp.add_widget(tag)
    root.add_widget(sp)
    Animation(size=(dp(230), dp(230)), d=0.7, t="out_back").start(mark)
    Animation(opacity=1, d=0.6).start(word)
    Animation(opacity=1, d=0.9).start(tag)

    def bye(dt):
        a = Animation(opacity=0, d=0.35)
        a.bind(on_complete=lambda *x: sp.parent and sp.parent.remove_widget(sp))
        a.start(sp)
    Clock.schedule_once(bye, 1.6)


# ------------------------------------------------------------------ top bar + bottom bar
def glass_bar(w, radius=0, top_line=True):
    with w.canvas.before:
        Color(0.62, 0.24, 0.08, 0.96)          # warm AYOME orange (was dark purple)
        r = RoundedRectangle(radius=[radius])
        Color(1, 1, 1, 0.16)
        ln = Line(width=dp(1))

    def upd(*a):
        r.pos, r.size = w.pos, w.size
        ln.points = [w.x, w.top, w.right, w.top] if top_line else []
    w.bind(pos=upd, size=upd)
    upd()


def top_bar(home):
    a = M.app()
    s = a.store
    top = BoxLayout(size_hint_y=None, height=dp(58), padding=(dp(12), dp(8)), spacing=dp(8))
    glass_bar(top, top_line=False)              # warm top bar like AYOME
    top.add_widget(Image(source=A + "vw_logo.png", size_hint=(None, 1), width=dp(56),
                         fit_mode="contain"))
    top.add_widget(Image(source=A + "vibe_logo.png", size_hint=(None, 1), width=dp(118),
                         fit_mode="contain"))
    top.add_widget(Widget())
    coin = Tap(size_hint=(None, None), size=(dp(104), dp(36)), spacing=dp(4), padding=(dp(8), dp(4)))
    round_bg(coin, (0.45, 0.16, 0.05, 0.75), dp(18))
    coin.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(24)))
    coin.add_widget(Text("[b]%s[/b]" % fmt(s["coins"]), 14, wrap=False))
    coin.bind(on_release=lambda *x: a.open_named("wallet"))
    top.add_widget(coin)
    bell = Tap(size_hint=(None, None), size=(dp(38), dp(38)), padding=dp(8))
    round_bg(bell, (0.45, 0.16, 0.05, 0.75), dp(19))
    bell.add_widget(Image(source=A + "ic_bell.png"))
    bell.bind(on_release=lambda *x: open_notifications())
    top.add_widget(bell)
    return top


def open_notifications():
    s = M.app().store
    mv, box = M.sheet("Notifications", 0.6)
    items = list(reversed(s.d.get("notes", [])))[:40]
    note = s.d.get("notice")
    if note:
        items.insert(0, "Owner notice: %s" % note)
    if not items:
        items = ["Welcome to VIBE WORLD! Claim your daily reward in Me > Rewards.",
                 "Tip: tap the big mic button to open your own room."]
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    for t in items:
        row = BoxLayout(size_hint_y=None, height=dp(54), padding=(dp(10), dp(4)))
        round_bg(row, C.card, dp(14))
        row.add_widget(Text(str(t), 13))
        lst.add_widget(row)
    box.add_widget(M.scroll(lst))
    mv.open()


def note(text):
    """Keep a small notification list (bell)."""
    try:
        s = M.app().store
        n = s.d.setdefault("notes", [])
        n.append(text)
        del n[:-60]
        s.save()
    except Exception:
        pass


NAV = [("Rooms", "Home", "nav_home"), ("Games", "Games", "nav_games"), (None, "", ""),
       ("Chat", "Chat", "nav_chat"), ("Me", "Me", "nav_me")]


def bottom_bar(home):
    a = M.app()
    s = a.store
    holder = FloatLayout(size_hint_y=None, height=dp(66))
    bar = BoxLayout(size_hint=(1, None), height=dp(66), pos_hint={"x": 0, "y": 0},
                    padding=(dp(6), dp(4)))
    glass_bar(bar)
    holder.add_widget(bar)
    for key, label, pic in NAV:
        if key is None:
            bar.add_widget(Widget())
            continue
        on = home.tab == key
        t = Tap(orientation="vertical", padding=(0, dp(6)), spacing=dp(2))
        im = Image(source=A + pic + ".png", size_hint=(1, None), height=dp(24),
                   color=rgba(PINK if on else (0.72, 0.68, 0.88)))
        t.add_widget(im)
        t.add_widget(Text("[b]%s[/b]" % label if on else label, 11, PINK if on else (0.72, 0.68, 0.88),
                          halign="center", wrap=False, size_hint_y=None, height=dp(16)))
        t.bind(on_release=lambda *x, k=key: home.show(k))
        bar.add_widget(t)
    # big round "Live" mic in the middle, raised above the bar
    live = TapFloat(size_hint=(None, None), size=(dp(40), dp(40)),   # small mic inside the bar (no big raised button)
                    pos_hint={"center_x": 0.5, "center_y": 0.47})
    with live.canvas.before:
        Color(PINK[0], PINK[1], PINK[2], 0.30)
        glow = Ellipse()
        Color(*PURPLE, 1)
        e1 = Ellipse()
        Color(*PINK, 0.85)
        e2 = Ellipse(angle_start=200, angle_end=380)
        Color(1, 1, 1, 0.9)
        ring = Line(width=dp(1.6))

    def upd(w, *x):
        glow.pos, glow.size = (w.x - dp(6), w.y - dp(6)), (w.width + dp(12), w.height + dp(12))
        e1.pos, e1.size = w.pos, w.size
        e2.pos, e2.size = w.pos, w.size
        ring.circle = (w.center_x, w.center_y, w.width / 2 - dp(1))
    live.bind(pos=upd, size=upd)
    live.add_widget(Image(source=A + "nav_mic.png", size_hint=(None, None), size=(dp(20), dp(20)),
                          pos_hint={"center_x": 0.5, "center_y": 0.5}))
    live.bind(on_release=lambda *x: a.enter_room(s["room_name"], s["uid"], s["seats"]))
    holder.add_widget(live)
    pulse = Animation(size=(dp(42), dp(42)), d=0.9, t="in_out_sine") + \
        Animation(size=(dp(40), dp(40)), d=0.9, t="in_out_sine")
    pulse.repeat = True
    pulse.start(live)
    holder.bind(parent=lambda w, p: Animation.cancel_all(live) if p is None else None)
    return holder


def home_draw(self):
    import chat_tab
    self.box.clear_widgets()
    self.box.add_widget(top_bar(self))
    tabs = {"Rooms": M.RoomsTab, "Games": M.GamesTab, "Chat": chat_tab.ChatTab,
            "Family": M.FamilyTab, "Me": M.MeTab}
    if self.tab not in tabs:
        self.tab = "Rooms"
    self.box.add_widget(tabs[self.tab]())
    self.box.add_widget(bottom_bar(self))


def install(main):
    global M
    M = main
    H = main.Home
    old_init = H.__init__

    def init(self, **kw):
        old_init(self, **kw)
        try:
            self.add_widget(Particles(30), index=len(self.children))
        except Exception:
            pass
    H.__init__ = init
    H.draw = home_draw
    old_start = main.VoiceChatApp.on_start

    def on_start(self):
        old_start(self)
        try:
            show_splash(self)
        except Exception:
            pass
    main.VoiceChatApp.on_start = on_start
    main.vibe_note = note
    import social
    import rewards
    import home_vibe
    social.install(main)
    rewards.install(main)
    home_vibe.install(main)
    try:
        import updater
        updater.install(main)
    except Exception:
        pass
    # premium gifts: a big full-screen animation before the normal 3D gift
    R = main.RoomScreen
    old_play = R.play_gift

    def play_gift(self, pic, n, price, won):
        try:
            st = M.app().store
            st.d["week_gifts"] = st.d.get("week_gifts", 0) + 1
        except Exception:
            pass
        try:
            if str(pic).startswith("gift_pg_"):
                big_anim(self, pic)
        except Exception:
            pass
        return old_play(self, pic, n, price, won)
    R.play_gift = play_gift
    # entry effect light under the entering SVIP user (adds to the banner + car show)
    try:
        import look3
        old_entry = look3.entry_show

        def entry_show(room):
            old_entry(room)
            try:
                lv = look3.svip_of(M.app().store)
                if lv >= 1:
                    entry_fx(room, min(5, (lv + 1) // 2))
            except Exception:
                pass
        look3.entry_show = entry_show
    except Exception:
        pass


ANIM_FOR = {"gift_pg_dragon": "anim_dragon", "gift_pg_icedragon": "anim_dragon",
            "gift_pg_car": "anim_car", "gift_pg_heli": "anim_car"}


def big_anim(room, pic):
    from kivy.core.window import Window
    fx = room.fx
    W, H = Window.size
    import fx3d
    cy, top, bot, bh = fx3d.band(room)
    src = A + ANIM_FOR.get(pic, "anim_phoenix") + ".png"
    iw = min(W * 0.95, bh * 1.45)
    ih = iw * 0.68
    im = Image(source=src, size_hint=(None, None), size=(iw, ih), opacity=0,
               pos=(W, cy - ih / 2))
    gs = min(W * 0.9, bh * 1.05)
    glow = Image(source=A + "fx_swirl.png", size_hint=(None, None), size=(gs, gs),
                 opacity=0, pos=(W / 2 - gs / 2, cy - gs / 2))
    fx.add_widget(glow)
    fx.add_widget(im)
    a = Animation(x=(W - iw) / 2, opacity=1, d=0.7, t="out_cubic") + Animation(d=1.6) + \
        Animation(x=-W, opacity=0, d=0.7, t="in_cubic")
    a.bind(on_complete=lambda *x: (fx.remove_widget(im), fx.remove_widget(glow)))
    a.start(im)
    (Animation(opacity=0.9, d=0.6) + Animation(d=1.4) + Animation(opacity=0, d=0.8)).start(glow)


def entry_fx(room, k):
    from kivy.core.window import Window
    fx = room.fx
    W, H = Window.size
    import fx3d
    cy, top, bot, bh = fx3d.band(room)
    eh = min(dp(200), bh)
    im = Image(source=A + "entry_fx%d.png" % k, size_hint=(None, None), size=(eh * 0.75, eh),
               opacity=0, pos=(W / 2 - eh * 0.375, cy - eh / 2 - dp(20)))
    fx.add_widget(im)
    a = Animation(opacity=1, y=cy - eh / 2, d=0.6, t="out_cubic") + Animation(d=1.4) + \
        Animation(opacity=0, d=0.6)
    a.bind(on_complete=lambda *x: fx.remove_widget(im))
    a.start(im)

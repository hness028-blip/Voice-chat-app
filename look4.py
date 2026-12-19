# Look 4: emojis, round photos, flying kisses and the room header like the big apps.
#   - Emoji panel: ONE part only, big 4-column grid of all emojis (new VIBE WORLD 3D
#     emojis first, then the older ones and the fun ones: dice, lucky number).
#   - The emoji covers the person's whole photo on the seat (bounces, then pulses).
#   - Photos on seats are ROUND (the square picture is cut into a circle).
#   - Flying kiss / flying hearts: kisses and hearts fly up from your seat across the room.
#   - Room header: picture, name, Room:ID + level on the left; Share and Exit icons on the
#     right; under it a cup (room hearts) on the left and the people in the room (small
#     round photos + count) on the right.
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
import random

M = None
A = "assets/"
VW = ["love", "kiss", "cool", "tongue", "lol", "star", "cry", "angry", "shh", "think", "heart",
      "pinkheart", "broken", "thumb", "peace", "rock", "point", "ok", "hearthands", "hand", "clap"]
# VIBE WORLD's own glossy emoji set (drawn for this app, different from Second's)
# 1,000 Rs = 50,000 coins, so 4,999 coins is about 100 Rs, paid once
PAID_STICKERS = [("bear_cool", "emo_bear_cool", 4999, "Cool Bear")]
VX = ["laugh", "love", "wink", "kiss", "cool", "wow", "shy", "party", "fire", "cry", "angry", "sleepy"]
FLY = [("fly_kiss", "Flying kiss", "emo_vw_kiss", "emo_vw_heart"),
       ("fly_hearts", "Flying hearts", "emo_vw_pinkheart", "emo_vw_heart"),
       ("fly_love", "Love rain", "emo_vw_love", "emo_vw_hearthands")]


# ---------------------------------------------------------------- round photo
def make_round(img):
    """Draw the Image as a circle: hide its square drawing, paint the centre square of
    its texture inside an ellipse instead."""
    img.color = (1, 1, 1, 0)
    with img.canvas.after:
        col = Color(1, 1, 1, 1)
        el = Ellipse()

    def upd(*a):
        tex = img.texture
        if tex is None:
            el.texture = None
            return
        w, h = tex.size
        s = min(w, h)
        try:
            el.texture = tex.get_region((w - s) / 2, (h - s) / 2, s, s)
        except Exception:
            el.texture = tex
        el.pos, el.size = img.pos, img.size
        col.a = img.opacity
    img.bind(texture=upd, pos=upd, size=upd, opacity=upd)
    upd()


# ---------------------------------------------------------------- emoji on the photo
def show_emoji(seat, e):
    src = e if e.endswith(".png") else (A + "emo_%s.png" % e if not e.startswith("emo_") else A + e + ".png")
    em = seat.emo
    em.source = src
    em.pos_hint = {"center_x": 0.5, "center_y": 0.55}     # right over the photo
    Animation.cancel_all(em)
    full = dp(60)
    em.opacity = 1
    em.size = (dp(12), dp(12))
    a = Animation(size=(full * 1.25, full * 1.25), d=0.28, t="out_back") + \
        Animation(size=(full * 0.92, full * 1.06), d=0.12) + \
        Animation(size=(full * 1.06, full * 0.92), d=0.12) + \
        Animation(size=(full, full), d=0.12, t="out_quad")
    for _ in range(3):
        a += Animation(size=(full * 1.1, full * 1.1), d=0.3, t="out_sine") + \
            Animation(size=(full, full), d=0.3, t="in_sine")
    a += Animation(opacity=0, d=0.35)
    a.start(em)


def fly(room, seat, a_pic, b_pic, n=10):
    """Kisses / hearts fly up from the seat across the room and fade."""
    fx = room.fx
    x0, y0 = seat.holder.to_window(*seat.holder.center)
    for i in range(n):
        im = Image(source=A + (a_pic if i % 2 == 0 else b_pic) + ".png", size_hint=(None, None),
                   size=(dp(30), dp(30)), opacity=0)
        im.center = (x0, y0)
        fx.add_widget(im)
        tx = x0 + random.uniform(-Window.width * 0.35, Window.width * 0.35)
        ty = y0 + random.uniform(dp(160), Window.height * 0.45)
        s = random.uniform(dp(30), dp(52))
        an = Animation(d=0.08 * i) + Animation(opacity=1, d=0.15) + \
            Animation(center_x=tx, center_y=ty, size=(s, s), d=random.uniform(1.4, 2.2), t="out_quad") & \
            Animation(d=0.08 * i + 1.2) + Animation(opacity=0, d=0.8)
        an.bind(on_complete=lambda w, x, im=im: im.parent and fx.remove_widget(im))
        an.start(im)


# ---------------------------------------------------------------- emoji panel (one part)
def open_emojis(room):
    import look2
    if not room.my_seat:
        M.toast("Take a seat (mic) first")
        return
    mv, box = look2.panel(0.6)
    head = BoxLayout(size_hint_y=None, height=dp(34))
    head.add_widget(M.Text("[b]Emoji[/b]", 18, M.C.white, wrap=False))
    box.add_widget(head)
    g = GridLayout(cols=4, spacing=dp(10), size_hint_y=None, padding=(dp(4), dp(4)))
    g.bind(minimum_height=g.setter("height"))

    def cell(pic, fn, label=""):
        t = look2.Tap(orientation="vertical", size_hint_y=None, height=dp(86) if label else dp(72))
        t.add_widget(Image(source=A + pic + ".png"))
        if label:
            t.add_widget(M.Text(label, 11, (0.85, 0.85, 0.9), halign="center", wrap=False,
                                size_hint_y=None, height=dp(14)))
        t.bind(on_release=lambda *a: (mv.dismiss(), fn()))
        g.add_widget(t)

    def send(e):
        room.my_seat.show_emoji(e)
        try:
            M.app().store.task("emoji")
        except Exception:
            pass
    for key, label, a_pic, b_pic in FLY:
        cell(a_pic, lambda a_pic=a_pic, b_pic=b_pic: fly(room, room.my_seat, a_pic, b_pic), label)
    cell("emo_vw_heart", lambda: fly(room, room.my_seat, "emo_vw_heart", "emo_vw_pinkheart", 16),
         "Heart storm")
    # paid animated sticker pack (pay once with coins, then use forever)
    for key, pic, price, label in PAID_STICKERS:
        def use(key=key, pic=pic, price=price, label=label):
            st = M.app().store
            packs = st.d.setdefault("sticker_packs", [])
            if key in packs or str(st["uid"]) == "143":
                send(A + pic + ".zip")
                return
            if not st.spend(price):
                M.toast("%s costs %s coins - open Wallet" % (label, __import__("ui").fmt(price)), M.C.red)
                return
            packs.append(key)
            st.save()
            M.toast("%s unlocked!" % label, M.C.mint)
            send(A + pic + ".zip")
        st_ = M.app().store
        own = key in st_.d.get("sticker_packs", []) or str(st_["uid"]) == "143"
        cell(pic, use, label if own else "%s  %s" % (label, __import__("ui").fmt(price)))
    for e in VX:
        cell("emo_vx_" + e, lambda e=e: send("emo_vx_" + e))
    for e in VW:
        cell("emo_vw_" + e, lambda e=e: send("emo_vw_" + e))
    for e in M.EMOJIS:
        cell("emo_" + e, lambda e=e: send(e))
    sv = ScrollView(do_scroll_x=False, bar_width=0)
    sv.add_widget(g)
    box.add_widget(sv)
    mv.open()


# ---------------------------------------------------------------- header icons
class IconBtn(BoxLayout):
    def __init__(self, kind, fn, **kw):
        super().__init__(size_hint=(None, None), size=(dp(40), dp(40)), **kw)
        self.kind, self.fn = kind, fn
        with self.canvas:
            Color(1, 1, 1, 1)
            self.l1 = Line(width=dp(1.8), cap="round")
            self.l2 = Line(width=dp(1.8), cap="round")
            self.l3 = Line(width=dp(1.8))
            self.l4 = Line(width=dp(1.8))
            self.l5 = Line(width=dp(1.8))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        cx, cy = self.center
        r = dp(11)
        if self.kind == "power":            # power symbol: open circle + line
            self.l1.circle = (cx, cy - dp(1), r, 40, 320)
            self.l2.points = [cx, cy + dp(2), cx, cy + r + dp(3)]
        else:                               # share: three dots joined
            p1, p2, p3 = (cx + dp(8), cy + dp(9)), (cx - dp(8), cy), (cx + dp(8), cy - dp(9))
            self.l1.points = [*p1, *p2]
            self.l2.points = [*p2, *p3]
            self.l3.circle = (p1[0], p1[1], dp(4))
            self.l4.circle = (p2[0], p2[1], dp(4))
            self.l5.circle = (p3[0], p3[1], dp(4))

    def on_touch_up(self, t):
        if self.collide_point(*t.pos):
            self.fn()
            return True
        return super().on_touch_up(t)


def room_header(room):
    import look2
    from ui import round_bg, fmt
    s = M.app().store
    outer = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(100), spacing=dp(4))
    top = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
    pic = look2.Tap(size_hint_x=None, width=dp(54))
    round_bg(pic, (0.1, 0.1, 0.12), dp(10))
    pim = Image(source=A + "icon.png")
    pic.add_widget(pim)
    pic.bind(on_release=lambda *a: look2.open_room_info(room))
    top.add_widget(pic)
    mid = look2.Tap(orientation="vertical")
    mid.add_widget(M.Text("[b]%s[/b]" % room.title, 17, (1, 1, 1), wrap=False, shorten=True))
    r2 = BoxLayout(spacing=dp(6))
    r2.add_widget(M.Text("Room:%s" % room.rid, 12, (0.82, 0.82, 0.86), wrap=False,
                         size_hint_x=None, width=dp(112)))
    r2.add_widget(look2.pill("Lv.%d" % look2.room_level(s.d.get("room_exp", 0))[0],
                             (0.10, 0.55, 0.30), size=10))
    r2.add_widget(Widget())
    mid.add_widget(r2)
    mid.bind(on_release=lambda *a: look2.open_room_info(room))
    top.add_widget(mid)
    import room_ui
    top.add_widget(IconBtn("share", lambda: room_ui.invite(room)))
    top.add_widget(IconBtn("power", lambda: M.app().go("home", "right")))
    outer.add_widget(top)
    # second row: cup on the left, people in the room on the right
    r3 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
    cup = BoxLayout(size_hint_x=None, width=dp(84), padding=(dp(6), dp(3)), spacing=dp(4))
    round_bg(cup, (0, 0, 0, 0.45), dp(16), line=look2.GOLD)
    cup.add_widget(Image(source=A + "trophy.png" if __import__("os").path.exists(A + "trophy.png")
                         else A + "svip7.png", size_hint_x=None, width=dp(24)))
    room.trophy_lbl = M.Text("[b]%s[/b]" % fmt(sum(x.hearts for x in getattr(room, "seats", []))),
                             14, look2.GOLD, wrap=False)
    cup.add_widget(room.trophy_lbl)
    r3.add_widget(cup)
    r3.add_widget(Widget())
    room.people_row = BoxLayout(size_hint_x=None, width=dp(130), spacing=dp(-8))
    r3.add_widget(room.people_row)
    cnt = BoxLayout(size_hint_x=None, width=dp(40), padding=dp(2))
    round_bg(cnt, (1, 1, 1, 0.18), dp(18))
    room.online_cnt = M.Text("[b]1[/b]", 13, (1, 1, 1), halign="center", wrap=False)
    cnt.add_widget(room.online_cnt)
    r3.add_widget(cnt)
    outer.add_widget(r3)

    room.online_lbl = M.Text("", 1, (0, 0, 0, 0))     # voice code writes here; kept off screen

    def _online(w, txt):
        import re as _re
        m = _re.search(r"online (\d+)", txt or "")
        if m:
            room.online_cnt.text = "[b]%s[/b]" % m.group(1)
    room.online_lbl.bind(text=_online)

    def people(*a):
        row = room.people_row
        row.clear_widgets()
        ppl = [x for x in getattr(room, "seats", []) if x.user][:4]
        for p in ppl:
            im = Image(source=p.pic.source, size_hint=(None, None), size=(dp(32), dp(32)))
            make_round(im)
            row.add_widget(im)
        if not room.online_cnt.text.strip("[b]/") or room.online_cnt.text == "[b]1[/b]":
            room.online_cnt.text = "[b]%d[/b]" % max(1, len([x for x in getattr(room, "seats", []) if x.user]))
    Clock.schedule_once(people, 0.5)
    room._people_ev = Clock.schedule_interval(people, 4)
    return outer


def install(main):
    global M
    M = main
    import look2
    look2.room_header = room_header                     # look2's build() uses this
    main.Seat.show_emoji = lambda self, e: show_emoji(self, e)
    main.RoomScreen.open_emojis = lambda self: open_emojis(self)
    try:
        import room_ui
        room_ui.open_emoji_panel = lambda room: open_emojis(room)
    except Exception:
        pass
    old_init = main.Seat.__init__

    def init(self, *a, **k):
        old_init(self, *a, **k)
        make_round(self.pic)
    main.Seat.__init__ = init

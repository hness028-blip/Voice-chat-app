# Look 2: room, gift panel, profile and room info made like the popular
# voice-chat apps the owner showed (dark gold room, "NO.1" seats, room ID +
# level, gift panel with Popular / Lucky / Couple / Funny / SVIP tabs, level bar,
# count picker and Send button, full profile page with ID, level, family tag,
# SVIP and stats, Room Info sheet with room level, owner card and announcement,
# and a WIN banner when someone wins big in a game).
# main.py calls look2.install(main_module) once at start.
import traceback
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from ui import C, Text, fmt, rgba, round_bg

M = None
A = "assets/"
CYAN = (0.22, 0.85, 0.85)
GOLD = (1.0, 0.78, 0.30)
DARK = (0.07, 0.07, 0.11)


# ------------------------------------------------------------------ levels
def level_of(exp):
    """User level from coins sent (exp). Lv.1 at 0, every level needs more."""
    lv = 1
    while exp >= 2000 * lv * lv:
        lv += 1
    return lv


def level_span(exp):
    lv = level_of(exp)
    lo, hi = 2000 * (lv - 1) ** 2, 2000 * lv * lv
    return lv, (exp - lo) / float(hi - lo), hi - exp


def room_level(exp):
    lv = 1
    while exp >= 5000 * lv * lv:
        lv += 1
    lo, hi = 5000 * (lv - 1) ** 2, 5000 * lv * lv
    return lv, (exp - lo) / float(hi - lo), hi - exp


# ------------------------------------------------------------------ small parts
class Tap(ButtonBehavior, BoxLayout):
    def on_press(self):
        self.opacity = 0.75

    def on_release(self):
        self.opacity = 1


def pill(text, color, w=None, size=11, text_color=(1, 1, 1)):
    """A small rounded badge: level, family tag, SVIP, Owner ..."""
    t = Text("[b]%s[/b]" % text, size, text_color, halign="center", wrap=False,
             size_hint=(None, None), height=dp(20))
    t.texture_update()
    t.width = w or (t.texture_size[0] + dp(16))
    with t.canvas.before:
        Color(*rgba(color))
        r = RoundedRectangle(radius=[dp(10)])
        Color(1, 1, 1, 0.22)
        h = RoundedRectangle(radius=[dp(10), dp(10), 0, 0])
        Color(1.0, 0.80, 0.35, 0.9)
        ln = Line(width=dp(1.1))

    def upd(*a):
        r.pos, r.size = t.pos, t.size
        h.pos, h.size = (t.x, t.y + t.height / 2), (t.width, t.height / 2)
        ln.rounded_rectangle = (t.x, t.y, t.width, t.height, dp(10))
    t.bind(pos=upd, size=upd)
    return t


def badges(store, name=None, owner=False, uid=None):
    """Row of badges for a user: Lv, family tag, SVIP, Owner."""
    row = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(4))
    me = name is None or name == store["name"]
    exp = store["sent"] if me else (abs(hash(name)) % 400000)
    row.add_widget(pill("Lv.%d" % level_of(exp), (0.96, 0.45, 0.18)))
    fam = store["family"] if me else ""
    if fam:
        row.add_widget(pill(fam[:8], (0.55, 0.30, 0.95)))
    sv = store.svip() if me else 0
    if sv:
        row.add_widget(pill("SVIP%d" % sv, (0.85, 0.15, 0.25), text_color=GOLD))
    if owner:
        row.add_widget(pill("Owner", (0.75, 0.10, 0.10), text_color=GOLD))
    if me and str(store["uid"]) == "143":
        row.add_widget(pill("BD", (0.45, 0.15, 0.65), text_color=GOLD))
    row.add_widget(Widget())
    return row


def bar(value, fill=(1.0, 0.42, 0.30), back=(0.85, 0.85, 0.88), h=dp(8)):
    w = Widget(size_hint_y=None, height=h)
    with w.canvas:
        Color(*rgba(back))
        b = RoundedRectangle(radius=[h / 2])
        Color(*rgba(fill))
        f = RoundedRectangle(radius=[h / 2])

    def upd(*a):
        b.pos, b.size = w.pos, w.size
        f.pos, f.size = w.pos, (max(h, w.width * max(0, min(1, value))), h)
    w.bind(pos=upd, size=upd)
    return w


def panel(height=0.62, color=(0.10, 0.10, 0.16, 0.98), light=False):
    """Bottom sheet with rounded top corners (dark, or white like Room Info)."""
    mv = ModalView(size_hint=(1, height), pos_hint={"x": 0, "y": 0}, background="",
                   background_color=(0, 0, 0, 0.45), auto_dismiss=True)
    box = BoxLayout(orientation="vertical", padding=(dp(12), dp(12), dp(12), dp(8)),
                    spacing=dp(8))
    col = (1, 1, 1, 1) if light else color
    with box.canvas.before:
        Color(*col)
        r = RoundedRectangle(radius=[dp(24), dp(24), 0, 0])
    box.bind(pos=lambda *a: setattr(r, "pos", box.pos),
             size=lambda *a: setattr(r, "size", box.size))
    mv.add_widget(box)
    return mv, box


def tab_row(names, on_pick, active=0, light=False, size=15):
    row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(14))
    labels = []

    def pick(i):
        for j, lb in enumerate(labels):
            lb.color = rgba(CYAN if j == i else ((0.55, 0.55, 0.6) if light else (0.6, 0.6, 0.7)))
        on_pick(i)
    for i, nm in enumerate(names):
        lb = Text("[b]%s[/b]" % nm, size, wrap=False, halign="center",
                  size_hint_x=None)
        lb.texture_update()
        lb.width = lb.texture_size[0] + dp(6)
        lb.bind(on_touch_down=lambda w, t, i=i: w.collide_point(*t.pos) and pick(i))
        labels.append(lb)
        row.add_widget(lb)
    row.add_widget(Widget())
    Clock.schedule_once(lambda dt: pick(active), 0)
    return row


# ------------------------------------------------------------------ gift panel
TAG_COL = {"Lucky": (0.25, 0.70, 0.35), "New": (0.30, 0.75, 0.20), "Effect": (0.55, 0.30, 0.85),
           "SVIP": (0.85, 0.15, 0.25)}


# CP (relationship) types: only people with that CP can get its gifts
CP_TYPES = [("couple", "Couple", (0.95, 0.25, 0.45)), ("brother", "Brother", (0.20, 0.45, 0.95)),
            ("sister", "Sister", (0.85, 0.35, 0.85)), ("bestie", "Best Friend", (0.18, 0.76, 0.29)),
            ("cousin", "Cousin", (0.95, 0.60, 0.15)), ("relative", "Relative", (0.55, 0.40, 0.25))]
CP_NAME = {k: n for k, n, c in CP_TYPES}
CP_COL = {k: c for k, n, c in CP_TYPES}
CP_GIFTS = {   # cp type -> its own gifts (id, name, price, picture)
    "couple":  [("cp_ring", "Love Ring", 999, "gift_diamond"), ("cp_rose", "Forever Rose", 299, "gift_rose"),
                ("cp_heart", "Two Hearts", 1314, "gift_heart"), ("cp_crown", "King & Queen", 5200, "gift_crown")],
    "brother": [("br_car", "Bro Car", 1999, "gift_car"), ("br_star", "Bro Star", 199, "gift_star"),
                ("br_rocket", "Bro Rocket", 9999, "gift_rocket")],
    "sister":  [("si_cake", "Sis Cake", 499, "gift_cake"), ("si_rose", "Sis Rose", 99, "gift_rose"),
                ("si_crown", "Princess Crown", 2999, "gift_crown")],
    "bestie":  [("bf_clover", "Lucky Bestie", 199, "gift_clover"), ("bf_star", "Bestie Star", 520, "gift_star"),
                ("bf_car", "Road Trip", 3999, "gift_car")],
    "cousin":  [("co_cake", "Cousin Cake", 299, "gift_cake"), ("co_box", "Cousin Box", 699, "gift_lucky"),
                ("co_rocket", "Cousin Rocket", 6999, "gift_rocket")],
    "relative": [("re_heart", "Family Heart", 199, "gift_heart"), ("re_diamond", "Family Diamond", 999, "gift_diamond"),
                 ("re_crown", "Family Crown", 4999, "gift_crown")],
}
CP_COST = 5200      # coins to start a CP (a "CP ring")


def my_cps(store):
    return store.d.setdefault("cps", {})


def make_cp(room, to, on_done=None):
    """Pick a relationship type and start a CP with the person on that seat."""
    s = M.app().store
    mv, box = panel(0.55)
    box.add_widget(Text("[b]Make CP with %s[/b]" % to.user, 18, (1, 1, 1), size_hint_y=None,
                        height=dp(30)))
    box.add_widget(Text("Costs %s coins. Relationship gifts can only be sent to your CP." %
                        fmt(CP_COST), 12, (0.75, 0.75, 0.8), size_hint_y=None, height=dp(34)))
    g = GridLayout(cols=3, spacing=dp(8))
    for key, nm, col in CP_TYPES:
        b = Tap(orientation="vertical", padding=dp(6))
        round_bg(b, col, dp(16))
        b.add_widget(Image(source=A + CP_GIFTS[key][0][3] + ".png"))
        b.add_widget(Text("[b]%s[/b]" % nm, 14, (1, 1, 1), halign="center", size_hint_y=None,
                          height=dp(22)))

        def go(*a, key=key, nm=nm):
            if not s.spend(CP_COST):
                M.toast("Not enough coins - get more in Wallet", C.red)
                return
            my_cps(s)[to.user] = key
            s.save()
            room.say_sys("%s and %s are now %s CP!" % (s["name"], to.user, nm))
            M.app().refresh()
            mv.dismiss()
            room.play_gift(CP_GIFTS[key][0][3], 1, 9999, 0)
            if on_done:
                on_done()
        b.bind(on_release=go)
        g.add_widget(b)
    box.add_widget(g)
    mv.open()


def gift_tabs():
    G, L, F = M.GIFTS, M.LUCKY_GIFTS, M.GIF_GIFTS
    popular = [("Lucky", g) for g in L[:2]] + [("New" if g[2] < 500 else "Effect", g) for g in G]
    lucky = [("Lucky", g) for g in L]
    couple = [("CP:couple", g) for g in CP_GIFTS["couple"]]
    rel = [("CP:" + k, g) for k in ("brother", "sister", "bestie", "cousin", "relative")
           for g in CP_GIFTS[k]]
    funny = [("New", g) for g in G if g[0] in ("star", "car", "rocket", "crown")]
    svip = [("SVIP", g) for g in F]
    return [("Popular", popular), ("Lucky", lucky), ("Couple", couple), ("RelationShip", rel),
            ("Funny", funny), ("SVIP", svip)]


def open_gifts(room, target=None):
    s = M.app().store
    people = [x for x in room.seats if x.user]
    if not people:
        M.toast("No one is seated in the room")
        return
    if target is None or target.user is None:
        target = next((x for x in people if x is not room.my_seat), people[0])
    st = {"to": target, "count": 1, "gift": None, "tag": "", "tab": 0, "cell": None}
    mv, box = panel(0.66)

    # level bar like the reference
    lv, prog, left = level_span(s["sent"])
    lvl = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
    lvl.add_widget(Text("[b]Lv.%d[/b]" % lv, 16, (1, 0.55, 0.25), wrap=False,
                        size_hint_x=None, width=dp(56)))
    mid = BoxLayout(orientation="vertical", spacing=dp(3))
    mid.add_widget(Widget(size_hint_y=None, height=dp(4)))
    mid.add_widget(bar(prog, back=(0.35, 0.35, 0.42)))
    exp_lbl = Text("[color=ff6a3d]%s[/color] Exp lefts to the next level" % fmt(left), 11,
                   (0.75, 0.75, 0.8), wrap=False, size_hint_y=None, height=dp(16))
    mid.add_widget(exp_lbl)
    lvl.add_widget(mid)
    lvl.add_widget(Text("[b]Lv.%d[/b]" % (lv + 1), 16, (1, 0.55, 0.25), wrap=False,
                        size_hint_x=None, width=dp(56), halign="right"))
    box.add_widget(lvl)

    # who gets it: round avatars of everyone on mic
    to_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    to_row.add_widget(Text("To", 13, (0.7, 0.7, 0.8), wrap=False, size_hint_x=None,
                           width=dp(22)))
    av = []
    for p in people[:8]:
        t = Tap(orientation="vertical", size_hint=(None, 1), width=dp(42))
        im = Image(source=p.pic.source, size_hint_y=None, height=dp(32))
        t.add_widget(im)
        t.add_widget(Text("NO.%d" % p.n, 9, (0.8, 0.8, 0.9), halign="center", wrap=False,
                          size_hint_y=None, height=dp(12)))
        with t.canvas.before:
            t._rc = Color(0, 0, 0, 0)
            t._rl = Line(width=dp(1.4))
        t.bind(pos=lambda w, *a: setattr(w._rl, "circle", (w.center_x, w.top - dp(16), dp(17))),
               size=lambda w, *a: setattr(w._rl, "circle", (w.center_x, w.top - dp(16), dp(17))))
        av.append((t, p))
        to_row.add_widget(t)
    to_row.add_widget(Widget())
    box.add_widget(to_row)

    def pick_to(p):
        st["to"] = p
        for t, pp in av:
            t._rc.rgba = rgba(CYAN) if pp is p else (0, 0, 0, 0)
    for t, p in av:
        t.bind(on_release=lambda *a, p=p: pick_to(p))
    pick_to(st["to"] if st["to"] in [p for _, p in av] else av[0][1])

    tabs = gift_tabs()
    grid = GridLayout(cols=4, spacing=dp(6), size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    sv = ScrollView(do_scroll_x=False, bar_width=0)
    sv.add_widget(grid)

    def select(cell, tag, g):
        if st["cell"] is not None:
            st["cell"]._sel.rgba = (0, 0, 0, 0)
        st["cell"], st["gift"], st["tag"] = cell, g, tag
        cell._sel.rgba = rgba(CYAN)

    def fill(i):
        st["tab"] = i
        grid.clear_widgets()
        st["cell"] = None
        items = tabs[i][1]
        if tabs[i][0] == "SVIP" and s.svip() < M.GIF_SVIP:
            grid.add_widget(Text("Animated gifts: SVIP%d and above" % M.GIF_SVIP, 12,
                                 (0.75, 0.75, 0.8), size_hint_y=None, height=dp(30)))
            for _ in range(3):
                grid.add_widget(Widget(size_hint_y=None, height=dp(30)))
        first = None
        for tag, g in items:
            gid, gname, price, pic = g
            cell = Tap(orientation="vertical", size_hint_y=None, height=dp(112),
                       padding=(dp(2), dp(4)), spacing=0)
            with cell.canvas.before:
                cell._sel = Color(0, 0, 0, 0)
                cell._ln = Line(width=dp(1.3))
            cell.bind(pos=lambda w, *a: setattr(w._ln, "rounded_rectangle",
                                                (w.x, w.y, w.width, w.height, dp(10))),
                      size=lambda w, *a: setattr(w._ln, "rounded_rectangle",
                                                 (w.x, w.y, w.width, w.height, dp(10))))
            top = FloatLayout(size_hint_y=None, height=dp(62))
            top.add_widget(Image(source=A + pic + ".png", size_hint=(None, None),
                                 size=(dp(56), dp(56)),
                                 pos_hint={"center_x": 0.5, "center_y": 0.5}))
            if tag.startswith("CP:"):
                tg = pill(CP_NAME[tag[3:]], CP_COL[tag[3:]], size=9)
            else:
                tg = pill(tag, TAG_COL.get(tag, (0.4, 0.4, 0.5)), size=9)
            tg.height = dp(15)
            tg.pos_hint = {"x": 0.02, "top": 1}
            top.add_widget(tg)
            cell.add_widget(top)
            cell.add_widget(Text(gname, 12, (1, 1, 1), halign="center", wrap=False,
                                 shorten=True, size_hint_y=None, height=dp(18)))
            pr = BoxLayout(size_hint_y=None, height=dp(18))
            pr.add_widget(Widget())
            pr.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(14)))
            pr.add_widget(Text(fmt(price), 11, (0.85, 0.85, 0.9), wrap=False,
                               size_hint_x=None, width=dp(48)))
            pr.add_widget(Widget())
            cell.add_widget(pr)
            if tag == "SVIP" and s.svip() < M.GIF_SVIP:
                cell.opacity = 0.5
            cell.bind(on_release=lambda w, tag=tag, g=g: select(w, tag, g))
            grid.add_widget(cell)
            first = first or (cell, tag, g)
        if first:
            select(*first)
    box.add_widget(tab_row([t[0] for t in tabs], fill, size=14))
    box.add_widget(sv)

    foot = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
    wal = Tap(size_hint_x=None, width=dp(120), spacing=dp(4))
    wal.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(26)))
    coin_lbl = Text("[b]%s[/b]  >" % fmt(s["coins"]), 16, GOLD, wrap=False)
    wal.add_widget(coin_lbl)
    wal.bind(on_release=lambda *a: (mv.dismiss(), M.app().open_named("wallet")))
    foot.add_widget(wal)
    foot.add_widget(Widget())
    counts = [1, 10, 66, 99, 520, 1314]
    cnt = Tap(size_hint_x=None, width=dp(84))
    with cnt.canvas.before:
        Color(*rgba(CYAN))
        cl = Line(width=dp(1.2))
    cnt.bind(pos=lambda w, *a: setattr(cl, "rounded_rectangle", (w.x, w.y, w.width, w.height, dp(22))),
             size=lambda w, *a: setattr(cl, "rounded_rectangle", (w.x, w.y, w.width, w.height, dp(22))))
    cnt_lbl = Text("[b]1[/b]   ^", 16, (1, 1, 1), halign="center", wrap=False)
    cnt.add_widget(cnt_lbl)

    def next_count(*a):
        i = (counts.index(st["count"]) + 1) % len(counts)
        st["count"] = counts[i]
        cnt_lbl.text = "[b]%d[/b]   ^" % counts[i]
    cnt.bind(on_release=next_count)
    foot.add_widget(cnt)
    send_b = Tap(size_hint_x=None, width=dp(96))
    round_bg(send_b, CYAN, dp(22))
    send_b.add_widget(Text("[b]Send[/b]", 18, (1, 1, 1), halign="center", wrap=False))
    foot.add_widget(send_b)
    box.add_widget(foot)

    def send(*a):
        if not st["gift"]:
            return
        gid, gname, price, pic = st["gift"]
        is_gif = st["tag"] == "SVIP"
        if st["tag"].startswith("CP:"):
            need = st["tag"][3:]
            have = my_cps(s).get(st["to"].user)
            if have != need:
                M.toast("%s gifts are only for your %s CP" % (CP_NAME[need], CP_NAME[need]), C.red)
                mv.dismiss()
                make_cp(room, st["to"])
                return
        lucky = st["tag"] == "Lucky"
        n = 1 if is_gif else st["count"]
        if is_gif and s.svip() < M.GIF_SVIP:
            M.toast("Animated gifts unlock at SVIP%d" % M.GIF_SVIP, C.red)
            return
        total = price * n
        if not s.spend(total):
            M.toast("Not enough coins - get more in Wallet", C.red)
            return
        to = st["to"]
        to.add_hearts(total)
        s["sent"] = s["sent"] + total
        if s["family"]:
            s["family_exp"] = s["family_exp"] + total
        s.d["room_exp"] = s.d.get("room_exp", 0) + total
        try:
            if room.is_owner():
                import room_rewards
                room_rewards.add_revenue(s, total)
        except Exception:
            pass
        s.save()
        s.task("gift")
        room.add_line("[b]%s[/b] sent [b]%s[/b] %s x%d" % (
            M.name_markup(s["name"], s), to.user, gname, n), C.text)
        won = 0
        if lucky:
            best = 0
            for _ in range(n):
                w, m = s.lucky_return(price)
                won += w
                best = max(best, m)
            if won:
                s.add(won)
                room.say_sys("LUCKY! %s won %s coins (x%d)" % (s["name"], fmt(won), best))
                if won >= 5000:
                    win_banner("Lucky gift", won)
        coin_lbl.text = "[b]%s[/b]  >" % fmt(s["coins"])
        lv2, prog2, left2 = level_span(s["sent"])
        exp_lbl.text = "[color=ff6a3d]%s[/color] Exp lefts to the next level" % fmt(left2)
        M.app().refresh()
        mv.dismiss()
        if is_gif:
            room.play_gif(gid)
        else:
            room.play_gift(pic, n, price, won)
            try:                       # then the gift flies to the person, big -> small, a line for many
                import giftfly
                if "rocket" in str(pic):
                    giftfly.rocket_launch(room)     # rocket: rises from the bottom over the whole room screen
                giftfly.fly(room, pic, to, n)
            except Exception:
                traceback.print_exc()
            try:                       # big gifts and every rocket: worldwide banner for everyone
                import worldgift
                if price >= worldgift.WORLD_PRICE or "rocket" in str(pic):
                    worldgift.send(s, gname, pic, n, getattr(to, "user", "") or "", getattr(room, "title", ""),
                                   str(getattr(room, "rid", "")))
            except Exception:
                traceback.print_exc()
    send_b.bind(on_release=send)
    mv.open()


# ------------------------------------------------------------------ WIN banner
def win_banner(game, amount, who=None):
    """Gold 'WIN' strip that slides across the room when someone wins big."""
    try:
        a = M.app()
        if a.sm.current != "room":
            return
        room = a.room
        who = who or a.store["name"]
        W, H = Window.size
        b = BoxLayout(size_hint=(None, None), size=(W * 0.92, dp(56)), padding=(dp(12), dp(6)),
                      spacing=dp(8))
        round_bg(b, (0.55, 0.30, 0.05, 0.95), dp(28), line=GOLD)
        b.add_widget(Text("[b]WIN[/b]", 20, (1, 0.25, 0.2), wrap=False, size_hint_x=None,
                          width=dp(52), outline_width=2, outline_color=(1, 0.9, 0.4, 1)))
        b.add_widget(Text("[b]%s[/b]\n%s" % (who, game), 12, (1, 1, 1), wrap=False))
        b.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(26)))
        b.add_widget(Text("[b]Got %s[/b]" % fmt(amount), 18, GOLD, wrap=False,
                          size_hint_x=None, width=dp(110)))
        b.pos = (W, H - dp(150))
        room.fx.add_widget(b)
        anim = Animation(x=(W - b.width) / 2, d=0.5, t="out_back") + Animation(d=2.5) + \
            Animation(x=-W, d=0.5, t="in_quad")
        anim.bind(on_complete=lambda *x: b.parent and room.fx.remove_widget(b))
        anim.start(b)
    except Exception:
        pass


# ------------------------------------------------------------------ profile page
TEAL = (0.03, 0.16, 0.18)
TEAL2 = (0.06, 0.24, 0.27)


def roles(store, me):
    """Role badges like the big apps. The owner (ID 143) holds them all."""
    if me and str(store["uid"]) == "143":
        return [("OWNER", (0.80, 0.08, 0.08)), ("CEO", (0.85, 0.60, 0.05)), ("Official", (0.10, 0.45, 0.85)),
                ("Agency", (0.55, 0.10, 0.12)), ("BD", (0.60, 0.20, 0.05)), ("Seller", (0.75, 0.35, 0.05))]
    if me and store.d.get("role"):
        return [role_tag(store.d["role"])]
    return []


ROLE_COL = {"Super Admin": (0.85, 0.65, 0.10), "CS": (0.10, 0.60, 0.45), "Manager": (0.45, 0.20, 0.80), "Reseller": (0.85, 0.45, 0.05),
            "Admin": (0.80, 0.10, 0.30), "Agency": (0.55, 0.10, 0.12), "Host": (0.90, 0.25, 0.55),
            "BD": (0.60, 0.20, 0.05), "Agent": (0.69, 0.19, 0.42), "Official": (0.10, 0.45, 0.85)}


def role_tag(rl):
    return (rl, ROLE_COL.get(rl, (0.4, 0.4, 0.5)))


WARM = (0.20, 0.07, 0.04)
WARM2 = (0.36, 0.14, 0.06)


def section_card(title):
    c = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(14), dp(10)),
                  spacing=dp(8))
    round_bg(c, WARM2, dp(18), line=(0.95, 0.55, 0.20))
    c.add_widget(Text("[b]( %s )[/b]" % title, 17, GOLD, size_hint_y=None, height=dp(24)))
    return c


def open_profile_page(name=None, uid=None, seat=None, room=None, info=None):
    a = M.app()
    s = a.store
    # it is me only by my own ID (another account with the same name is NOT me)
    me = (str(uid) == str(s["uid"])) if uid else (name is None or name == s["name"])
    name = name or s["name"]
    uid = str(uid or (s["uid"] if me else ""))
    if not me and info is None and uid.isdigit():
        # load the person's real VIP / SVIP / levels / family / followers first, then open
        def _got(r, e):
            open_profile_page(name, uid, seat, room, info=(r if (r and r.get("found")) else {}))
        M._bg_call(lambda: s._post("/vc/user", {"uid": uid, "me": "" if s.hidden() else s["uid"]}), _got)
        return
    info = info or {}
    try:
        import look5 as _l5x
        WL = _l5x.wealth_lv(s) if me else max(1, int(info.get("wl", 0) or 1))
        CL = _l5x.charm_lv(s) if me else max(1, int(info.get("cl", 0) or 1))
        VIPX = _l5x.vip_lv(s) if me else int(info.get("vip", 0) or 0)
    except Exception:
        WL, CL, VIPX = 1, 1, 0
    mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 1),
                   auto_dismiss=False)
    root = BoxLayout(orientation="vertical")
    with root.canvas.before:
        Color(*WARM, 1)
        bgr = Rectangle()
    root.bind(pos=lambda *x: setattr(bgr, "pos", root.pos),
              size=lambda *x: setattr(bgr, "size", root.size))
    sc = ScrollView(do_scroll_x=False, bar_width=0)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                    padding=(dp(12), 0, dp(12), dp(16)))
    col.bind(minimum_height=col.setter("height"))

    # cover photo with the avatar frame on the left and the SVIP emblem on the right
    cover = FloatLayout(size_hint_y=None, height=dp(300))
    cover.add_widget(Image(source=(M.social.avatar_src(s) if me else A + "avatar.png"),
                           fit_mode="cover", size_hint=(1.08, 1), pos_hint={"center_x": 0.5, "y": 0}))
    fade = Widget(size_hint=(1.1, 0.3), pos_hint={"center_x": 0.5, "y": 0})
    with fade.canvas:
        Color(*WARM, 0.9)
        fr = Rectangle()
    fade.bind(pos=lambda w, *x: setattr(fr, "pos", w.pos), size=lambda w, *x: setattr(fr, "size", w.size))
    cover.add_widget(fade)
    back = Tap(size_hint=(None, None), size=(dp(42), dp(42)), pos_hint={"x": 0.0, "top": 0.96})
    round_bg(back, (0, 0, 0, 0.5), dp(21))
    back.add_widget(Text("[b]<[/b]", 22, (1, 1, 1), halign="center"))
    back.bind(on_release=lambda *x: mv.dismiss())
    cover.add_widget(back)
    vis = Text("Today's visitors: %d" % (s.d.get("visitors_count", s.d.get("visitors", 0)) if me else int(info.get("visitors", 0) or 0)), 12, (1, 1, 1), halign="center",
               size_hint=(None, None), width=dp(150), height=dp(28), pos_hint={"right": 0.98, "top": 0.95})
    round_bg(vis, (0, 0, 0, 0.5), dp(14))
    cover.add_widget(vis)
    # AYOME style: big round picture with the worn frame (wings for high SVIP), family tag under it
    fam_av = FloatLayout(size_hint=(None, None), size=(dp(132), dp(140)), pos_hint={"x": -0.01, "y": -0.04})
    if me:
        _ph = M.social.avatar_widget(dp(128), s)
        _ph.pos_hint = {"center_x": 0.5, "top": 1}
    else:
        _ph = FloatLayout(size_hint=(None, None), size=(dp(128), dp(128)), pos_hint={"center_x": 0.5, "top": 1})
        with _ph.canvas.before:
            Color(*GOLD, 1)
            _ring = Ellipse()

        def _rl(*x):
            _ring.pos = (_ph.center_x - dp(45), _ph.center_y - dp(45))
            _ring.size = (dp(90), dp(90))
        _ph.bind(pos=_rl, size=_rl)
        _img = Image(source=A + "avatar.png", fit_mode="cover", size_hint=(None, None), size=(dp(84), dp(84)),
                     pos_hint={"center_x": 0.5, "center_y": 0.5})
        try:
            from look4 import make_round
            make_round(_img)
        except Exception:
            pass
        _ph.add_widget(_img)
    fam_av.add_widget(_ph)
    fam = s["family"] if me else str(info.get("fam", "") or "")
    if fam:
        ft = pill("FAMILY " + ("LEADER" if me else fam[:8].upper()), (0.30, 0.15, 0.45), size=9, text_color=GOLD)
        ft.pos_hint = {"center_x": 0.5, "y": 0.0}
        fam_av.add_widget(ft)
    cover.add_widget(fam_av)
    sv_lv = s.svip() if me else int(info.get("svip", 0) or 0)
    if uid == "143":
        sv_lv, VIPX = 8, 8
    if sv_lv:
        emb = FloatLayout(size_hint=(None, None), size=(dp(110), dp(110)),
                          pos_hint={"right": 1.0, "y": -0.05})
        emb.add_widget(Image(source=A + "svip%d.png" % min(sv_lv, 8), size_hint=(1, 1),
                             pos_hint={"x": 0, "y": 0}))
        emb.add_widget(pill("SVIP%d" % sv_lv, (0.80, 0.10, 0.15), text_color=GOLD))
        cover.add_widget(emb)
    col.add_widget(cover)

    # name, level, country, online
    nm_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
    _own = uid == "143"
    nm_lbl = Text(M.owner_name_markup(30) if _own else "[b]%s[/b]" % name.upper(), 26, (0.45, 0.80, 1.0) if not sv_lv else GOLD,
                  wrap=False, size_hint_x=None, outline_width=1, outline_color=(0, 0, 0, 0.6))
    nm_lbl.texture_update()
    nm_lbl.width = nm_lbl.texture_size[0] + dp(4)
    nm_row.add_widget(nm_lbl)
    nm_row.add_widget(pill("%d" % WL, (0.20, 0.30, 0.70)))
    nm_row.add_widget(pill(s.d.get("country", "PK"), (0.05, 0.40, 0.15)))
    on = pill("On-line", (0.03, 0.22, 0.12), text_color=(0.3, 0.95, 0.4))
    nm_row.add_widget(on)
    nm_row.add_widget(Widget())
    col.add_widget(nm_row)
    id_row = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(6))
    _special = _own or (me and s.d.get("pretty_id")) or bool(info.get("pretty"))
    idp = pill("ID  %s" % uid, (0.85, 0.10, 0.16) if _special else (0.55, 0.30, 0.12), size=13 if _special else 12)
    id_row.add_widget(idp)
    cp = Tap(size_hint_x=None, width=dp(46))
    cp.add_widget(Text("copy", 11, (0.75, 0.85, 0.85), halign="center"))
    cp.bind(on_release=lambda *x: (Clipboard.copy(str(uid)), M.toast("ID copied")))
    id_row.add_widget(cp)
    id_row.add_widget(Widget())
    col.add_widget(id_row)

    # badge rows: SVIP, VIP/level, wealth, charm, family tag, then roles
    b1 = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(6))
    if sv_lv:
        b1.add_widget(pill("SVIP%d" % sv_lv, (0.65, 0.08, 0.12), text_color=GOLD))
    try:
        import fx_real
        b1.add_widget(Image(source=fx_real.id_level_pic(WL), anim_delay=0.1,
                            size_hint_x=None, width=dp(26)))
    except Exception:
        pass
    try:
        import look5 as _l5
        _v1 = VIPX
        if _v1 > 0:
            b1.add_widget(_l5.vip_badge(_v1, dp(24)))
    except Exception:
        pass
    b1.add_widget(pill("Lv.%d" % WL, (0.45, 0.30, 0.05), text_color=GOLD))
    b1.add_widget(pill("W %d" % WL, (0.15, 0.30, 0.65)))
    b1.add_widget(pill("C %d" % CL,
                       (0.10, 0.45, 0.55)))
    if fam:
        try:
            import look5 as _l5f
            b1.add_widget(_l5f.family_badge(fam, dp(24)))
        except Exception:
            b1.add_widget(pill(fam[:10], (0.25, 0.15, 0.40), text_color=GOLD))
    b1.add_widget(Widget())
    col.add_widget(b1)
    rl = roles(s, me) if (me or uid != "143") else roles(s, True)
    if not me and uid != "143" and info.get("role"):
        rl = [role_tag(info["role"])]
    if uid == "143" and not me:
        rl = [("OWNER", (0.80, 0.08, 0.08)), ("CEO", (0.85, 0.60, 0.05)), ("Official", (0.10, 0.45, 0.85))]
    if rl:
        b2 = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(6))
        for nm_, c_ in rl:
            b2.add_widget(pill(nm_, c_, text_color=GOLD, size=12))
        b2.add_widget(Widget())
        col.add_widget(b2)
    bio = (s.d.get("bio", "") if me else "") or "Hello! Welcome to my profile."
    col.add_widget(Text(bio, 13, (0.80, 0.85, 0.85), size_hint_y=None, height=dp(34)))

    # stats card
    stats = BoxLayout(size_hint_y=None, height=dp(78), padding=(dp(8), dp(10)))
    round_bg(stats, WARM2, dp(18), line=(0.95, 0.55, 0.20))
    fol = len(s.d.get("following", [])) if me else int(info.get("following", 0) or 0)
    fans = int(s.d.get("fans", 0) or len(s.d.get("followers_ids", []))) if me else int(info.get("followers", 0) or 0)
    sent = s["sent"] if me else 0
    recv = s.d.get("received", 0) if me else (seat.hearts if seat else 0)
    for v, k in ((fol, "Following"), (fans, "Follower"), (sent, "Send"), (recv, "Receive")):
        c = BoxLayout(orientation="vertical")
        c.add_widget(Text(k, 12, (0.75, 0.82, 0.82), halign="center"))
        c.add_widget(Text("[b]%s[/b]" % fmt(v), 20, (1, 1, 1), halign="center"))
        stats.add_widget(c)
    col.add_widget(stats)

    # nameplates
    npc = section_card("Nameplate")
    npc.height = dp(96)
    nr = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(10))
    plates = []
    if fam:
        plates.append(("Family Leader" if me else "Family Member", (0.30, 0.15, 0.45)))
    if me and str(s["uid"]) == "143":
        plates = [("Family Member", (0.30, 0.15, 0.45)), ("Family Leader", (0.30, 0.15, 0.45))]
    import art as _art
    _owner = uid == "143"
    try:
        import look5 as _l5n
        _vip = VIPX
    except Exception:
        _vip = 0
    nr.height = dp(56)
    try:
        import store5 as _s5
        _pk = s.d.get("name_plate", "") if me else ""
        for _k, _nm, _pic, _pd in _s5.PLATES:
            if _k == _pk and _s5.owned(_k):
                nr.add_widget(_s5.name_plate(_pic, M.owner_name_markup(14) if _owner else name, dp(50)))
    except Exception:
        pass
    if _vip > 0 or sv_lv >= 5 or _owner:
        nr.add_widget(_art.Art(_art.nameplate_for(_vip, sv_lv, _owner), size_hint_x=None, width=dp(150)))
    for t_, c_ in plates:
        if t_ in ("Family Leader", "Family Member"):
            import fx_real
            p_ = Image(source=fx_real.anim("nameplate_leader" if t_ == "Family Leader" else "nameplate_member"),
                       size_hint_x=None, width=dp(130), anim_delay=0.1)
        else:
            p_ = pill(t_, c_, size=14, text_color=GOLD)
            p_.height = dp(28)
        nr.add_widget(p_)
    nr.add_widget(Widget())
    npc.add_widget(nr)

    # badges (medals): SVIP medals + level medals
    bdc = section_card("Medal gallery")
    bg_ = GridLayout(cols=5, spacing=dp(8), size_hint_y=None, height=dp(130))
    have = sv_lv
    bg_.cols = 4
    bg_.height = dp(330)
    import art as _art2
    if me and str(s["uid"]) == "143":
        bg_.add_widget(_art2.Art("bd_owner"))
    if fam:
        bg_.add_widget(_art2.Art("bd_family_elite" if me else "bd_family"))
    for k in range(1, 9):
        im = _art2.Art("badge_svip%d" % k)
        im.opacity = 1 if k <= have else 0.25
        bg_.add_widget(im)
    lvl = WL
    for pic, need in (("badge_mic", 1), ("badge_flame", 3), ("badge_diamond", 5), ("badge_shield", 8),
                      ("badge_wealth", 12), ("badge_crown", 20)):
        import fx_real
        im = Image(source=fx_real.anim(pic), anim_delay=0.1)
        im.opacity = 1 if lvl >= need or (me and str(s["uid"]) == "143") else 0.25
        bg_.add_widget(im)
    bdc.height = dp(380)
    bdc.add_widget(bg_)

    # Relationship / Honor / Dynamic
    body = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(170))

    def _put(w):
        if w.parent:
            w.parent.remove_widget(w)
        body.add_widget(w)
        body.height = w.height

    def show_tab(i):
        body.clear_widgets()
        if i == 0:
            dc = section_card("Posts")
            dc.height = dp(120)
            dc.add_widget(Text("No posts yet", 14, (0.95, 0.85, 0.75)))
            _put(dc)
        elif i == 1:
            dr = section_card("Dress")
            g = GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(120))
            # what is really worn: own items, else what the VIP / SVIP level gives
            worn = {}
            try:
                import look5 as _l5w
                if me:
                    for t_ in _l5w.worn_items(s):
                        worn.setdefault(t_[3], t_[2])
            except Exception:
                pass
            if sv_lv:
                worn.setdefault("frame", "frame_pulse_svip%d" % min(sv_lv, 8))
                worn.setdefault("car", "vehicle_%d" % min(sv_lv, 6))
                worn.setdefault("bubble", "bubble_svip%d" % min(sv_lv, 8))
            for key, lab in (("frame", "Frame"), ("car", "Vehicle"), ("bubble", "Bubble")):
                cell = BoxLayout(orientation="vertical")
                round_bg(cell, (0.45, 0.18, 0.08), dp(12))
                v = str(worn.get(key) or "")
                if v:
                    try:
                        import art as _a3
                        cell.add_widget(_a3.Art(v))
                    except Exception:
                        cell.add_widget(Image(source=A + "%s.png" % v))
                else:
                    cell.add_widget(Text("-", 20, (0.8, 0.7, 0.6), halign="center"))
                cell.add_widget(Text(lab, 12, GOLD, halign="center", size_hint_y=None, height=dp(18)))
                g.add_widget(cell)
            dr.add_widget(g)
            dr.height = dp(170)
            box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
            box.add_widget(dr)
            if npc.parent:
                npc.parent.remove_widget(npc)
            box.add_widget(npc)
            box.height = dr.height + npc.height + dp(10)
            _put(box)
        elif i == 2:
            _put(bdc)
        elif i == 3:
            cpc = section_card("CP")
            cpc.height = dp(160)
            cps = dict(my_cps(s)) if me else ({s["name"]: my_cps(s)[name]} if name in my_cps(s) else {})
            if not cps:
                cpc.add_widget(Text("No CP yet", 13, (0.95, 0.85, 0.75)))
            for who, k in list(cps.items())[:4]:
                r = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(26))
                r.add_widget(pill(CP_NAME.get(k, k), CP_COL.get(k, (0.5, 0.5, 0.5))))
                r.add_widget(Text("[b]%s[/b]" % who, 14, (1, 1, 1)))
                cpc.add_widget(r)
            if not me and room is not None and seat is not None and name not in my_cps(s):
                bt = Tap(size_hint_y=None, height=dp(36))
                round_bg(bt, (0.95, 0.25, 0.45), dp(18))
                bt.add_widget(Text("[b]Make CP[/b]", 14, (1, 1, 1), halign="center"))
                bt.bind(on_release=lambda *x: (mv.dismiss(), make_cp(room, seat)))
                cpc.add_widget(bt)
            _put(cpc)
        else:
            hc = section_card("Gift")
            hc.height = dp(200)
            g = GridLayout(cols=5, spacing=dp(6))
            for gid, gname, price, pic in M.GIFTS[:15]:
                g.add_widget(Image(source=A + pic + ".png"))
            hc.add_widget(g)
            _put(hc)
    col.add_widget(tab_row(["Posts", "Dress", "Medal gallery", "Relationship", "Gift"], show_tab, active=1, size=13))
    col.add_widget(body)
    sc.add_widget(col)
    root.add_widget(sc)

    if not me and room is not None and seat is not None:
        acts = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(8), padding=(dp(10), dp(8)))
        with acts.canvas.before:
            Color(*WARM2, 1)
            ar = Rectangle()
        acts.bind(pos=lambda *x: setattr(ar, "pos", acts.pos),
                  size=lambda *x: setattr(ar, "size", acts.size))

        def act(txt, col_, fn):
            bt = Tap()
            round_bg(bt, col_, dp(20))
            bt.add_widget(Text("[b]%s[/b]" % txt, 14, (1, 1, 1), halign="center"))
            bt.bind(on_release=lambda *x: (mv.dismiss(), fn()))
            acts.add_widget(bt)
        act("Gift", (0.85, 0.50, 0.10), lambda: room.open_gifts(seat))
        if seat.user not in my_cps(s):
            act("Make CP", (0.85, 0.20, 0.40), lambda: make_cp(room, seat))
        act("More", (0.10, 0.55, 0.60), lambda: M.RoomScreen._old_profile(room, seat))
        root.add_widget(acts)
    mv.add_widget(root)
    mv.open()


# ------------------------------------------------------------------ room info
def open_room_info(room):
    s = M.app().store
    mv, box = panel(0.6, light=True)
    body = BoxLayout(orientation="vertical", spacing=dp(10))

    def show(i):
        body.clear_widgets()
        if i == 1:
            g = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
            g.bind(minimum_height=g.setter("height"))
            for st in room.seats:
                if st.user:
                    r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
                    r.add_widget(Image(source=st.pic.source, size_hint_x=None, width=dp(38)))
                    r.add_widget(Text("[b]%s[/b]   NO.%d" % (st.user, st.n), 14, (0.2, 0.2, 0.25)))
                    g.add_widget(r)
            sv = ScrollView(do_scroll_x=False)
            sv.add_widget(g)
            body.add_widget(sv)
            return
        top = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        top.add_widget(Image(source=A + "icon.png", size_hint_x=None, width=dp(66)))
        mid = BoxLayout(orientation="vertical")
        mid.add_widget(Text("[b]%s[/b]" % room.title, 18, (0.15, 0.15, 0.2), wrap=False,
                            shorten=True))
        rl = room_level(s.d.get("room_exp", 0))[0]
        r2 = BoxLayout(spacing=dp(6))
        r2.add_widget(pill("Lv.%d" % rl, (0.10, 0.55, 0.30)))
        r2.add_widget(Text("Room:%s" % room.rid, 13, (0.4, 0.4, 0.45), wrap=False))
        mid.add_widget(r2)
        top.add_widget(mid)
        if room.is_owner():
            sb = Tap(size_hint=(None, None), size=(dp(100), dp(38)))
            round_bg(sb, CYAN, dp(19))
            sb.add_widget(Text("[b]Settings[/b]", 14, (1, 1, 1), halign="center"))
            sb.bind(on_release=lambda *x: room_settings(room, mv))
            top.add_widget(sb)
        body.add_widget(top)
        lv, prog, left = room_level(s.d.get("room_exp", 0))
        body.add_widget(Text("[b]Room Level[/b]", 17, (0.15, 0.15, 0.2), size_hint_y=None,
                             height=dp(24)))
        lr = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(8))
        lr.add_widget(Text("[b]Lv.%d[/b]" % lv, 15, (0.75, 0.5, 0.1), wrap=False,
                           size_hint_x=None, width=dp(50)))
        bb = BoxLayout(orientation="vertical", padding=(0, dp(7)))
        bb.add_widget(bar(prog, fill=(0.85, 0.55, 0.2)))
        lr.add_widget(bb)
        lr.add_widget(Text("[b]Lv.%d[/b]" % (lv + 1), 15, (0.75, 0.5, 0.1), wrap=False,
                           size_hint_x=None, width=dp(50)))
        body.add_widget(lr)
        body.add_widget(Text("[color=ff6a3d]%s Exp[/color] lefts to the next level" % fmt(left),
                             12, (0.45, 0.45, 0.5), halign="center", size_hint_y=None,
                             height=dp(18)))
        oc = BoxLayout(size_hint_y=None, height=dp(78), padding=(dp(10), dp(8)), spacing=dp(10))
        round_bg(oc, (0.93, 0.98, 0.85), dp(16))
        oc.add_widget(Image(source=A + "avatar.png", size_hint_x=None, width=dp(56)))
        ocb = BoxLayout(orientation="vertical", spacing=dp(4))
        owner_name = s["name"] if room.is_owner() else room.title.split(" Room")[0]
        ocb.add_widget(Text("[b]%s[/b]" % owner_name, 16, (0.15, 0.15, 0.2), wrap=False))
        ocb.add_widget(badges(s, None if room.is_owner() else owner_name, owner=True))
        oc.add_widget(ocb)
        body.add_widget(oc)
        body.add_widget(Text("[b]Announcement[/b]", 17, (0.15, 0.15, 0.2), size_hint_y=None,
                             height=dp(24)))
        body.add_widget(Text(s.d.get("announce", "") or "Welcome! Be kind and respect everyone.",
                             14, (0.45, 0.45, 0.5), size_hint_y=None, height=dp(40)))
        body.add_widget(Widget())
    box.add_widget(tab_row(["Room Info", "Member(%d)" % sum(1 for x in room.seats if x.user)],
                           show, light=True, size=17))
    box.add_widget(body)
    mv.open()


def room_settings(room, parent):
    s = M.app().store
    mv, box = panel(0.5, light=True)
    box.add_widget(Text("[b]Room settings[/b]", 18, (0.15, 0.15, 0.2), size_hint_y=None,
                        height=dp(28)))
    nm = TextInput(text=s["room_name"], multiline=False, size_hint_y=None, height=dp(44),
                   hint_text="Room name")
    an = TextInput(text=s.d.get("announce", ""), size_hint_y=None, height=dp(90),
                   hint_text="Announcement")
    box.add_widget(nm)
    box.add_widget(an)
    sb = Tap(size_hint_y=None, height=dp(46))
    round_bg(sb, CYAN, dp(23))
    sb.add_widget(Text("[b]Save[/b]", 16, (1, 1, 1), halign="center"))

    def save(*x):
        s["room_name"] = nm.text.strip()[:30] or s["room_name"]
        s["announce"] = an.text.strip()[:200]
        room.title = s["room_name"]
        mv.dismiss()
        parent.dismiss()
        room.build()
        M.toast("Saved")
    sb.bind(on_release=save)
    box.add_widget(sb)
    box.add_widget(Widget())
    mv.open()


# ------------------------------------------------------------------ room header
def room_header(room):
    """Top of the room like the reference: room picture, name, Room:ID + level,
    share and leave buttons, trophy and online count."""
    s = M.app().store
    outer = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(96), spacing=dp(4))
    top = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
    pic = Tap(size_hint_x=None, width=dp(52))
    round_bg(pic, (0.1, 0.1, 0.12), dp(10))
    pic.add_widget(Image(source=A + "icon.png"))
    pic.bind(on_release=lambda *a: open_room_info(room))
    top.add_widget(pic)
    mid = Tap(orientation="vertical")
    title = room.title
    if s.has("Colored room name"):
        title = "[color=%s]%s[/color]" % (M.hexc(C.main), title)
    mid.add_widget(Text("[b]%s[/b]" % title, 17, (1, 1, 1), wrap=False, shorten=True))
    r2 = BoxLayout(spacing=dp(6))
    r2.add_widget(Text("Room:%s" % room.rid, 12, (0.8, 0.8, 0.85), wrap=False,
                       size_hint_x=None, width=dp(110)))
    # the voice code keeps writing "ID | online N | awaaz ON" into online_lbl; keep that
    # label OFF the screen (it overlapped the header) and only show the number of people
    room.online_lbl = Text("", 1, (0, 0, 0, 0))

    def _online(w, txt):
        import re as _re
        m = _re.search(r"online (\d+)", txt or "")
        if m and getattr(room, "online_cnt", None) is not None:
            room.online_cnt.text = "[b]%s[/b] on" % m.group(1)
    room.online_lbl.bind(text=_online)
    r2.add_widget(pill("Lv.%d" % room_level(s.d.get("room_exp", 0))[0], (0.10, 0.55, 0.30), size=10))
    r2.add_widget(Widget())
    mid.add_widget(r2)
    mid.bind(on_release=lambda *a: open_room_info(room))
    top.add_widget(mid)

    def icon_btn(txt, fn):
        b = Tap(size_hint_x=None, width=dp(42))
        b.add_widget(Text("[b]%s[/b]" % txt, 20, (1, 1, 1), halign="center"))
        b.bind(on_release=lambda *a: fn())
        return b
    top.add_widget(icon_btn("%d" % room.nseats, room.change_seats))
    top.add_widget(icon_btn("<<", lambda: M.room_ui.invite(room)))
    top.add_widget(icon_btn("X", lambda: M.app().go("home", "right")))
    outer.add_widget(top)
    r3 = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(6))
    tro = BoxLayout(size_hint_x=None, width=dp(76), padding=(dp(6), dp(3)), spacing=dp(4))
    round_bg(tro, (0, 0, 0, 0.45), dp(14), line=GOLD)
    tro.add_widget(Image(source=A + "svip7.png", size_hint_x=None, width=dp(22)))
    room.trophy_lbl = Text("[b]%s[/b]" % fmt(sum(x.hearts for x in getattr(room, "seats", []))),
                           13, GOLD, wrap=False)
    tro.add_widget(room.trophy_lbl)
    r3.add_widget(tro)
    r3.add_widget(Widget())
    onl = BoxLayout(size_hint_x=None, width=dp(64), padding=(dp(6), dp(3)))
    round_bg(onl, (0, 0, 0, 0.45), dp(14))
    room.online_cnt = Text("[b]%d[/b] on" % (1 if room.real_voice() else 1 + len(M.BOTS)), 12,
                           (1, 1, 1), halign="center", wrap=False)
    onl.add_widget(room.online_cnt)
    r3.add_widget(onl)
    outer.add_widget(r3)
    return outer


# ------------------------------------------------------------------ install
def install(main):
    global M
    M = main
    RS = main.RoomScreen
    RS._old_profile = RS.open_profile
    RS.open_gifts = lambda self, target=None: open_gifts(self, target)
    RS.open_profile = lambda self, seat: open_profile_page(seat.user, getattr(seat, "uid", None),
                                                           seat, self)
    old_build = RS.build

    def build(self):
        old_build(self)
        b = self.body
        if b.children:
            old_top = b.children[-1]               # first widget added = old header card
            b.remove_widget(old_top)
            b.add_widget(room_header(self), index=len(b.children))
        for st in self.seats:
            if st.user is None:
                st.name.text = "NO.%d" % st.n
    RS.build = build

    old_set = main.Seat.set_user

    def set_user(self, user, svip=0, me=False):
        old_set(self, user, svip, me)
        if user is None:
            self.name.text = "NO.%d" % self.n
    main.Seat.set_user = set_user

    old_add = main.Seat.add_hearts

    def add_hearts(self, n):
        old_add(self, n)
        r = self.room
        if getattr(r, "trophy_lbl", None) is not None:
            r.trophy_lbl.text = "[b]%s[/b]" % fmt(sum(x.hearts for x in r.seats))
    main.Seat.add_hearts = add_hearts
    _install_more(main)


# ------------------------------------------------------------------ SVIP page
# SVIP 1-8, each with its own colour, bought for 30 days with coins (or reached by
# recharging). Prices like the reference app.
SVIP_PRICE = {1: 10000, 2: 28000, 3: 98000, 4: 210000, 5: 350000, 6: 630000, 7: 980000,
              8: 1610000}
SVIP_THEME = {1: (0.10, 0.30, 0.25), 2: (0.06, 0.25, 0.45), 3: (0.08, 0.18, 0.50),
              4: (0.40, 0.18, 0.05), 5: (0.45, 0.10, 0.05), 6: (0.35, 0.06, 0.45),
              7: (0.42, 0.30, 0.04), 8: (0.30, 0.05, 0.50)}
SVIP_NAMECOL = {1: (0.4, 0.95, 0.6), 2: (0.3, 0.85, 1.0), 3: (0.35, 0.6, 1.0), 4: (1.0, 0.7, 0.2),
                5: (1.0, 0.4, 0.15), 6: (0.85, 0.4, 1.0), 7: (1.0, 0.85, 0.3), 8: (1.0, 0.5, 0.9)}
SVIP_TOP = ["Color name", "Frame", "Entry effect", "Exclusive page", "Bubble", "Mic Wave"]
SVIP_LIST = [  # (name, from level)
    ("Send pictures in room chat", 1), ("Upgrade speed", 5), ("List hidden", 7),
    ("Mystery admission", 7), ("Can't be kicked", 5), ("Can't be muted", 5),
    ("Gif avatar", 6), ("Gif live room cover", 6), ("Add images to announcement", 8)]
SVIP_SPEED = {5: "x1.05", 6: "x1.1", 7: "x1.1", 8: "x1.15"}


def svip_level(store):
    """Higher of: level from recharge, level bought for 30 days (not expired)."""
    import time
    lv = 0
    for i, need in enumerate(M.SVIP_NEED):
        if store["recharged"] >= need:
            lv = i + 1
    b = store.d.get("svip_buy") or {}
    if b.get("until", 0) > time.time():
        lv = max(lv, int(b.get("lv", 0)))
    if store.d.get("owner_ok") or str(store.d.get("uid")) == "143":
        lv = 8                                   # the owner always has SVIP8, forever
    return min(lv, 8)


def framed_photo(s, frame, size, pos_hint):
    """Round photo sitting exactly in the frame's opening, frame drawn on top."""
    fl = FloatLayout(size_hint=(None, None), size=(size, size), pos_hint=pos_hint)
    hole = None
    try:
        hole = M.social.frame_hole(frame)
    except Exception:
        pass
    dx, dy, d = hole or (0.0, 0.0, 0.5)
    ph = Image(source=M.social.avatar_src(s), fit_mode="cover", size_hint=(None, None),
               size=(size * d * 1.02, size * d * 1.02))
    try:
        from look4 import make_round
        make_round(ph)
    except Exception:
        pass
    import os as _os
    _z = A + "frame_%s.zip" % frame
    fr = Image(source=_z if _os.path.exists(_z) else A + "frame_%s.png" % frame, anim_delay=1 / 12.0,
               size_hint=(None, None), size=(size, size), fit_mode="contain")
    fl.add_widget(ph)
    fl.add_widget(fr)

    def place(*a):
        ph.center = (fl.center_x + dx * size, fl.center_y + dy * size)
        fr.center = fl.center
    fl.bind(pos=place, size=place)
    return fl


def _svip_big(nm, k, picname, s):
    """Big preview of one SVIP privilege on the level's own colours."""
    import os as _o
    th = SVIP_THEME[k]
    mv = ModalView(size_hint=(0.86, None), height=dp(380), background="", background_color=(0, 0, 0, 0.8))
    box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))
    round_bg(box, (th[0] * 0.7, th[1] * 0.7, th[2] * 0.7, 1), dp(22), line=GOLD)
    box.add_widget(Text("[b]%s - SVIP%d[/b]" % (nm, k), 18, GOLD, halign="center", size_hint_y=None, height=dp(30)))
    if nm == "Color name":
        box.add_widget(Text("[b]%s[/b]" % s["name"], 34, SVIP_NAMECOL[k], halign="center",
                            outline_width=2, outline_color=(0, 0, 0, 0.7)))
    elif nm == "Frame":
        fl = FloatLayout()
        fl.add_widget(framed_photo(s, "pulse_svip%d" % k, dp(250), {"center_x": 0.5, "center_y": 0.5}))
        box.add_widget(fl)
    else:
        z = A + (picname or "") + ".zip"
        box.add_widget(Image(source=z if _o.path.exists(z) else A + (picname or "") + ".png",
                             anim_delay=1 / 12.0, fit_mode="contain"))
    box.add_widget(Text("Tap to close", 12, (0.8, 0.8, 0.8), halign="center", size_hint_y=None, height=dp(20)))
    box.bind(on_touch_up=lambda *a: mv.dismiss())
    mv.add_widget(box)
    mv.open()


def open_svip_page(start=None):
    import time
    s = M.app().store
    cur = svip_level(s)
    st = {"lv": start or max(1, cur or 1)}
    mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 1),
                   auto_dismiss=False)
    root = FloatLayout()
    with root.canvas.before:
        bgc = Color(0.05, 0.05, 0.07, 1)
        bgr = Rectangle()
        glow = Color(1, 1, 1, 0.18)
        ge = Ellipse()
        Color(0, 0, 0, 0.35)
        cl_l = Rectangle()
        cl_r = Rectangle()
        Color(1, 0.92, 0.7, 0.55)
        import random as _rd
        _rr = _rd.Random(7)
        stars = [(_rr.random(), 0.45 + _rr.random() * 0.55, Ellipse()) for _i in range(36)]

    def upd_bg(*a):
        bgr.pos, bgr.size = root.pos, root.size
        ge.pos = (root.center_x - root.width * 0.6, root.top - root.height * 0.55)
        ge.size = (root.width * 1.2, root.height * 0.5)
        cl_l.pos, cl_l.size = (root.x, root.top - root.height * 0.45), (root.width * 0.12, root.height * 0.45)
        cl_r.pos, cl_r.size = (root.right - root.width * 0.12, root.top - root.height * 0.45), (root.width * 0.12, root.height * 0.45)
        for fx, fy, e in stars:
            r = dp(1.2) + (fx * 7 % 1) * dp(2)
            e.pos = (root.x + fx * root.width - r, root.y + fy * root.height - r)
            e.size = (2 * r, 2 * r)
    root.bind(pos=upd_bg, size=upd_bg)
    body = BoxLayout(orientation="vertical", size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
    root.add_widget(body)
    head = BoxLayout(size_hint_y=None, height=dp(52), padding=(dp(8), dp(6)))
    bk = Tap(size_hint_x=None, width=dp(42))
    round_bg(bk, (0, 0, 0, 0.6), dp(21), line=(0.6, 0.6, 0.6))
    bk.add_widget(Text("[b]<[/b]", 20, (1, 1, 1), halign="center"))
    bk.bind(on_release=lambda *a: mv.dismiss())
    head.add_widget(bk)
    head.add_widget(Text("[b]SVIP[/b]", 22, (1, 0.95, 0.85), halign="center"))
    head.add_widget(Widget(size_hint_x=None, width=dp(42)))
    body.add_widget(head)
    tabs = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4), padding=(dp(6), 0))
    body.add_widget(tabs)
    sv = ScrollView(do_scroll_x=False, bar_width=0)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12),
                    padding=(dp(12), dp(6), dp(12), dp(16)))
    col.bind(minimum_height=col.setter("height"))
    sv.add_widget(col)
    body.add_widget(sv)
    foot = BoxLayout(size_hint_y=None, height=dp(76), padding=(dp(14), dp(10)), spacing=dp(10))
    round_bg(foot, (0.18, 0.15, 0.13), dp(20))
    price = Text("", 26, GOLD, wrap=False)
    foot.add_widget(price)
    join = Tap(size_hint_x=None, width=dp(150))
    round_bg(join, (0.98, 0.86, 0.50), dp(12))
    join_lbl = Text("[b]JOIN SVIP[/b]", 18, (0.12, 0.10, 0.05), halign="center")
    join.add_widget(join_lbl)
    foot.add_widget(join)
    body.add_widget(foot)
    tab_lbls = []
    for k in range(1, 9):
        t = Text("[b]SVIP%d[/b]" % k, 14, GOLD, halign="center", wrap=False)
        t.bind(on_touch_down=lambda w, tt, k=k: w.collide_point(*tt.pos) and show(k))
        tab_lbls.append(t)
        tabs.add_widget(t)

    def show(k):
        st["lv"] = k
        th = SVIP_THEME[k]
        bgc.rgba = (th[0] * 0.5, th[1] * 0.5, th[2] * 0.5, 1)
        glow.rgba = (th[0] + 0.3, th[1] + 0.25, th[2] + 0.2, 0.25)
        for i, t in enumerate(tab_lbls):
            t.font_size = dp(19) if i + 1 == k else dp(13)
            t.color = rgba((1, 0.92, 0.6) if i + 1 == k else (0.85, 0.65, 0.25))
        col.clear_widgets()
        # avatar with this level's frame on a podium, name in the level colour
        stage = FloatLayout(size_hint_y=None, height=dp(310))
        pod = Widget(size_hint=(0.8, None), height=dp(40), pos_hint={"center_x": 0.5, "y": 0.0})
        with pod.canvas:
            Color(0.15, 0.12, 0.10, 1)
            pe = Ellipse()
            Color(*GOLD, 0.9)
            pl = Line(width=dp(1.5))
        pod.bind(pos=lambda w, *a: (setattr(pe, "pos", w.pos), setattr(pe, "size", w.size),
                                    setattr(pl, "ellipse", (w.x, w.y, w.width, w.height))),
                 size=lambda w, *a: (setattr(pe, "pos", w.pos), setattr(pe, "size", w.size),
                                     setattr(pl, "ellipse", (w.x, w.y, w.width, w.height))))
        stage.add_widget(pod)
        frame = "pulse_svip%d" % k          # the real moving SVIP crown frame (not the old VIP-looking picture)
        stage.add_widget(framed_photo(s, frame, dp(245), {"center_x": 0.5, "center_y": 0.6}))
        stage.add_widget(Image(source=A + "svip%d.png" % k, size_hint=(None, None),
                               size=(dp(120), dp(56)), pos_hint={"center_x": 0.5, "center_y": 0.26}))
        stage.add_widget(Text("[b]%s[/b]" % s["name"], 26, SVIP_NAMECOL[k], halign="center",
                              wrap=False, size_hint=(1, None), height=dp(36),
                              pos_hint={"x": 0, "y": 0.1}, outline_width=2,
                              outline_color=(0, 0, 0, 0.7)))
        col.add_widget(stage)
        col.add_widget(Text("[b]~  SVIP Privileges  ~[/b]", 20, GOLD, halign="center",
                            size_hint_y=None, height=dp(30)))
        g = GridLayout(cols=3, spacing=dp(10), size_hint_y=None, height=dp(290))
        pics = {"Color name": None, "Frame": "frame_" + frame, "Entry effect": "entry_svip%d" % k,
                "Exclusive page": "vehicle_%d" % min(k, 6), "Bubble": "bubble_svip%d" % k,
                "Mic Wave": "seatskin_svip%d" % k}
        for nm in SVIP_TOP:
            c = BoxLayout(orientation="vertical", padding=dp(6), spacing=dp(4))
            round_bg(c, (th[0] * 0.8 + 0.08, th[1] * 0.8 + 0.06, th[2] * 0.8 + 0.04), dp(12),
                     line=GOLD)
            if pics[nm] is None:
                c.add_widget(Text("[b]NAME[/b]", 22, SVIP_NAMECOL[k], halign="center"))
            else:
                import os as _os2
                _zz = A + pics[nm] + ".zip"
                c.add_widget(Image(source=_zz if _os2.path.exists(_zz) else A + pics[nm] + ".png", anim_delay=1 / 12.0))
            lb = Text("[b]%s[/b]" % nm, 13, (1, 0.95, 0.8), halign="center",
                      size_hint_y=None, height=dp(22))
            round_bg(lb, (0, 0, 0, 0.45), dp(6))
            c.add_widget(lb)
            # tap a privilege card to see it big, in this level's colours
            c.bind(on_touch_up=lambda w, tt, nm=nm, k=k: w.collide_point(*tt.pos) and _svip_big(nm, k, pics.get(nm), s))
            g.add_widget(c)
        col.add_widget(g)
        have = sum(1 for nm, need in SVIP_LIST if k >= need)
        col.add_widget(Text("[b]~  SVIP %d  (%d/%d)  ~[/b]" % (k, have, len(SVIP_LIST)), 20, GOLD,
                            halign="center", size_hint_y=None, height=dp(30)))
        g2 = GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(390))
        for nm, need in SVIP_LIST:
            on = k >= need
            c = BoxLayout(orientation="vertical", padding=dp(6), spacing=dp(2))
            round_bg(c, (0.10, 0.08, 0.06), dp(12), line=(0.55, 0.40, 0.15) if on else (0.3, 0.3, 0.3))
            ic = Text("[b]%s[/b]" % (SVIP_SPEED.get(k, "") if nm == "Upgrade speed" and on else
                                     ("ON" if on else "LOCK")), 18,
                      GOLD if on else (0.45, 0.45, 0.45), halign="center")
            c.add_widget(ic)
            c.add_widget(Text(nm, 12, (0.95, 0.80, 0.50) if on else (0.55, 0.50, 0.45),
                              halign="center", size_hint_y=None, height=dp(44)))
            g2.add_widget(c)
        col.add_widget(g2)
        price.text = "[b]%s[/b]\n[size=13sp][color=b0a080]30 Days[/color][/size]" % fmt(SVIP_PRICE[k])
        join_lbl.text = "[b]%s[/b]" % ("RENEW" if cur == k else "JOIN SVIP")
        sv.scroll_y = 1

    def do_join(*a):
        k = st["lv"]
        if not s.spend(SVIP_PRICE[k]):
            M.toast("Not enough coins - get more in Wallet", C.red)
            return
        b = s.d.get("svip_buy") or {}
        base = b.get("until", 0) if b.get("lv") == k and b.get("until", 0) > time.time() else time.time()
        s["svip_buy"] = {"lv": k, "until": base + 30 * 86400}
        M.toast("SVIP%d active for 30 days!" % k, C.mint)
        M.app().refresh()
        mv.dismiss()
    join.bind(on_release=do_join)
    show(st["lv"])
    mv.add_widget(root)
    mv.open()


def _install_more(main):
    # SVIP level now also counts a bought SVIP (30 days), up to SVIP8
    main.Store.svip = lambda self: svip_level(self)
    old_open = main.VoiceChatApp.open_named

    def open_named(self, which):
        if which == "svip":
            return open_svip_page()
        return old_open(self, which)
    main.VoiceChatApp.open_named = open_named
    main.VoiceChatApp.go_svip = lambda self: open_svip_page()
    # Me tab / profile button opens the full profile page
    main.open_my_profile = lambda: open_profile_page()
    _install_home(main)
    _install_back(main)


# ------------------------------------------------------------------ home (Rooms tab + bars)
ROOM_COVERS = ["bg_vibe_stage.jpg", "bg_stage.jpg", "room_moon2.jpg", "bg_space.jpg", "bg_palace.jpg", "room_moon.jpg", "bg_galaxy.jpg", "bg_sunset.jpg", "bg_aurora.jpg",
               "bg_city.jpg", "bg_forest.jpg", "bg_dragon.jpg"]
DEMO_ROOMS = [("Chill Vibes", 15, "PK"), ("Shayari Night", 20, "PK"), ("Music Lounge", 15, "IN"),
              ("Dosti Corner", 20, "PK"), ("Cricket Talk", 15, "PK"), ("Late Night Talk", 15, "AE"),
              ("Ghazal Mehfil", 20, "PK"), ("Gaming Squad", 15, "SA")]


def room_card(nm, rid, seats, flag, cover, online, on_join):
    """Room card like the big apps: cover picture, dark fade, name, flag,
    online count with a live dot, gold edge."""
    c = Tap(orientation="vertical", size_hint_y=None, height=dp(178))
    fl = FloatLayout()
    fl.add_widget(Image(source=A + cover, fit_mode="cover", size_hint=(1, 1),
                        pos_hint={"x": 0, "y": 0}))
    shade = Widget(size_hint=(1, 0.5), pos_hint={"x": 0, "y": 0})
    with shade.canvas:
        Color(0, 0, 0, 0.62)
        sr = Rectangle()
    shade.bind(pos=lambda w, *a: setattr(sr, "pos", w.pos), size=lambda w, *a: setattr(sr, "size", w.size))
    fl.add_widget(shade)
    with fl.canvas.after:
        Color(1.0, 0.78, 0.30, 0.95)
        ln = Line(width=dp(1.3))
    fl.bind(pos=lambda w, *a: setattr(ln, "rounded_rectangle", (w.x, w.y, w.width, w.height, dp(14))),
            size=lambda w, *a: setattr(ln, "rounded_rectangle", (w.x, w.y, w.width, w.height, dp(14))))
    top = BoxLayout(size_hint=(1, None), height=dp(24), pos_hint={"x": 0, "top": 1},
                    padding=(dp(6), dp(4)), spacing=dp(4))
    top.add_widget(pill(flag, (0.05, 0.35, 0.15), size=10))
    top.add_widget(Widget())
    top.add_widget(pill("Lv.%d" % (3 + abs(hash(nm)) % 20), (0.55, 0.30, 0.05), size=10,
                        text_color=GOLD))
    fl.add_widget(top)
    info = BoxLayout(orientation="vertical", size_hint=(1, None), height=dp(52),
                     pos_hint={"x": 0, "y": 0}, padding=(dp(8), dp(4)))
    info.add_widget(Text("[b]%s[/b]" % nm, 15, (1, 1, 1), wrap=False, shorten=True))
    r2 = BoxLayout(spacing=dp(4))
    dot = Widget(size_hint=(None, None), size=(dp(8), dp(8)))
    with dot.canvas:
        Color(0.25, 0.95, 0.45, 1)
        de = Ellipse(size=(dp(8), dp(8)))
    dot.bind(pos=lambda w, *a: setattr(de, "pos", (w.x, w.y + dp(5))), size=lambda w, *a: setattr(de, "size", w.size))
    r2.add_widget(dot)
    r2.add_widget(Text("%d online  |  ID %s" % (online, rid), 11, (0.85, 0.85, 0.85), wrap=False))
    info.add_widget(r2)
    fl.add_widget(info)
    c.add_widget(fl)
    c.bind(on_release=lambda *a: on_join())
    return c


class RoomsTab2(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        import random
        a = M.app()
        s = a.store
        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                        padding=(dp(10), dp(4), dp(10), dp(10)))
        col.bind(minimum_height=col.setter("height"))
        col.add_widget(M.banner_carousel())
        mine = Tap(size_hint_y=None, height=dp(64), padding=(dp(10), dp(6)), spacing=dp(10))
        round_bg(mine, (0.30, 0.18, 0.05), dp(16), line=GOLD)
        mine.add_widget(Image(source=A + "icon.png", size_hint_x=None, width=dp(50)))
        mb = BoxLayout(orientation="vertical")
        mb.add_widget(Text("[b]My Room[/b]", 16, GOLD, wrap=False))
        mb.add_widget(Text("%s  |  ID %s" % (s["room_name"], s["uid"]), 12, (0.9, 0.85, 0.75),
                           wrap=False, shorten=True))
        mine.add_widget(mb)
        mine.add_widget(pill("ENTER", (0.85, 0.55, 0.10), size=12))
        mine.bind(on_release=lambda *x: a.enter_room(s["room_name"], s["uid"], s["seats"]))
        col.add_widget(mine)
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        def fill(i):
            grid.clear_widgets()
            rooms = list(enumerate(DEMO_ROOMS))
            if i == 1:
                rooms = rooms[::-1]
            elif i == 2:
                fol = set(s.d.get("following", []))
                rooms = [r for r in rooms if str(880100 + r[0]) in fol]
                if not rooms:
                    grid.add_widget(Text("Follow people to see their rooms here", 13,
                                         (0.75, 0.75, 0.8), size_hint_y=None, height=dp(40)))
                    grid.add_widget(Widget(size_hint_y=None, height=dp(40)))
            for k, (nm, n, flag) in rooms:
                rid = str(880100 + k)
                grid.add_widget(room_card(nm, rid, n, flag, ROOM_COVERS[k % len(ROOM_COVERS)],
                                          random.randint(8, 160),
                                          lambda nm=nm, rid=rid, n=n: a.enter_room(nm, rid, n)))
        col.add_widget(tab_row(["Popular", "New", "Follow"], fill, size=17))
        col.add_widget(grid)
        sv = ScrollView(do_scroll_x=False, bar_width=0)
        sv.add_widget(col)
        self.add_widget(sv)


def _install_home(main):
    main.RoomsTab = RoomsTab2
    H = main.Home
    old_draw = H.draw

    def draw(self):
        old_draw(self)
        try:                                   # darker, cleaner top bar and bottom nav
            top = self.box.children[-1]
            nav = self.box.children[0]
            for w in (top, nav):
                w.canvas.before.clear()
            with nav.canvas.before:
                Color(0.06, 0.05, 0.08, 0.97)
                r = Rectangle()
                Color(1.0, 0.78, 0.30, 0.6)
                ln = Line(width=dp(1))
            nav.bind(pos=lambda w, *a: (setattr(r, "pos", w.pos), setattr(r, "size", w.size),
                                        setattr(ln, "points", [w.x, w.top, w.right, w.top])),
                     size=lambda w, *a: (setattr(r, "pos", w.pos), setattr(r, "size", w.size),
                                         setattr(ln, "points", [w.x, w.top, w.right, w.top])))
            for t in nav.children:
                if hasattr(t, "set_color"):
                    on = t.label.text == self.tab
                    t.set_color((0.35, 0.22, 0.05, 0.9) if on else (0, 0, 0, 0))
                    t.label.color = rgba(GOLD if on else (0.7, 0.7, 0.75))
        except Exception:
            pass
    H.draw = draw


# ------------------------------------------------------------------ Android back button
def _install_back(main):
    """Back goes one step at a time: close the open panel, then leave the page or
    room, then go to the Rooms tab; only two quick presses on the home screen exit."""
    import time
    st = {"last": 0}

    def on_key(win, key, *a):
        if key not in (27, 1001):          # Android back / Esc
            return False
        try:
            app = M.app()
            mods = [w for w in Window.children if isinstance(w, ModalView)]
            if mods:
                mods[0].dismiss()
                return True
            if app.sm.current != "home":
                app.go("home", "right")
                return True
            if app.home.tab != "Rooms":
                app.home.show("Rooms")
                return True
            if time.time() - st["last"] < 2:
                return False               # second quick press: let Android close the app
            st["last"] = time.time()
            M.toast("Press back again to exit")
            return True
        except Exception:
            return True
    Window.bind(on_keyboard=on_key)

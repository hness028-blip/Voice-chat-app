# Big round games like the popular voice-chat apps:
#   Fruit Wheel  - bet on Watermelon (x2), 777 (x8) or Plum (x2), the wheel spins
#   Bounty Ball  - 8 team shields with x2 ... x100, a light runs round the ring
# Both open as a panel over the bottom of the screen, use chips
# (500 / 2.5K / 5K / 25K / 50K), have a countdown round, "Ready", history,
# and follow the owner's win rate from the admin panel.
import math
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget

from ui import Btn, C, SpinImage, Text, Tile, fmt, rgba, round_bg

A = "assets/"
M = None             # main.py puts itself here
CHIPS = [(20, "chip_20"), (100, "chip_100"), (500, "chip_500"), (1000, "chip_1K"),
         (5000, "chip_5K")]
BET_SECONDS = 12


def _panel(bg_image, height=0.72):
    mv = ModalView(size_hint=(1, height), pos_hint={"x": 0, "y": 0}, background="",
                   background_color=(0, 0, 0, 0.35), auto_dismiss=height < 1)
    root = FloatLayout()
    with root.canvas.before:
        Color(1, 1, 1, 1)
        bg = Rectangle(source=A + bg_image)
    root.bind(pos=lambda *a: setattr(bg, "pos", root.pos),
              size=lambda *a: setattr(bg, "size", root.size))
    mv.add_widget(root)
    return mv, root


def _top_bar(root, title, mv):
    bar = BoxLayout(size_hint=(1, None), height=dp(48), pos_hint={"x": 0, "top": 1},
                    padding=(dp(10), dp(6)), spacing=dp(8))
    back = Btn("<", (0.55, 0.25, 0.85), size=18, size_hint=(None, None), width=dp(40),
               height=dp(36))
    back.bind(on_release=lambda *a: mv.dismiss())
    bar.add_widget(back)
    bal = Btn("", (0.15, 0.6, 0.3), size=15, size_hint=(1, None), height=dp(36))
    bar.add_widget(bal)
    t = Text("[b]%s[/b]" % title, 15, C.white, halign="right", wrap=False,
             size_hint_x=None, width=dp(110))
    bar.add_widget(t)
    root.add_widget(bar)

    def refresh(*a):
        bal.text = "Balance  [b]%s[/b]" % fmt(M.app().store["coins"])
    refresh()
    return refresh


def _chip_row(root, st, y):
    row = BoxLayout(size_hint=(0.98, None), height=dp(66), pos_hint={"center_x": 0.5, "y": y},
                    spacing=dp(6))
    imgs = []
    for val, pic in CHIPS:
        im = Tile(A + pic + ".png", "", img=dp(56), size=1, padding=dp(2),
                  color=(0, 0, 0, 0))
        im.remove_widget(im.label)               # chips: picture only, so it fits the row
        im.bind(on_release=lambda *a, v=val: pick(v))
        imgs.append((im, val))
        row.add_widget(im)

    def pick(v):
        st["chip"] = v
        for im, val in imgs:
            im.set_color((1, 0.85, 0.3, 0.55) if val == v else (0, 0, 0, 0))
    pick(st.get("chip", 100))
    root.add_widget(row)


class _Round:
    """Countdown -> spin -> result -> next round, while the panel is open."""

    def __init__(self, label, on_spin):
        self.label, self.on_spin = label, on_spin
        self.left = BET_SECONDS
        self.ev = Clock.schedule_interval(self.tick, 1)
        self.busy = False
        self.no = random.randint(1000000, 9999999)

    def tick(self, dt):
        if self.busy:
            return
        self.left -= 1
        if self.left > 0:
            self.label.text = "[b]Place bet: %d[/b]" % self.left
            return
        self.busy = True
        self.label.text = "[b]Ready![/b]"
        self.on_spin(self.done)

    def done(self):
        self.no += 1
        self.left = BET_SECONDS
        self.busy = False

    def stop(self):
        self.ev.cancel()


# =================================================================== Fruit Wheel
FW = ["melon", "plum", "melon", "plum", "melon", "plum", "melon", "seven"]
FW_PAY = {"melon": 2, "seven": 8, "plum": 2}
FW_PIC = {"melon": "fruit_melon", "seven": "sym_seven", "plum": "fruit_plum"}


def fruit_wheel():
    s = M.app().store
    mv, root = _panel("bg_palace.jpg", 1.0)
    refresh = _top_bar(root, "Fruit Wheel", mv)
    st = {"chip": 500, "bets": {"melon": 0, "seven": 0, "plum": 0}, "hist": []}
    holder = FloatLayout(size_hint=(1, 0.5), pos_hint={"x": 0, "y": 0.4})
    wheel = SpinImage(source=A + "fruit_wheel.png", size_hint=(None, None))
    pointer = Image(source=A + "pointer.png", size_hint=(None, None))
    holder.add_widget(wheel)
    holder.add_widget(pointer)

    def place(*a):
        sz = min(holder.width, holder.height) * 0.95
        wheel.size = (sz, sz)
        wheel.center = holder.center
        pointer.size = (sz * 0.22, sz * 0.22)
        pointer.center = (holder.center_x, holder.center_y + sz * 0.47)
    holder.bind(pos=place, size=place)
    root.add_widget(holder)
    status = Text("", 18, (1, 0.9, 0.4), halign="center", size_hint=(1, None), height=dp(30),
                  pos_hint={"x": 0, "y": 0.36}, outline_width=2, outline_color=(0, 0, 0, 1))
    root.add_widget(status)
    boxes = BoxLayout(size_hint=(0.98, None), height=dp(120), pos_hint={"center_x": 0.5, "y": 0.13},
                      spacing=dp(6))
    btns = {}
    for key in ("melon", "seven", "plum"):
        b = Tile(A + FW_PIC[key] + ".png", "[b]x%d[/b]" % FW_PAY[key], "0", img=dp(54), size=20,
                 color=(0.75, 0.15, 0.65))
        b.label.color = (1, 0.85, 0.3, 1)
        b.sub.color = (1, 1, 1, 1)
        b.bind(on_release=lambda *a, k=key: bet(k))
        btns[key] = b
        boxes.add_widget(b)
    root.add_widget(boxes)
    _chip_row(root, st, 0.01)

    def bet(k):
        if rnd.busy:
            M.toast("Wheel is spinning, wait for next round")
            return
        if not s.spend(st["chip"]):
            M.toast("Not enough coins", C.red)
            return
        st["bets"][k] += st["chip"]
        btns[k].sub.text = fmt(st["bets"][k])
        refresh()

    def spin(done):
        total = sum(st["bets"].values())
        picks = [k for k, v in st["bets"].items() if v]
        # owner's win rate decides; otherwise a slot nobody bet on
        if picks and s.win(0.9):
            want = random.choice(picks)
        else:
            others = [k for k in FW_PAY if k not in picks] or list(FW_PAY)
            want = random.choice(others)
        slots = [i for i, k in enumerate(FW) if k == want]
        i = random.choice(slots)
        target = wheel.angle - (wheel.angle % 360) + 360 * 5 + i * 45
        a = Animation(angle=target, d=4.0, t="out_cubic")

        def end(*x):
            win = st["bets"][want] * FW_PAY[want]
            if win:
                s.add(win)
                status.text = "[b]+%s![/b]" % fmt(win)
            elif total:
                status.text = "%s won" % ("777" if want == "seven" else want.capitalize())
            else:
                status.text = ""
            if total:
                s.task("game")
            for k in st["bets"]:
                st["bets"][k] = 0
                btns[k].sub.text = "0"
            refresh()
            M.app().refresh()
            done()
        a.bind(on_complete=end)
        a.start(wheel)
    rnd = _Round(status, spin)
    mv.bind(on_dismiss=lambda *a: rnd.stop())
    mv.open()


# =================================================================== Bounty Ball
BB_MULT = [2, 5, 8, 18, 66, 50, 100, 88, 30, 20]   # 10 boxes like the reference
GREEDY = ["gift_cake", "gift_heart", "gift_rose", "gift_star", "gift_diamond", "gift_crown",
          "gift_car", "gift_rocket"]
GREEDY_MULT = [5, 5, 5, 10, 15, 25, 35, 45]


def bounty_ball():
    _ring_game("BOUNTY FOOTBALL", "bg_stadium.jpg", ["team_%d" % (i % 8) for i in range(10)], BB_MULT,
               (0.95, 0.6, 0.1), (0.12, 0.42, 0.2), (0.10, 0.35, 0.16, 0.9))


def greedy():
    _ring_game("Greedy", "bg_palace.jpg", GREEDY, GREEDY_MULT,
               (0.98, 0.72, 0.2), (0.42, 0.12, 0.55), (0.30, 0.08, 0.42, 0.92))


def _ring_game(title, bg, icons, mults, rim_col, pitch_col, cell_col):
    BB_MULT = mults
    s = M.app().store
    mv, root = _panel(bg, 1.0)
    refresh = _top_bar(root, "", mv)
    N = len(mults)
    st = {"chip": 500, "bets": [0] * N, "hist": [], "last": None}
    # big game title like the reference logo
    logo = {"BOUNTY FOOTBALL": "logo_football", "GREEDY": "logo_greedy"}.get(title.upper())
    if logo:
        root.add_widget(Image(source=A + logo + ".png", fit_mode="contain", size_hint=(1, None),
                              height=dp(70), pos_hint={"x": 0, "top": 0.94}))
    else:
        root.add_widget(Text("[b]%s[/b]" % title, 30, (1, 0.85, 0.25), halign="center", wrap=False,
                             size_hint=(1, None), height=dp(44), pos_hint={"x": 0, "top": 0.935},
                             outline_width=3, outline_color=(0.10, 0.20, 0.60, 1)))
    status = Text("", 20, (1, 0.9, 0.3), halign="center", size_hint=(1, None), height=dp(32),
                  pos_hint={"x": 0, "top": 0.85}, outline_width=2, outline_color=(0, 0, 0, 1))
    root.add_widget(status)
    # big round board like the reference: gold rim with team logos all round,
    # green pitch, and a 2 x 4 grid of bet boxes that always fits inside the circle
    # the board takes the middle of the screen, between the title (top) and the
    # result strip / chips (bottom), so nothing ever lies on top of it
    ring = FloatLayout(size_hint=(1, 0.48), pos_hint={"x": 0, "top": 0.805})
    root.add_widget(ring)
    with ring.canvas.before:
        Color(*rim_col, 1)
        rim = Ellipse()
        Color(*pitch_col, 1)
        pitch = Ellipse()
    lights, cells = [], []
    for i in range(16):                      # logos round the rim; they light up in turn
        lt = Image(source=A + icons[i % N] + ".png", size_hint=(None, None), fit_mode="contain")
        lt.opacity = 0.55
        ring.add_widget(lt)
        lights.append(lt)
    grid = GridLayout(cols=2, rows=(N + 1) // 2, spacing=dp(2), size_hint=(None, None))
    for i, mult in enumerate(BB_MULT):
        c = Tile(A + icons[i] + ".png", "[b]X%d[/b]" % mult, "0", img=dp(28), size=19,
                 color=cell_col, orientation="horizontal", padding=(dp(6), dp(2)), spacing=dp(4))
        c.remove_widget(c.label)               # one line, never wraps ("X1 / 8" bug)
        c.label = Text("[b]X%d[/b]" % mult, 17, (1, 0.92, 0.55), halign="center", wrap=False,
                       outline_width=1, outline_color=(0, 0, 0, 0.6))
        c.add_widget(c.label, index=1)
        c.sub.color = (1, 1, 1, 0.95)
        c.sub.font_size = dp(11)
        c.sub.size_hint_x = None
        c.sub.width = dp(32)
        for w in (c.image, c.label, c.sub):
            w.size_hint_y = 1
        c.image.size_hint_x = None
        c.image.width = dp(26)
        c.bind(on_release=lambda *a, i=i: bet(i))
        cells.append(c)
        grid.add_widget(c)
    ring.add_widget(grid)

    def place(*a):
        sz = min(ring.width, ring.height) * 0.98
        cx, cy = ring.center
        rim.pos, rim.size = (cx - sz / 2, cy - sz / 2), (sz, sz)
        inner = sz * 0.84
        pitch.pos, pitch.size = (cx - inner / 2, cy - inner / 2), (inner, inner)
        for k, lt in enumerate(lights):
            ang = math.pi / 2 - k * math.pi / 8
            r = sz * 0.455
            lt.size = (sz * 0.075, sz * 0.075)
            lt.center = (cx + math.cos(ang) * r, cy + math.sin(ang) * r)
        gh = inner * (0.78 if N > 8 else 0.70)      # stays inside the circle
        grid.size = (inner * 0.80 if N > 8 else gh, gh)
        grid.center = (cx, cy)
    ring.bind(pos=place, size=place)
    hist = BoxLayout(size_hint=(0.96, None), height=dp(36), pos_hint={"center_x": 0.5, "y": 0.2},
                     spacing=dp(2), padding=(dp(6), dp(2)))
    round_bg(hist, (0.05, 0.25, 0.1, 0.9), dp(12), line=(1, 0.8, 0.3))
    root.add_widget(hist)
    info = BoxLayout(size_hint=(0.94, None), height=dp(22), pos_hint={"center_x": 0.5, "y": 0.245})
    tot = Text("", 13, C.white, wrap=False, outline_width=1, outline_color=(0, 0, 0, 1))
    inv = Text("", 13, C.white, halign="right", wrap=False, outline_width=1,
               outline_color=(0, 0, 0, 1))
    info.add_widget(tot)
    info.add_widget(inv)
    root.add_widget(info)
    rno = Text("", 12, C.white, wrap=False, size_hint=(0.6, None), height=dp(20),
               pos_hint={"x": 0.03, "y": 0.27}, outline_width=1, outline_color=(0, 0, 0, 1))
    root.add_widget(rno)
    rep = Btn("REPEAT", (0.75, 0.75, 0.78), (0.3, 0.3, 0.3), 12, size_hint=(None, None),
              width=dp(76), height=dp(34), pos_hint={"right": 0.98, "y": 0.27})
    root.add_widget(rep)

    def repeat(*a):
        if not st["last"]:
            M.toast("No last bet yet")
            return
        for i, v in enumerate(st["last"]):
            while v > 0 and not rnd.busy:
                if not s.spend(min(v, st["chip"])):
                    M.toast("Not enough coins", C.red)
                    return
                st["bets"][i] += min(v, st["chip"])
                v -= st["chip"]
            cells[i].sub.text = fmt(st["bets"][i])
        show_inv()
        refresh()
    rep.bind(on_release=repeat)
    st["others"] = 0

    def crowd(dt):                       # other players' bets keep adding up during a round
        if not rnd.busy:
            st["others"] += random.choice([500, 2500, 5000, 25000])
            show_inv()
    ev_crowd = Clock.schedule_interval(crowd, 0.7)
    _chip_row(root, st, 0.08)

    def show_inv():
        inv.text = "My invest: %s" % fmt(sum(st["bets"]))
        tot.text = "Total invest: %s" % fmt(st.get("others", 0) + sum(st["bets"]))
        r_ = st.get("rnd")
        rno.text = "NO.%d" % r_.no if r_ else ""

    def bet(i):
        if rnd.busy:
            M.toast("Round in progress, wait for next round")
            return
        if not s.spend(st["chip"]):
            M.toast("Not enough coins", C.red)
            return
        st["bets"][i] += st["chip"]
        cells[i].sub.text = fmt(st["bets"][i])
        show_inv()
        refresh()

    def spin(done):
        total = sum(st["bets"])
        picks = [i for i, v in enumerate(st["bets"]) if v]
        weights = [1.0 / m for m in BB_MULT]
        if picks and s.win(1.4 / BB_MULT[random.choice(picks)] * 2):
            win_i = random.choice(picks)
        else:
            win_i = random.choices(range(N), weights=weights)[0]
            if picks and win_i in picks and len(picks) < N:
                win_i = random.choice([k for k in range(N) if k not in picks])
        steps = 3 * N + win_i
        cnt = {"n": 0}

        def step(dt):
            k = cnt["n"] % N
            for j, lt in enumerate(lights):
                lt.opacity = 1 if j % N == k else 0.45
            for j, c in enumerate(cells):
                c.set_color((0.95, 0.75, 0.2, 0.95) if j == k else cell_col)
            cnt["n"] += 1
            if cnt["n"] > steps:
                win = st["bets"][k] * BB_MULT[k]
                if win:
                    s.add(win)
                    status.text = "[b]x%d  +%s![/b]" % (BB_MULT[k], fmt(win))
                else:
                    status.text = "x%d won" % BB_MULT[k]
                if total:
                    s.task("game")
                hist.add_widget(Image(source=A + icons[k] + ".png", size_hint_x=None,
                                      width=dp(30)), index=0)
                while len(hist.children) > 10:
                    hist.remove_widget(hist.children[-1])
                if total:
                    st["last"] = list(st["bets"])
                if win >= 10000:
                    try:
                        import look2
                        look2.win_banner(title.title(), win)
                    except Exception:
                        pass
                st["bets"] = [0] * N
                st["others"] = 0
                for c in cells:
                    c.sub.text = "0"
                show_inv()
                refresh()
                M.app().refresh()
                Clock.schedule_once(lambda dt: done(), 2.0)
                return
            Clock.schedule_once(step, 0.05 + (cnt["n"] / float(steps)) ** 3 * 0.35)
        step(0)
    rnd = _Round(status, spin)
    st["rnd"] = rnd
    show_inv()
    mv.bind(on_dismiss=lambda *a: (rnd.stop(), ev_crowd.cancel()))
    mv.open()


# =================================================================== Greedy (ring of baskets)
GREEDY2 = [("food_meat", 50), ("food_chicken", 24), ("food_pizza", 14), ("food_skewer", 10),
           ("food_tomato", 9), ("food_pepper", 7), ("food_lettuce", 5), ("food_onion", 3)]


def greedy2():
    s = M.app().store
    mv, root = _panel("bg_jungle.jpg", 1.0)
    refresh = _top_bar(root, "Greedy", mv)
    st = {"chip": 500, "bets": [0] * 8}
    ring = FloatLayout(size_hint=(1, 0.6), pos_hint={"x": 0, "y": 0.32})
    root.add_widget(ring)
    with ring.canvas.before:
        Color(0.55, 0.12, 0.10, 0.9)
        wheel_bg = Ellipse()
    center = BoxLayout(orientation="vertical", size_hint=(None, None))
    round_bg(center, (1.0, 0.78, 0.15), dp(70), line=(1, 1, 1))
    c_title = Text("[b]Greedy[/b]", 22, (0.55, 0.1, 0.85), halign="center", wrap=False)
    c_time = Text("", 26, (0.1, 0.5, 0.9), halign="center", wrap=False, outline_width=2,
                  outline_color=(1, 1, 1, 1))
    center.add_widget(c_title)
    center.add_widget(c_time)
    ring.add_widget(center)
    cells = []
    for i, (pic, mult) in enumerate(GREEDY2):
        c = Tile(A + pic + ".png", "[b]x%d[/b]" % mult, "Mine: 0", img=dp(40), size=15,
                 color=(0.45, 0.08, 0.10, 0.95), size_hint=(None, None))
        c.label.color = (1, 0.85, 0.35, 1)
        c.sub.color = (1, 1, 1, 0.9)
        c.bind(on_release=lambda *a, i=i: bet(i))
        cells.append(c)
        ring.add_widget(c)

    def place(*a):
        sz = min(ring.width, ring.height)
        cx, cy = ring.center
        wheel_bg.pos, wheel_bg.size = (cx - sz * 0.46, cy - sz * 0.46), (sz * 0.92, sz * 0.92)
        center.size = (sz * 0.34, sz * 0.34)
        center.center = (cx, cy)
        for k, c in enumerate(cells):
            ang = math.pi / 2 - k * math.pi / 4
            c.size = (sz * 0.25, sz * 0.25)
            c.center = (cx + math.cos(ang) * sz * 0.36, cy + math.sin(ang) * sz * 0.36)
    ring.bind(pos=place, size=place)
    status = Text("", 18, (1, 0.9, 0.4), halign="center", size_hint=(1, None), height=dp(28),
                  pos_hint={"x": 0, "y": 0.27}, outline_width=2, outline_color=(0, 0, 0, 1))
    root.add_widget(status)
    hist = BoxLayout(size_hint=(0.96, None), height=dp(40), pos_hint={"center_x": 0.5, "y": 0.18},
                     spacing=dp(2))
    round_bg(hist, (0.35, 0.06, 0.06, 0.95), dp(12), line=(1, 0.8, 0.3))
    root.add_widget(hist)
    _chip_row(root, st, 0.06)

    def bet(i):
        if rnd.busy:
            M.toast("Round in progress, wait for next round")
            return
        if not s.spend(st["chip"]):
            M.toast("Not enough coins", C.red)
            return
        st["bets"][i] += st["chip"]
        cells[i].sub.text = "Mine: %s" % fmt(st["bets"][i])
        refresh()

    class _Lbl:                              # countdown goes into the middle circle
        def __setattr__(self, k, v):
            if k == "text":
                import re
                n = re.findall(r"\d+", v)
                c_time.text = ("[b]%ss[/b]" % n[0]) if n else "[b]...[/b]"

    def spin(done):
        total = sum(st["bets"])
        picks = [i for i, v in enumerate(st["bets"]) if v]
        mults = [m for _, m in GREEDY2]
        if picks and s.win(1.5 / mults[random.choice(picks)] * 2):
            win_i = random.choice(picks)
        else:
            win_i = random.choices(range(8), weights=[1.0 / m for m in mults])[0]
            if picks and win_i in picks and len(picks) < 8:
                win_i = random.choice([k for k in range(8) if k not in picks])
        steps = 24 + win_i
        cnt = {"n": 0}

        def step(dt):
            k = cnt["n"] % 8
            for j, c in enumerate(cells):
                c.set_color((1.0, 0.8, 0.2, 1) if j == k else (0.45, 0.08, 0.10, 0.95))
            cnt["n"] += 1
            if cnt["n"] > steps:
                win = st["bets"][k] * mults[k]
                if win:
                    s.add(win)
                    status.text = "[b]x%d  +%s![/b]" % (mults[k], fmt(win))
                else:
                    status.text = "x%d won" % mults[k]
                if total:
                    s.task("game")
                hist.add_widget(Image(source=A + GREEDY2[k][0] + ".png", size_hint_x=None,
                                      width=dp(34)), index=len(hist.children))
                while len(hist.children) > 9:
                    hist.remove_widget(hist.children[0])
                st["bets"] = [0] * 8
                for c in cells:
                    c.sub.text = "Mine: 0"
                refresh()
                M.app().refresh()
                Clock.schedule_once(lambda dt: done(), 2.0)
                return
            Clock.schedule_once(step, 0.05 + (cnt["n"] / float(steps)) ** 3 * 0.35)
        step(0)
    rnd = _Round(_Lbl(), spin)
    mv.bind(on_dismiss=lambda *a: rnd.stop())
    mv.open()


# =================================================================== Dragon & Tiger (rounds)
CARD_TXT = {1: "A", 11: "J", 12: "Q", 13: "K"}


def dragon_tiger():
    s = M.app().store
    mv, root = _panel("bg_dragon.jpg", 1.0)
    refresh = _top_bar(root, "Dragon Tiger", mv)
    st = {"chip": 500, "bets": {"dragon": 0, "tie": 0, "tiger": 0}}
    PAY = {"dragon": 2, "tie": 8, "tiger": 2}
    table = FloatLayout(size_hint=(1, 0.3), pos_hint={"x": 0, "y": 0.5})
    root.add_widget(table)
    cards = {}
    for key, pic, x in (("dragon", "card_red", 0.22), ("tiger", "card_blue", 0.78)):
        holder = FloatLayout(size_hint=(0.26, 0.95), pos_hint={"center_x": x, "center_y": 0.5})
        img = Image(source=A + pic + ".png", fit_mode="contain",
                    size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        face = Text("", 46, C.white, bold=True, halign="center", wrap=False,
                    size_hint=(1, 1), pos_hint={"x": 0, "y": 0}, outline_width=3,
                    outline_color=(0, 0, 0, 1))
        holder.add_widget(img)
        holder.add_widget(face)
        table.add_widget(holder)
        cards[key] = (img, face, pic)
    timer = Text("", 34, (1, 0.85, 0.2), halign="center", wrap=False, size_hint=(0.3, 0.5),
                 pos_hint={"center_x": 0.5, "center_y": 0.5}, outline_width=3,
                 outline_color=(0.4, 0.1, 0, 1))
    table.add_widget(timer)
    hist = BoxLayout(size_hint=(0.94, None), height=dp(34), pos_hint={"center_x": 0.5, "y": 0.43},
                     spacing=dp(3), padding=(dp(8), dp(4)))
    round_bg(hist, (0, 0, 0, 0.45), dp(12))
    root.add_widget(hist)
    areas = BoxLayout(size_hint=(0.96, 0.22), pos_hint={"center_x": 0.5, "y": 0.19}, spacing=dp(6))
    btns = {}
    for key, nm, col in (("dragon", "Dragon", (0.65, 0.08, 0.08, 0.92)),
                         ("tie", "Tie", (0.55, 0.32, 0.08, 0.92)),
                         ("tiger", "Tiger", (0.08, 0.22, 0.65, 0.92))):
        b = Tile(A + ("card_red" if key == "dragon" else "card_blue" if key == "tiger" else "chip_25K")
                 + ".png", "[b]%s  x%d[/b]" % (nm, PAY[key]), "Mine: 0", img=dp(44), size=15,
                 color=col)
        b.label.color = (1, 0.9, 0.5, 1)
        b.sub.color = (1, 1, 1, 0.9)
        b.bind(on_release=lambda *a, k=key: bet(k))
        btns[key] = b
        areas.add_widget(b)
    root.add_widget(areas)
    _chip_row(root, st, 0.07)

    def bet(k):
        if rnd.busy:
            M.toast("Cards are opening, wait for next round")
            return
        if not s.spend(st["chip"]):
            M.toast("Not enough coins", C.red)
            return
        st["bets"][k] += st["chip"]
        btns[k].sub.text = "Mine: %s" % fmt(st["bets"][k])
        refresh()

    def spin(done):
        picks = [k for k, v in st["bets"].items() if v]
        total = sum(st["bets"].values())
        if picks and s.win(0.9):
            want = random.choice(picks)
            if want == "tie" and not s.win(0.35):
                want = random.choice(["dragon", "tiger"])
        else:
            want = random.choice(["dragon", "tiger"] + (["tie"] if random.random() < 0.08 else []))
            if picks and want in picks and len(picks) < 3:
                want = random.choice([k for k in ("dragon", "tiger") if k not in picks] or ["dragon"])
        if want == "tie":
            d = t = random.randint(1, 13)
        else:
            hi, lo = sorted(random.sample(range(1, 14), 2), reverse=True)
            d, t = (hi, lo) if want == "dragon" else (lo, hi)

        def show(key, val):
            img, face, pic = cards[key]
            a = Animation(opacity=0.3, d=0.2) + Animation(opacity=1, d=0.2)
            a.start(img)
            face.text = CARD_TXT.get(val, str(val))

        def end(dt):
            win = st["bets"][want] * PAY[want]
            if want == "tie":       # tie: half of dragon/tiger bets come back
                win += (st["bets"]["dragon"] + st["bets"]["tiger"]) // 2
            if win:
                s.add(win)
                timer.text = "[b]+%s[/b]" % fmt(win)
            else:
                timer.text = "[b]%s[/b]" % want.upper()
            if total:
                s.task("game")
            dot = Widget(size_hint_x=None, width=dp(24))
            col = {"dragon": (0.9, 0.2, 0.15), "tiger": (0.2, 0.45, 1), "tie": (0.2, 0.8, 0.3)}[want]
            with dot.canvas:
                Color(*col, 1)
                e = Ellipse()
            dot.bind(pos=lambda w, *a: setattr(e, "pos", (w.x, w.center_y - dp(10))),
                     size=lambda w, *a: setattr(e, "size", (dp(20), dp(20))))
            hist.add_widget(dot, index=len(hist.children))
            while len(hist.children) > 12:
                hist.remove_widget(hist.children[0])
            for k in st["bets"]:
                st["bets"][k] = 0
                btns[k].sub.text = "Mine: 0"
            refresh()
            M.app().refresh()

            def reset(dt):
                for key in cards:
                    cards[key][1].text = ""
                done()
            Clock.schedule_once(reset, 2.2)
        Clock.schedule_once(lambda dt: show("dragon", d), 0.4)
        Clock.schedule_once(lambda dt: show("tiger", t), 1.2)
        Clock.schedule_once(end, 1.8)

    class _T:
        def __setattr__(self, k, v):
            if k == "text":
                timer.text = v.replace("Place bet: ", "")
    rnd = _Round(_T(), spin)
    mv.bind(on_dismiss=lambda *a: rnd.stop())
    mv.open()

# More games: Lucky 777 (slot), Dragon vs Tiger (cards), Greedy (food wheel).
# All of them use the owner's win rate from the admin panel.
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image

from ui import Btn, C, Card, Text, Tile, fmt, rgba, round_bg

A = "assets/"


M = None          # main.py puts itself here at start


def _m():
    return M


# ---------------------------------------------------------------- Lucky 777
SYMS = [("sym_seven", 20), ("gift_crown", 10), ("gift_diamond", 8), ("gift_star", 5),
        ("gift_cake", 4), ("gift_heart", 3)]


def slot_game():
    m = _m()
    mv, box = m.sheet("Lucky 777", 0.82)
    st = {"bet": 100, "busy": False}
    from kivy.graphics import Color as _Co, Rectangle as _Re
    with box.canvas.before:
        _Co(1, 1, 1, 1)
        _bg = _Re(source=A + "bg_palace.jpg")
    box.bind(pos=lambda *a: setattr(_bg, "pos", box.pos),
             size=lambda *a: setattr(_bg, "size", box.size))
    box.add_widget(Image(source=A + "luck77_title.png", size_hint_y=None, height=dp(110),
                         fit_mode="contain"))
    reels_card = Card(color=(0.20, 0.08, 0.38), orientation="horizontal", size_hint_y=None,
                      height=dp(150), spacing=dp(8), line=C.gold)
    reels = []
    for i in range(3):
        cell = Card(color=(0.08, 0.03, 0.18), shadow=False, padding=dp(8), line=(1, 0.4, 0.8))
        im = Image(source=A + random.choice(SYMS)[0] + ".png", fit_mode="contain")
        cell.add_widget(im)
        reels.append(im)
        reels_card.add_widget(cell)
    box.add_widget(reels_card)
    box.add_widget(Text("777 = x20   Crown x10   Diamond x8   Star x5   Cake x4   Heart x3"
                        "   |   2 same = x1.5", 12, C.sub, halign="center", size_hint_y=None,
                        height=dp(40)))
    res = Text("", 17, C.text, halign="center", size_hint_y=None, height=dp(30))
    box.add_widget(res)
    m.bet_row(box, st)
    go = Btn("SPIN", C.main, height=dp(52))
    box.add_widget(go)

    def spin(*a):
        if st["busy"]:
            return
        s = m.app().store
        if not s.spend(st["bet"]):
            m.toast("Coins kam hain", C.red)
            return
        st["busy"] = True
        res.text = "..."
        if s.win(0.5):
            sym = random.choices(SYMS, weights=[1, 2, 3, 5, 6, 8])[0]
            final = [sym[0]] * 3
            mult = sym[1]
        elif s.win(0.9):
            a_, b_ = random.sample(SYMS, 2)
            final = [a_[0], a_[0], b_[0]]
            random.shuffle(final)
            mult = 1.5
        else:
            final = [x[0] for x in random.sample(SYMS, 3)]
            mult = 0
        ticks = {"n": 0}

        def tick(dt):
            ticks["n"] += 1
            for i, im in enumerate(reels):
                if ticks["n"] < 10 + i * 6:
                    im.source = A + random.choice(SYMS)[0] + ".png"
                else:
                    im.source = A + final[i] + ".png"
            if ticks["n"] >= 22:
                m.pay(st, mult)
                res.text = ("[b]JACKPOT x%s! +%s[/b]" % (mult, fmt(st["bet"] * mult))
                            if mult >= 3 else
                            ("[b]x%s +%s[/b]" % (mult, fmt(st["bet"] * mult)) if mult else
                             "Phir koshish karein"))
                st["busy"] = False
                return False
        Clock.schedule_interval(tick, 0.07)
    go.bind(on_release=spin)
    mv.open()


# ---------------------------------------------------------------- Dragon vs Tiger
CARD_NAMES = {1: "A", 11: "J", 12: "Q", 13: "K"}


def dragon_game():
    m = _m()
    mv, box = m.sheet("Dragon vs Tiger", 0.8)
    st = {"bet": 100, "busy": False, "side": "dragon"}
    table = BoxLayout(size_hint_y=None, height=dp(170), spacing=dp(10))
    sides = {}
    for key, nm, col in (("dragon", "DRAGON", (0.85, 0.2, 0.18)), ("tie", "TIE x8", (0.1, 0.6, 0.4)),
                         ("tiger", "TIGER", (0.18, 0.4, 0.9))):
        c = Card(color=col, orientation="vertical", padding=dp(8), shadow=True,
                 size_hint_x=0.7 if key == "tie" else 1)
        c.add_widget(Text("[b]%s[/b]" % nm, 15, C.white, halign="center", size_hint_y=None,
                          height=dp(24)))
        card = Text("?", 40, C.white, bold=True, halign="center")
        c.add_widget(card)
        sides[key] = (c, card)
        table.add_widget(c)
    box.add_widget(table)
    box.add_widget(Text("Dragon ya Tiger: bari card jeetti hai (x2). Barabar = Tie (x8).", 12,
                        C.sub, halign="center", size_hint_y=None, height=dp(34)))
    pick_row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
    pbtn = {}
    for key, nm in (("dragon", "Dragon"), ("tie", "Tie"), ("tiger", "Tiger")):
        b = Btn(nm, C.soft, C.text, 14, height=dp(44))
        b.bind(on_release=lambda *a, k=key: choose(k))
        pbtn[key] = b
        pick_row.add_widget(b)
    box.add_widget(pick_row)

    def choose(k):
        st["side"] = k
        for kk, b in pbtn.items():
            b.set_color(C.main if kk == k else C.soft)
            b.color = rgba(C.white if kk == k else C.text)
    choose("dragon")
    res = Text("", 17, halign="center", size_hint_y=None, height=dp(30))
    box.add_widget(res)
    m.bet_row(box, st)
    go = Btn("DEAL", C.two, height=dp(50))
    box.add_widget(go)

    def deal(*a):
        if st["busy"]:
            return
        s = m.app().store
        if not s.spend(st["bet"]):
            m.toast("Coins kam hain", C.red)
            return
        st["busy"] = True
        side = st["side"]
        win = s.win(0.25 if side == "tie" else 1.0)
        if side == "tie":
            if win:
                d = t = random.randint(1, 13)
            else:
                d, t = random.sample(range(1, 14), 2)
        else:
            hi, lo = sorted(random.sample(range(1, 14), 2), reverse=True)
            mine, other = (hi, lo) if win else (lo, hi)
            d, t = (mine, other) if side == "dragon" else (other, mine)
        sides["dragon"][1].text = "?"
        sides["tiger"][1].text = "?"
        res.text = "..."

        def show_d(dt):
            sides["dragon"][1].text = CARD_NAMES.get(d, str(d))

        def show_t(dt):
            sides["tiger"][1].text = CARD_NAMES.get(t, str(t))
            if d == t:
                result = "tie"
            else:
                result = "dragon" if d > t else "tiger"
            mult = (8 if result == "tie" else 2) if result == side else 0
            m.pay(st, mult)
            res.text = ("[b]Jeet! x%d +%s[/b]" % (mult, fmt(st["bet"] * mult)) if mult
                        else "%s jeeta" % result.capitalize())
            st["busy"] = False
        Clock.schedule_once(show_d, 0.6)
        Clock.schedule_once(show_t, 1.3)
    go.bind(on_release=deal)
    mv.open()


# ---------------------------------------------------------------- Greedy
FOODS = [("gift_cake", "Cake", 5), ("gift_heart", "Heart", 5), ("gift_rose", "Rose", 5),
         ("gift_star", "Star", 10), ("gift_diamond", "Diamond", 15), ("gift_crown", "Crown", 25),
         ("gift_car", "Car", 35), ("gift_rocket", "Rocket", 45)]


def greedy_game():
    m = _m()
    mv, box = m.sheet("Greedy", 0.84)
    st = {"bet": 100, "busy": False, "pick": 0}
    g = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(240))
    tiles = []
    for i, (pic, nm, mult) in enumerate(FOODS):
        t = Tile(A + pic + ".png", nm, "x%d" % mult, img=dp(48), size=12, color=C.card)
        t.bind(on_release=lambda *a, i=i: choose(i))
        tiles.append(t)
        g.add_widget(t)
    box.add_widget(g)
    box.add_widget(Text("Ek cheez chunein. Roshni jahan rukay, wahi jeet.", 12, C.sub,
                        halign="center", size_hint_y=None, height=dp(24)))

    def choose(i):
        if st["busy"]:
            return
        st["pick"] = i
        paint(None)

    def paint(lit):
        for j, t in enumerate(tiles):
            if j == lit:
                t.set_color(C.gold)
            elif j == st["pick"]:
                t.set_color(C.soft)
            else:
                t.set_color(C.card)
    paint(None)
    res = Text("", 17, halign="center", size_hint_y=None, height=dp(30))
    box.add_widget(res)
    m.bet_row(box, st)
    go = Btn("START", C.main, height=dp(50))
    box.add_widget(go)
    order = [0, 1, 2, 3, 7, 6, 5, 4]       # goes round the grid

    def start(*a):
        if st["busy"]:
            return
        s = m.app().store
        if not s.spend(st["bet"]):
            m.toast("Coins kam hain", C.red)
            return
        st["busy"] = True
        mult = FOODS[st["pick"]][2]
        if s.win(1.6 / mult):
            stop = st["pick"]
        else:
            stop = random.choice([j for j in range(8) if j != st["pick"]])
        steps = 24 + order.index(stop)
        cnt = {"n": 0}

        def step(dt):
            lit = order[cnt["n"] % 8]
            paint(lit)
            cnt["n"] += 1
            if cnt["n"] > steps:
                win = lit == st["pick"]
                k = FOODS[st["pick"]][2] if win else 0
                m.pay(st, k)
                res.text = ("[b]Jeet! x%d +%s[/b]" % (k, fmt(st["bet"] * k)) if win
                            else "%s par ruka" % FOODS[lit][1])
                st["busy"] = False
                return
            Clock.schedule_once(step, 0.05 + (cnt["n"] / float(steps)) ** 3 * 0.35)
        step(0)
    go.bind(on_release=start)
    mv.open()

# VIBE WORLD Game Center: free games only - no betting, no cash value.
# Winning gives a small FREE reward (coins + XP) that has no cash value.
#   Tic Tac Toe (vs bot easy / hard, or 2 players), Quiz Battle, Word Challenge,
#   free daily Spin Wheel (1 spin a day, prizes and odds shown).
#   Ludo, Chess, Snake & Ladders: coming soon.
import random
import time

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from quiz_data import QUESTIONS, WORDS
from ui import Btn, C, SpinImage, Text, Tile, fmt, rgba, round_bg

M = None
A = "assets/"
PINK = (1.00, 0.36, 0.70)
FREE_NOTE = "Free game. Rewards are free coins / XP with no cash value."


# ------------------------------------------------------------------ rewards
def level_of_xp(xp):
    lv, need = 1, 100
    while xp >= need:
        xp -= need
        lv += 1
        need = 100 + (lv - 1) * 50
    return lv, xp, need


def reward(coins=0, xp=0, why=""):
    """Give a free reward and keep it in the reward history."""
    s = M.app().store
    if coins:
        s.add_free(coins)
    if xp:
        s.d["xp"] = int(s.d.get("xp", 0)) + int(xp)
    st = s.d.setdefault("game_stats", {})
    if why:
        st[why.split(":")[0]] = st.get(why.split(":")[0], 0) + 1
    h = s.d.setdefault("reward_hist", [])
    h.append([time.time(), why or "Reward", int(coins), int(xp)])
    del h[:-100]
    wk = time.strftime("%Y-%W")
    if s.d.get("week_id") != wk:
        s.d["week_id"], s.d["week_xp"], s.d["week_games"] = wk, 0, 0
    s.d["week_xp"] = s.d.get("week_xp", 0) + int(xp)
    if why.startswith("Game"):
        s.d["week_games"] = s.d.get("week_games", 0) + 1
        try:
            s.task("game")
        except Exception:
            pass
    s.save()
    try:
        M.app().refresh()
    except Exception:
        pass
    parts = []
    if coins:
        parts.append("+%s coins" % fmt(coins))
    if xp:
        parts.append("+%d XP" % xp)
    if parts:
        M.toast("  ".join(parts) + "  (free reward)", C.mint)


def game_sheet(title):
    mv, box = M.sheet(title, 1.0)
    box.add_widget(Text(FREE_NOTE, 11, C.sub, halign="center", size_hint_y=None, height=dp(18)))
    return mv, box


# ------------------------------------------------------------------ Tic Tac Toe
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def ttt_winner(b):
    for a, c, d in LINES:
        if b[a] and b[a] == b[c] == b[d]:
            return b[a]
    return "draw" if all(b) else None


def ttt_best(b, me, you):
    """Minimax: perfect move for 'me'."""
    def score(bd, turn):
        w = ttt_winner(bd)
        if w == me:
            return 1
        if w == you:
            return -1
        if w == "draw":
            return 0
        vals = []
        for i in range(9):
            if not bd[i]:
                bd[i] = turn
                vals.append(score(bd, you if turn == me else me))
                bd[i] = ""
        return max(vals) if turn == me else min(vals)
    best, move = -2, None
    for i in range(9):
        if not b[i]:
            b[i] = me
            v = score(b, you)
            b[i] = ""
            if v > best:
                best, move = v, i
    return move


def tic_tac_toe():
    mv, box = game_sheet("Tic Tac Toe")
    st = {"mode": "easy", "b": [""] * 9, "turn": "X", "over": False}
    modes = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    mbtns = {}
    for key, lbl in (("easy", "Bot Easy"), ("hard", "Bot Hard"), ("two", "2 Players")):
        b = Btn(lbl, C.main if key == "easy" else C.soft, size=13, height=dp(40))
        b.bind(on_release=lambda *a, k=key: set_mode(k))
        mbtns[key] = b
        modes.add_widget(b)
    box.add_widget(modes)
    status = Text("", 18, halign="center", size_hint_y=None, height=dp(34))
    box.add_widget(status)
    grid = GridLayout(cols=3, spacing=dp(8), size_hint=(1, None))
    box.add_widget(grid)
    cells = []
    for i in range(9):
        c = Btn("", C.card, size=42, radius=dp(18), height=dp(96))
        c.bind(on_release=lambda *a, i=i: play(i))
        cells.append(c)
        grid.add_widget(c)
    grid.height = dp(96) * 3 + dp(16)
    again = Btn("New game", PINK, height=dp(48))
    again.bind(on_release=lambda *a: reset())
    box.add_widget(again)
    box.add_widget(Widget())

    def set_mode(k):
        st["mode"] = k
        for key, b in mbtns.items():
            b.set_color(C.main if key == k else C.soft)
        reset()

    def draw():
        for i, c in enumerate(cells):
            v = st["b"][i]
            c.text = "[b][color=%s]%s[/color][/b]" % ("ff5bb5" if v == "X" else "ffd85a", v) if v else ""

    def reset():
        st["b"], st["turn"], st["over"] = [""] * 9, "X", False
        status.text = "Your turn (X)" if st["mode"] != "two" else "Player X turn"
        draw()

    def finish(w):
        st["over"] = True
        if w == "draw":
            status.text = "Draw!"
            if st["mode"] != "two":
                reward(0, 5, "Game: Tic Tac Toe draw")
        elif st["mode"] == "two":
            status.text = "Player %s wins!" % w
        elif w == "X":
            status.text = "You win!"
            __import__("art").show_win("You win!")
            reward(30 if st["mode"] == "easy" else 80, 15 if st["mode"] == "easy" else 30,
                   "Game: Tic Tac Toe win")
        else:
            status.text = "Bot wins - try again!"

    def play(i):
        if st["over"] or st["b"][i]:
            return
        if st["mode"] != "two" and st["turn"] != "X":
            return
        st["b"][i] = st["turn"]
        draw()
        w = ttt_winner(st["b"])
        if w:
            return finish(w)
        st["turn"] = "O" if st["turn"] == "X" else "X"
        if st["mode"] == "two":
            status.text = "Player %s turn" % st["turn"]
        else:
            status.text = "Bot is thinking..."
            Clock.schedule_once(lambda dt: bot(), 0.45)

    def bot():
        if st["over"]:
            return
        free = [k for k in range(9) if not st["b"][k]]
        if not free:
            return
        if st["mode"] == "hard" or random.random() < 0.35:
            mvx = ttt_best(st["b"], "O", "X")
        else:
            mvx = random.choice(free)
        st["b"][mvx] = "O"
        st["turn"] = "X"
        draw()
        w = ttt_winner(st["b"])
        if w:
            return finish(w)
        status.text = "Your turn (X)"
    reset()
    mv.open()
    return mv


# ------------------------------------------------------------------ Quiz Battle
def quiz():
    mv, box = game_sheet("Quiz Battle")
    qs = random.sample(QUESTIONS, 10)
    st = {"i": 0, "score": 0, "left": 15, "lock": False, "ev": None}
    top = BoxLayout(size_hint_y=None, height=dp(34))
    qn = Text("", 14, C.sub)
    sc = Text("", 14, (1, 0.85, 0.3), halign="right")
    top.add_widget(qn)
    top.add_widget(sc)
    box.add_widget(top)
    timer = M.Bar(fill=PINK, height=dp(10))
    box.add_widget(timer)
    card = BoxLayout(size_hint_y=None, height=dp(120), padding=dp(14))
    round_bg(card, C.card, dp(20))
    q = Text("", 19, halign="center")
    card.add_widget(q)
    box.add_widget(card)
    opts = []
    for k in range(4):
        b = Btn("", C.soft, size=15, height=dp(54))
        b.bind(on_release=lambda *a, k=k: answer(k))
        opts.append(b)
        box.add_widget(b)
    box.add_widget(Widget())

    def show():
        if st["i"] >= len(qs):
            return end()
        qq = qs[st["i"]]
        qn.text = "Question %d / %d" % (st["i"] + 1, len(qs))
        sc.text = "[b]Score %d[/b]" % st["score"]
        q.text = "[b]%s[/b]" % qq[0]
        for k, b in enumerate(opts):
            b.text = qq[1][k]
            b.set_color(C.soft)
        st["left"], st["lock"] = 15.0, False
        timer.value = 1

    def tick(dt):
        if st["lock"]:
            return
        st["left"] -= dt
        timer.value = max(0, st["left"] / 15.0)
        if st["left"] <= 0:
            answer(-1)

    def answer(k):
        if st["lock"] or st["i"] >= len(qs):
            return
        st["lock"] = True
        right = qs[st["i"]][2]
        opts[right].set_color(C.mint)
        if k == right:
            st["score"] += 1
        elif k >= 0:
            opts[k].set_color(C.red)
        st["i"] += 1
        Clock.schedule_once(lambda dt: show(), 0.9)

    def end():
        if st["ev"]:
            st["ev"].cancel()
        n = st["score"]
        q.text = "[b]Done! You got %d / %d[/b]" % (n, len(qs))
        for b in opts:
            b.text = ""
            b.set_color(C.soft)
        opts[0].text = "Play again"
        best = M.app().store.d.get("quiz_best", 0)
        if n > best:
            M.app().store.d["quiz_best"] = n
        if n:
            reward(n * 10, n * 5, "Game: Quiz Battle %d/%d" % (n, len(qs)))
        st["i"] = len(qs) + 1

        def again(*a):
            mv.dismiss()
            Clock.schedule_once(lambda dt: quiz(), 0.2)
        opts[0].bind(on_release=again)
    st["ev"] = Clock.schedule_interval(tick, 0.1)
    mv.bind(on_dismiss=lambda *a: st["ev"] and st["ev"].cancel())
    show()
    mv.open()
    return mv


# ------------------------------------------------------------------ Word Challenge
def word_game():
    mv, box = game_sheet("Word Challenge")
    words = random.sample(WORDS, 5)
    st = {"i": 0, "score": 0, "hint": 0}
    info = Text("", 14, C.sub, halign="center", size_hint_y=None, height=dp(26))
    box.add_widget(info)
    letters = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(6))
    box.add_widget(letters)
    hint = Text("", 15, (1, 0.85, 0.3), halign="center", size_hint_y=None, height=dp(28))
    box.add_widget(hint)
    inp = TextInput(hint_text="Type the word", multiline=False, size_hint_y=None, height=dp(52),
                    font_size=dp(20), halign="center", background_color=rgba(C.soft),
                    foreground_color=rgba(C.text), cursor_color=rgba(PINK))
    box.add_widget(inp)
    row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
    chk = Btn("Check", PINK, height=dp(48))
    hb = Btn("Hint", C.soft, height=dp(48))
    skip = Btn("Skip", C.soft, height=dp(48))
    for b in (chk, hb, skip):
        row.add_widget(b)
    box.add_widget(row)
    box.add_widget(Widget())

    def scramble(w):
        while True:
            l = list(w)
            random.shuffle(l)
            if "".join(l) != w or len(set(w)) == 1:
                return l

    def show():
        if st["i"] >= len(words):
            return end()
        w = words[st["i"]]
        st["hint"] = 0
        info.text = "Word %d / %d   |   Score %d" % (st["i"] + 1, len(words), st["score"])
        letters.clear_widgets()
        letters.add_widget(Widget())
        for ch in scramble(w):
            t = Text("[b]%s[/b]" % ch, 24, halign="center", size_hint_x=None, width=dp(40))
            round_bg(t, C.main, dp(10))
            letters.add_widget(t)
        letters.add_widget(Widget())
        hint.text = "%d letters" % len(w)
        inp.text = ""

    def check(*a):
        if st["i"] >= len(words):
            return
        w = words[st["i"]]
        if inp.text.strip().upper() == w:
            pts = max(5, 20 - st["hint"] * 5)
            st["score"] += pts
            M.toast("Correct! +%d" % pts, C.mint)
            st["i"] += 1
            show()
        else:
            M.toast("Not right - try again", C.red)

    def give_hint(*a):
        if st["i"] >= len(words):
            return
        w = words[st["i"]]
        st["hint"] = min(len(w), st["hint"] + 1)
        hint.text = "Starts with: [b]%s[/b]" % w[:st["hint"]]

    def do_skip(*a):
        if st["i"] >= len(words):
            return
        hint.text = "It was: [b]%s[/b]" % words[st["i"]]
        st["i"] += 1
        Clock.schedule_once(lambda dt: show(), 1.0)

    def end():
        letters.clear_widgets()
        info.text = "[b]Finished! Score %d[/b]" % st["score"]
        hint.text = ""
        if st["score"]:
            reward(st["score"], st["score"] // 2, "Game: Word Challenge %d pts" % st["score"])
        chk.text = "Play again"
        chk.unbind(on_release=check)
        chk.bind(on_release=lambda *a: (mv.dismiss(), Clock.schedule_once(lambda dt: word_game(), 0.2)))
    chk.bind(on_release=check)
    inp.bind(on_text_validate=check)
    hb.bind(on_release=give_hint)
    skip.bind(on_release=do_skip)
    show()
    mv.open()
    return mv


# ------------------------------------------------------------------ free daily Spin Wheel
SPIN_PRIZES = [  # label, coins, xp, chance %  (order = wheel segments clockwise from the top)
    ("50 coins", 50, 0, 30), ("100 coins", 100, 0, 25), ("200 coins", 200, 0, 12),
    ("500 coins", 500, 0, 3), ("20 XP", 0, 20, 18), ("50 XP", 0, 50, 12),
]


def spin_wheel():
    s = M.app().store
    mv, box = game_sheet("Daily Spin")
    today = time.strftime("%Y-%m-%d")
    used = s.d.get("spin_day") == today
    stage = FloatLayout(size_hint_y=None, height=dp(320))
    wheel = SpinImage(source=A + "spin_wheel.png", size_hint=(None, None), size=(dp(280), dp(280)),
                      pos_hint={"center_x": 0.5, "center_y": 0.47})
    stage.add_widget(wheel)
    stage.add_widget(Image(source=A + "spin_pointer.png", size_hint=(None, None), size=(dp(34), dp(40)),
                           pos_hint={"center_x": 0.5, "top": 1.0}))
    box.add_widget(stage)
    go = Btn("SPIN NOW (free)" if not used else "Come back tomorrow", PINK if not used else C.soft,
             height=dp(54), size=18)
    box.add_widget(go)
    odds = GridLayout(cols=2, size_hint_y=None, height=dp(26) * 4, spacing=dp(2))
    odds.add_widget(Text("[b]Prize[/b]", 13, C.sub))
    odds.add_widget(Text("[b]Chance[/b]", 13, C.sub, halign="right"))
    for lbl, c_, x_, pct in SPIN_PRIZES:
        odds.add_widget(Text(lbl, 13))
        odds.add_widget(Text("%d%%" % pct, 13, halign="right"))
    odds.height = dp(24) * (len(SPIN_PRIZES) + 1)
    card = BoxLayout(orientation="vertical", size_hint_y=None, padding=dp(10))
    round_bg(card, C.card, dp(16))
    card.add_widget(Text("[b]Odds[/b] - 1 free spin every day. No purchase, no cash value.", 12,
                         size_hint_y=None, height=dp(22)))
    card.add_widget(odds)
    card.height = odds.height + dp(44)
    box.add_widget(card)
    box.add_widget(Widget())
    st = {"busy": False}

    def spin(*a):
        if st["busy"] or s.d.get("spin_day") == today:
            return
        st["busy"] = True
        r = random.uniform(0, 100)
        k, acc = 0, 0
        for i, p in enumerate(SPIN_PRIZES):
            acc += p[3]
            if r <= acc:
                k = i
                break
        target = 360 * 6 + k * 60 + random.uniform(-18, 18)
        wheel.angle = wheel.angle % 360
        an = Animation(angle=target, d=4.2, t="out_cubic")

        def done(*x):
            lbl, c_, x_, pct = SPIN_PRIZES[k]
            s.d["spin_day"] = today
            s.save()
            reward(c_, x_, "Daily Spin: %s" % lbl)
            go.text = "You won %s! Come back tomorrow" % lbl
            __import__("art").show_win("You won %s!" % lbl, purple=True)
            go.set_color(C.soft)
            st["busy"] = False
        an.bind(on_complete=done)
        an.start(wheel)
    go.bind(on_release=spin)
    mv.open()
    return mv


# ------------------------------------------------------------------ Game Center tab
GAMES = [
    ("g_ttt", "Tic Tac Toe", "vs bot or friend", tic_tac_toe),
    ("g_quiz", "Quiz Battle", "10 questions", quiz),
    ("g_word", "Word Challenge", "unscramble", word_game),
    ("g_spin", "Daily Spin", "1 free spin a day", spin_wheel),
]
SOON = [("g_ludo", "Ludo"), ("g_chess", "Chess"), ("g_snake", "Snake & Ladders")]


class GameCenterTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        s = M.app().store
        col = M.vbox(spacing=dp(12))
        col.add_widget(Text("[b]Game Center[/b]", 22, size_hint_y=None, height=dp(34)))
        col.add_widget(Text(FREE_NOTE, 12, C.sub, size_hint_y=None, height=dp(20)))
        # daily spin banner
        used = s.d.get("spin_day") == time.strftime("%Y-%m-%d")
        ban = BoxLayout(size_hint_y=None, height=dp(86), padding=(dp(12), dp(8)), spacing=dp(12))
        round_bg(ban, (0.95, 0.55, 0.25, 0.85), dp(20))
        ban.add_widget(Image(source=A + "g_spin.png", size_hint_x=None, width=dp(66)))
        bt = BoxLayout(orientation="vertical")
        bt.add_widget(Text("[b]DAILY FREE SPIN[/b]", 17, wrap=False))
        bt.add_widget(Text("Already used today" if used else "Spin now - win coins or XP", 12,
                           (1, 0.95, 0.9), wrap=False))
        ban.add_widget(bt)
        gob = Btn("GO" if not used else "OK", PINK if not used else C.soft, size_hint=(None, None),
                  width=dp(64), height=dp(44))
        gob.bind(on_release=lambda *a: spin_wheel())
        ban.add_widget(gob)
        col.add_widget(ban)
        col.add_widget(Text("[b]Play now[/b]", 16, size_hint_y=None, height=dp(26)))
        g = GridLayout(cols=2, spacing=dp(12), size_hint_y=None)
        g.bind(minimum_height=g.setter("height"))
        off = set(M.app().store.admin.get("games_off") or [])   # owner can switch games off
        for pic, nm, sub, fn in [x for x in GAMES if x[1] not in off]:
            t = Tile(A + pic + ".png", nm, sub, img=dp(104), size=15, size_hint_y=None, height=dp(170))
            t.bind(on_release=lambda *a, f=fn: f())
            g.add_widget(t)
        col.add_widget(g)
        col.add_widget(Text("[b]Coming soon[/b]", 16, size_hint_y=None, height=dp(26)))
        g2 = GridLayout(cols=3, spacing=dp(10), size_hint_y=None)
        g2.bind(minimum_height=g2.setter("height"))
        for pic, nm in SOON:
            t = Tile(A + pic + ".png", nm, "Soon", img=dp(70), size=12, size_hint_y=None, height=dp(130))
            t.image.opacity = 0.55
            t.bind(on_release=lambda *a, nm=nm: M.toast("%s is coming soon!" % nm))
            g2.add_widget(t)
        col.add_widget(g2)
        self.add_widget(M.scroll(col))


def open_room_games(room=None):
    mv, box = M.sheet("Games", 0.5)
    g = GridLayout(cols=4, spacing=dp(8))
    for pic, nm, sub, fn in GAMES:
        t = Tile(A + pic + ".png", nm, img=dp(54), size=11)
        t.bind(on_release=lambda *a, f=fn: (mv.dismiss(), f()))
        g.add_widget(t)
    box.add_widget(g)
    box.add_widget(Text(FREE_NOTE, 11, C.sub, halign="center", size_hint_y=None, height=dp(20)))
    mv.open()


def install(main):
    global M
    M = main
    main.GamesTab = GameCenterTab
    main.RoomScreen.open_room_games = lambda self: open_room_games(self)
    main.games_free = __import__(__name__)

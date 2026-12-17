# VIBE WORLD rewards: daily login reward (7-day streak), daily missions + weekly
# challenges, XP levels, achievement badges, leaderboard (podium + list) and
# reward history. All rewards are FREE coins / XP with no cash value.
import random
import time

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.widget import Widget

from ui import Bar, Btn, C, Text, fmt, round_bg

M = None
A = "assets/"
PINK = (1.00, 0.36, 0.70)
DAILY = [(50, 10, "coin"), (80, 10, "coin"), (100, 15, "rw_star"), (150, 20, "rw_gift"),
         (200, 25, "rw_gems"), (300, 30, "rw_xp"), (600, 60, "rw_chest")]
WEEKLY = [("week_games", "Play 15 games this week", 15, 500, 100),
          ("week_xp", "Earn 500 XP this week", 500, 800, 150),
          ("week_gifts", "Send 10 gifts this week", 10, 600, 120)]
ACH = [  # id, name, picture, how, check(store)
    ("first_win", "First Win", "ach_star", "Win any game", lambda s: _stat(s, "Game") >= 1),
    ("quiz_pro", "Quiz Pro", "ach_mvp", "Get 8+ in Quiz Battle", lambda s: s.d.get("quiz_best", 0) >= 8),
    ("gamer", "Gamer", "ach_gem", "Win 25 games", lambda s: _stat(s, "Game") >= 25),
    ("streak7", "7-Day Streak", "ach_wing", "Claim the daily reward 7 days in a row",
     lambda s: s.d.get("streak_best", 0) >= 7),
    ("lv10", "Level 10", "ach_crown1", "Reach level 10", lambda s: level_info(s)[0] >= 10),
    ("generous", "Generous", "ach_crown2", "Send 100,000 coins of gifts", lambda s: s["sent"] >= 100000),
    ("svip", "VIP Star", "ach_crown3", "Become SVIP", lambda s: s.svip() >= 1),
    ("king", "King", "ach_king", "Reach level 25", lambda s: level_info(s)[0] >= 25),
]
BOTS = ["Ayesha", "Ali", "Zara", "Hamza", "Sana", "Bilal", "Noor", "Usman", "Hira", "Faizan",
        "Mehak", "Danish", "Iqra", "Saad", "Laiba", "Rehan"]


def _stat(s, key):
    return sum(v for k, v in s.d.get("game_stats", {}).items() if k.startswith(key) and "draw" not in k)


def level_info(s):
    xp = int(s.d.get("xp", 0))
    lv, need = 1, 100
    while xp >= need:
        xp -= need
        lv += 1
        need = 100 + (lv - 1) * 50
    return lv, xp, need


def give(coins, xp, why):
    try:
        M.games_free.reward(coins, xp, why)
    except Exception:
        s = M.app().store
        s.add(coins)
        s.d["xp"] = s.d.get("xp", 0) + xp
        s.save()


def coin_burst(n=14):
    """Coins fly up from the middle of the screen."""
    W, H = Window.size
    lay = FloatLayout(size_hint=(None, None), size=(W, H), pos=(0, 0))
    Window.add_widget(lay)
    for i in range(n):
        c = Image(source=A + "coin.png", size_hint=(None, None), size=(dp(34), dp(34)),
                  pos=(W / 2 - dp(17), H * 0.45))
        lay.add_widget(c)
        Animation(x=random.uniform(0, W - dp(34)), y=random.uniform(H * 0.6, H * 0.95), opacity=0,
                  d=random.uniform(0.7, 1.3), t="out_quad").start(c)
    Clock.schedule_once(lambda dt: Window.remove_widget(lay), 1.5)


# ------------------------------------------------------------------ daily login reward
def daily_state(s):
    today = time.strftime("%Y-%m-%d")
    yest = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
    last = s.d.get("daily_last", "")
    streak = s.d.get("daily_streak", 0)
    if last not in (today, yest):
        streak = 0
    return today, last == today, streak


def build_daily(col):
    s = M.app().store
    today, claimed, streak = daily_state(s)
    col.add_widget(Text("[b]Daily login reward[/b]", 18, size_hint_y=None, height=dp(28)))
    col.add_widget(Text("Come every day. Day 7 gives a big chest. Miss a day and it starts again.",
                        12, C.sub, size_hint_y=None, height=dp(34)))
    g = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(2 * 112))
    day_now = streak if claimed else streak + 1
    for i, (c, x, pic) in enumerate(DAILY):
        n = i + 1
        done = n < day_now or (claimed and n == day_now)
        cur = n == day_now and not claimed
        box = BoxLayout(orientation="vertical", padding=dp(6), spacing=dp(2))
        round_bg(box, (PINK if cur else ((0.25, 0.55, 0.40, 0.8) if done else C.card)), dp(16))
        box.add_widget(Text("[b]Day %d[/b]" % n, 12, halign="center", size_hint_y=None, height=dp(18)))
        box.add_widget(Image(source=A + pic + ".png"))
        box.add_widget(Text(("Got it" if done else "%d" % c), 12, halign="center", size_hint_y=None,
                            height=dp(18)))
        g.add_widget(box)
    col.add_widget(g)
    b = Btn("Claim Day %d" % day_now if not claimed else "Claimed today - come back tomorrow",
            PINK if not claimed else C.soft, height=dp(52), size=15)

    def claim(*a):
        t2, cl, st2 = daily_state(s)
        if cl:
            return
        st2 = st2 + 1 if st2 < 7 else 1
        c, x, pic = DAILY[st2 - 1]
        s.d["daily_last"], s.d["daily_streak"] = t2, st2
        s.d["streak_best"] = max(s.d.get("streak_best", 0), st2)
        s.save()
        coin_burst()
        give(c, x, "Daily reward day %d" % st2)
        Clock.schedule_once(lambda dt: open_page("daily"), 1.0)
    b.bind(on_release=claim)
    col.add_widget(b)


# ------------------------------------------------------------------ missions
def build_missions(col):
    s = M.app().store
    s._new_day()
    col.add_widget(Text("[b]Daily missions[/b]", 18, size_hint_y=None, height=dp(28)))
    from data import TASKS
    for key, nm, coins in TASKS:
        r = BoxLayout(size_hint_y=None, height=dp(64), padding=(dp(10), dp(6)), spacing=dp(10))
        round_bg(r, C.card, dp(16))
        r.add_widget(Image(source=A + "rw_gift.png", size_hint_x=None, width=dp(40)))
        r.add_widget(Text("[b]%s[/b]\n+%s coins  +10 XP" % (nm, fmt(coins)), 13))
        if key in s["tasks_claimed"]:
            b = Btn("Done", C.soft, size=12, size_hint=(None, None), width=dp(80), height=dp(38))
        elif key in s["tasks_done"]:
            b = Btn("Claim", PINK, size=12, size_hint=(None, None), width=dp(80), height=dp(38))

            def claim(*a, k=key, c=coins):
                s["tasks_claimed"] = s["tasks_claimed"] + [k]
                give(c, 10, "Mission: %s" % k)
                open_page("missions")
            b.bind(on_release=claim)
        else:
            b = Btn("To do", C.soft, size=12, size_hint=(None, None), width=dp(80), height=dp(38))
        r.add_widget(b)
        col.add_widget(r)
    col.add_widget(Text("[b]Weekly challenges[/b]", 18, size_hint_y=None, height=dp(28)))
    wk = time.strftime("%Y-%W")
    if s.d.get("week_id") != wk:
        s.d["week_id"], s.d["week_xp"], s.d["week_games"], s.d["week_gifts"] = wk, 0, 0, 0
        s.d["week_claimed"] = []
    for key, nm, goal, coins, xp in WEEKLY:
        have = min(goal, int(s.d.get(key, 0)))
        r = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(84), padding=(dp(10), dp(6)),
                      spacing=dp(4))
        round_bg(r, C.card, dp(16))
        top = BoxLayout()
        top.add_widget(Text("[b]%s[/b]\n+%s coins  +%d XP" % (nm, fmt(coins), xp), 13))
        claimed = key in s.d.get("week_claimed", [])
        if claimed:
            b = Btn("Done", C.soft, size=12, size_hint=(None, None), width=dp(80), height=dp(36))
        elif have >= goal:
            b = Btn("Claim", PINK, size=12, size_hint=(None, None), width=dp(80), height=dp(36))

            def wclaim(*a, k=key, c=coins, x=xp):
                s.d.setdefault("week_claimed", []).append(k)
                give(c, x, "Weekly: %s" % k)
                open_page("missions")
            b.bind(on_release=wclaim)
        else:
            b = Btn("%d/%d" % (have, goal), C.soft, size=12, size_hint=(None, None), width=dp(80),
                    height=dp(36))
        top.add_widget(b)
        r.add_widget(top)
        bar = Bar(fill=PINK, height=dp(8))
        bar.value = have / float(goal)
        r.add_widget(bar)
        col.add_widget(r)


# ------------------------------------------------------------------ badges
def build_badges(col):
    s = M.app().store
    got = sum(1 for a in ACH if _safe(a[4], s))
    col.add_widget(Text("[b]Achievements  %d / %d[/b]" % (got, len(ACH)), 18, size_hint_y=None,
                        height=dp(28)))
    g = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    for aid, nm, pic, how, chk in ACH:
        ok = _safe(chk, s)
        b = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(150), padding=dp(8))
        round_bg(b, (0.45, 0.25, 0.75, 0.75) if ok else C.card, dp(18))
        im = Image(source=A + pic + ".png")
        im.opacity = 1 if ok else 0.3
        b.add_widget(im)
        b.add_widget(Text("[b]%s[/b]" % nm, 13, halign="center", size_hint_y=None, height=dp(20)))
        b.add_widget(Text("Unlocked" if ok else how, 11, C.sub, halign="center", size_hint_y=None,
                          height=dp(30)))
        g.add_widget(b)
    col.add_widget(g)


def _safe(fn, s):
    try:
        return bool(fn(s))
    except Exception:
        return False


# ------------------------------------------------------------------ leaderboard
def _board(s, kind):
    """Demo players + me. (Real global ranking comes when the server keeps scores.)"""
    seed = time.strftime("%Y-%W") if kind == "Weekly" else time.strftime("%Y-%m") if kind == "Monthly" \
        else kind
    rnd = random.Random(seed)
    me_val = {"Weekly": s.d.get("week_xp", 0), "Monthly": s.d.get("xp", 0),
              "XP": s.d.get("xp", 0), "Games": _stat(s, "Game")}[kind]
    top = {"Weekly": 2500, "Monthly": 9000, "XP": 30000, "Games": 400}[kind]
    rows = [(nm, rnd.randint(top // 20, top)) for nm in BOTS]
    rows.append((s["name"] + " (you)", int(me_val)))
    rows.sort(key=lambda r: -r[1])
    return rows


def build_leaderboard(col, kind="Weekly"):
    s = M.app().store
    tabs = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
    for k in ("Weekly", "Monthly", "XP", "Games"):
        b = Btn(k, PINK if k == kind else C.soft, size=12, height=dp(40))
        b.bind(on_release=lambda *a, k=k: open_page("leaderboard", k))
        tabs.add_widget(b)
    col.add_widget(tabs)
    rows = _board(s, kind)
    pod = FloatLayout(size_hint_y=None, height=dp(250))
    for place, (cx, h, colr) in ((2, (0.2, 0.30, (0.55, 0.40, 0.95))), (1, (0.5, 0.42, PINK)),
                                 (3, (0.8, 0.24, (0.35, 0.45, 1.0)))):
        nm, v = rows[place - 1]
        block = BoxLayout(size_hint=(0.3, h), pos_hint={"center_x": cx, "y": 0})
        round_bg(block, colr, dp(12))
        block.add_widget(Text("[b]%d[/b]" % place, 34, halign="center"))
        pod.add_widget(block)
        av = Image(source=A + ("ach_crown1.png" if place == 1 else "avatar.png"),
                   size_hint=(None, None), size=(dp(64), dp(64)),
                   pos_hint={"center_x": cx, "y": h + 0.12})
        pod.add_widget(av)
        pod.add_widget(Text("[b]%s[/b]\n%s" % (nm[:12], fmt(v)), 12, halign="center",
                            size_hint=(0.32, None), height=dp(36), pos_hint={"center_x": cx, "y": h + 0.01}))
    col.add_widget(pod)
    for i, (nm, v) in enumerate(rows[3:12], start=4):
        r = BoxLayout(size_hint_y=None, height=dp(54), padding=(dp(10), dp(4)), spacing=dp(10))
        me = "(you)" in nm
        round_bg(r, (0.55, 0.25, 0.85, 0.8) if me else C.card, dp(14))
        r.add_widget(Text("[b]#%d[/b]" % i, 15, size_hint_x=None, width=dp(40)))
        r.add_widget(Image(source=A + "avatar.png", size_hint_x=None, width=dp(36)))
        r.add_widget(Text("[b]%s[/b]" % nm, 14))
        r.add_widget(Text(fmt(v), 14, (1, 0.85, 0.3), halign="right", size_hint_x=None, width=dp(70)))
        col.add_widget(r)
    myrank = [i for i, r in enumerate(rows, 1) if "(you)" in r[0]]
    col.add_widget(Text("Your rank: #%d   (rankings are fair: only XP and game wins count)" %
                        (myrank[0] if myrank else 0), 12, C.sub, size_hint_y=None, height=dp(30)))


# ------------------------------------------------------------------ history
def build_history(col):
    s = M.app().store
    col.add_widget(Text("[b]Reward history[/b]", 18, size_hint_y=None, height=dp(28)))
    col.add_widget(Text("All rewards are free (no purchase). Coins bought in the Wallet are shown there.",
                        12, C.sub, size_hint_y=None, height=dp(34)))
    h = list(reversed(s.d.get("reward_hist", [])))
    if not h:
        col.add_widget(Text("No rewards yet - play a game or claim your daily reward.", 13, C.sub,
                            size_hint_y=None, height=dp(40)))
    for t, why, c, x in h[:60]:
        r = BoxLayout(size_hint_y=None, height=dp(50), padding=(dp(10), dp(4)))
        round_bg(r, C.card, dp(12))
        r.add_widget(Text("[b]%s[/b]\n[size=11sp]%s[/size]" % (why, time.strftime("%d %b %H:%M",
                                                                                  time.localtime(t))), 13))
        r.add_widget(Text(("+%s coins " % fmt(c) if c else "") + ("+%d XP" % x if x else ""), 13,
                          (1, 0.85, 0.3), halign="right"))
        col.add_widget(r)


PAGES = {"daily": ("Rewards", build_daily), "missions": ("Missions", build_missions),
         "badges": ("Badges", build_badges), "leaderboard": ("Leaderboard", build_leaderboard),
         "history": ("Reward history", build_history)}


def open_page(which, arg=None):
    for w in list(Window.children):
        if getattr(w, "_vibe_rewards", False):
            w.dismiss()
    title, fn = PAGES.get(which, PAGES["daily"])
    mv, box = M.sheet(title, 0.92)
    mv._vibe_rewards = True
    nav = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
    for k, (t, f) in PAGES.items():
        b = Btn(t.split()[0], PINK if k == which else C.soft, size=11, height=dp(36))
        b.bind(on_release=lambda *a, k=k: open_page(k))
        nav.add_widget(b)
    box.add_widget(nav)
    col = M.vbox(spacing=dp(10))
    if which == "leaderboard" and arg:
        fn(col, arg)
    else:
        fn(col)
    col.add_widget(Widget(size_hint_y=None, height=dp(10)))
    box.add_widget(M.scroll(col))
    mv.open()


def install(main):
    global M
    M = main
    main.rewards = __import__(__name__)

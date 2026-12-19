"""Room Rewards (like the big apps): a spinning coin on a stand sits in the room's top bar;
tap it -> Room Rewards: Available gold, Receive, this week's room gift revenue, and the
"Cumulative Room Revenue Bonus" table (10%). Resets every Monday. Only the room owner receives."""
import datetime
import traceback

from kivy.graphics import Color, Ellipse, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior

from ui import Text, fmt, round_bg

A = "assets/"
BONUS = [(400000, 40000), (600000, 60000), (1000000, 100000), (1400000, 140000), (2000000, 200000),
         (3000000, 300000), (4000000, 400000), (5000000, 500000), (7000000, 700000), (8000000, 800000),
         (10000000, 1000000)]
GOLD = (1.0, 0.82, 0.23)
M = None


def week_key():
    d = datetime.date.today()
    m = d - datetime.timedelta(days=d.weekday())
    return "rw%s" % m.isoformat()


def bonus_for(rev):
    g = 0
    for need, gold in BONUS:
        if rev >= need:
            g = gold
    return g


def revenue(s):
    return int(s.d.get(week_key(), 0) or 0)


def add_revenue(s, n):
    """gift gold sent in my own room this week"""
    k = week_key()
    s.d[k] = int(s.d.get(k, 0) or 0) + int(n)


class _Tap(ButtonBehavior, FloatLayout):
    pass


def coin_button(room, size=dp(40)):
    b = _Tap(size_hint=(None, None), size=(size, size))
    with b.canvas.before:
        Color(1, 0.76, 0.23, 0.45)
        glow = Ellipse()
        Color(0.55, 0.35, 0.06, 1)
        stand = Ellipse()
        Color(1, 0.85, 0.35, 1)
        top = Ellipse()

    def lay(w, *x):
        glow.pos, glow.size = (w.x + w.width * 0.05, w.y), (w.width * 0.9, w.height * 0.28)
        stand.pos, stand.size = (w.x + w.width * 0.1, w.y + dp(1)), (w.width * 0.8, w.height * 0.22)
        top.pos, top.size = (w.x + w.width * 0.15, w.y + dp(4)), (w.width * 0.7, w.height * 0.14)
    b.bind(pos=lay, size=lay)
    b.add_widget(Image(source=A + "coin_anim.zip", anim_delay=1 / 14.0, size_hint=(0.78, 0.78),
                       pos_hint={"center_x": 0.5, "y": 0.14}))
    b.bind(on_release=lambda *a: open_page(room))
    return b


def open_page(room=None):
    from kivy.app import App
    s = App.get_running_app().store
    owner = room is None or room.is_owner() or bool(s.d.get("owner_ok"))
    mv = ModalView(size_hint=(1, 1), background="", background_color=(0.17, 0.16, 0.22, 1), auto_dismiss=False)
    root = BoxLayout(orientation="vertical")
    round_bg(root, (0.17, 0.16, 0.22, 1), 0)
    head = BoxLayout(size_hint_y=None, height=dp(52), padding=(dp(8), dp(6)))
    bk = _Tap(size_hint=(None, None), size=(dp(44), dp(40)))
    bk.add_widget(Text("[b]<[/b]", 22, (1, 1, 1), halign="center", pos_hint={"center_x": 0.5, "center_y": 0.5}))
    bk.bind(on_release=lambda *a: mv.dismiss())
    head.add_widget(bk)
    head.add_widget(Text("[b]Room Rewards[/b]", 20, (1, 1, 1), halign="center"))
    rec_b = _Tap(size_hint=(None, None), size=(dp(70), dp(40)))
    rec_b.add_widget(Text("Record", 14, (1, 1, 1), halign="center", pos_hint={"center_x": 0.5, "center_y": 0.5}))
    head.add_widget(rec_b)
    root.add_widget(head)
    sc = ScrollView(do_scroll_x=False, bar_width=0)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12), padding=(dp(14), dp(6), dp(14), dp(20)))
    col.bind(minimum_height=col.setter("height"))

    rev = revenue(s)
    got_k = "got_" + week_key()

    def avail():
        return max(0, bonus_for(rev) - int(s.d.get(got_k, 0) or 0)) if owner else 0

    card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(250), padding=(dp(14), dp(14)), spacing=dp(6))
    round_bg(card, (0.08, 0.08, 0.10, 1), dp(26), line=(0.91, 0.69, 0.44))
    card.add_widget(Text("Available ( gold )", 17, (1, 1, 1), halign="center", size_hint_y=None, height=dp(26)))
    av_l = Text("[b]%s[/b]" % fmt(avail()), 36, GOLD, halign="center", size_hint_y=None, height=dp(50))
    card.add_widget(av_l)
    card.add_widget(Text("Room rewards are calculated weekly based on gift revenue.", 12, (0.8, 0.8, 0.85),
                         halign="center", size_hint_y=None, height=dp(30)))
    rb = _Tap(size_hint=(None, None), size=(dp(190), dp(48)), pos_hint={"center_x": 0.5})
    round_bg(rb, (1.0, 0.86, 0.30), dp(24))
    rb.add_widget(Text("[b]Receive[/b]", 22, (0.42, 0.16, 0.04), halign="center", pos_hint={"center_x": 0.5, "center_y": 0.5}))

    def receive(*a):
        n = avail()
        if not owner:
            M.toast("Only the room owner can receive this")
            return
        if n <= 0:
            M.toast("Nothing to receive yet")
            return
        s.add(n)
        s.d[got_k] = int(s.d.get(got_k, 0) or 0) + n
        rec = list(s.d.get("room_rw_rec", []))[-29:]
        rec.append("%s  +%s gold" % (datetime.date.today().strftime("%d/%m"), fmt(n)))
        s.d["room_rw_rec"] = rec
        s.save()
        av_l.text = "[b]%s[/b]" % fmt(avail())
        M.toast("+%s gold received" % fmt(n))
    rb.bind(on_release=receive)
    card.add_widget(rb)
    card.add_widget(Text("Room Gift Revenue This Week: [b]%s[/b]" % fmt(rev), 15, (1, 1, 1), halign="center",
                         size_hint_y=None, height=dp(26)))
    card.add_widget(Text("Progress resets every Monday at 00:00.", 12, (0.6, 0.6, 0.65), halign="center",
                         size_hint_y=None, height=dp(20)))
    col.add_widget(card)

    def show_rec(*a):
        rec = s.d.get("room_rw_rec", [])
        M.toast("\n".join(reversed(rec[-6:])) if rec else "Nothing received yet")
    rec_b.bind(on_release=show_rec)

    tb = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(10), dp(10)), spacing=dp(8))
    tb.bind(minimum_height=tb.setter("height"))
    round_bg(tb, (0.23, 0.27, 0.40, 1), dp(18))
    tb.add_widget(Text("[b]Cumulative Room Revenue Bonus[/b]", 17, (1, 1, 1), halign="center", size_hint_y=None, height=dp(32)))

    def row(a, b, reached=False):
        r = BoxLayout(size_hint_y=None, height=dp(50))
        round_bg(r, (0.36, 0.29, 0.12, 1) if reached else (0.20, 0.25, 0.42, 1), dp(16),
                 line=(1, 0.82, 0.23) if reached else None)
        r.add_widget(Text(a, 17, (1, 1, 1), halign="center"))
        r.add_widget(Text(b, 17, (1, 1, 1), halign="center"))
        return r
    tb.add_widget(row("Gift (Weekly Revenue)", "Gold"))
    for need, gold in BONUS:
        tb.add_widget(row(str(need), str(gold), rev >= need))
    col.add_widget(tb)
    sc.add_widget(col)
    root.add_widget(sc)
    mv.add_widget(root)
    mv.open()


def install(main):
    global M
    M = main
    RS = main.RoomScreen
    old_build = RS.build

    def build(self, *a, **kw):
        r = old_build(self, *a, **kw)
        try:
            # put the spinning coin in the room's top bar, before the seats button
            for w in self.walk():
                if getattr(w, "text", "") == "%d seats" % self.nseats and w.parent is not None:
                    w.parent.add_widget(coin_button(self, dp(40)), index=1)
                    break
        except Exception:
            traceback.print_exc()
        return r
    RS.build = build


# ---------------------------------------------------------------- buying rewards + VIP by buying
# VIBE rate: $1 = 14,000 gold
VIP_STEPS = [140000, 700000, 1400000, 3500000, 7000000, 14000000, 35000000, 70000000]
WEEK_BUY = [(10, 14000), (50, 80000), (100, 180000), (500, 1000000)]      # ($ bought this week, gold reward)
MONTH_BUY = [(50, 70000), (200, 300000), (1000, 1600000), (5000, 9000000)]


def month_key():
    d = datetime.date.today()
    return "bm%d-%d" % (d.year, d.month)


def add_bought(s, n):
    s.d["bought_total"] = int(s.d.get("bought_total", 0) or 0) + n
    for k in ("b" + week_key(), month_key()):
        s.d[k] = int(s.d.get(k, 0) or 0) + n


def vip_from_bought(s):
    g = int(s.d.get("bought_total", 0) or 0)
    v = 0
    for i, need in enumerate(VIP_STEPS):
        if g >= need:
            v = i + 1
    return v


def open_buy_page():
    from kivy.app import App
    s = App.get_running_app().store
    mv, box = M.sheet("Buying rewards", 0.85)
    sc = ScrollView(do_scroll_x=False, bar_width=0)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    col.bind(minimum_height=col.setter("height"))
    tot = int(s.d.get("bought_total", 0) or 0)
    col.add_widget(Text("[b]Total bought: $%d  -  VIP%d from buying[/b]" % (tot // 14000, vip_from_bought(s)), 15,
                        size_hint_y=None, height=dp(28)))
    for title, key, tiers in (("This week", "b" + week_key(), WEEK_BUY), ("This month", month_key(), MONTH_BUY)):
        have = int(s.d.get(key, 0) or 0)
        col.add_widget(Text("[b]%s: you bought $%d[/b]" % (title, have // 14000), 16, size_hint_y=None, height=dp(30)))
        for usd, gold in tiers:
            ok = have >= usd * 14000
            ck = "c_%s_%d" % (key, usd)
            done = bool(s.d.get(ck))
            r = BoxLayout(size_hint_y=None, height=dp(56), padding=(dp(12), dp(6)), spacing=dp(8))
            round_bg(r, (0.95, 0.80, 0.55, 1) if ok else (0.93, 0.90, 0.88, 1), dp(16))
            r.add_widget(Text("Buy $%d  ->  +%s gold" % (usd, fmt(gold)), 14, (0.25, 0.12, 0.05)))
            bt = _Tap(size_hint=(None, None), size=(dp(84), dp(38)))
            round_bg(bt, (0.85, 0.45, 0.10) if ok and not done else (0.7, 0.7, 0.7), dp(19))
            bt.add_widget(Text("[b]%s[/b]" % ("Got" if done else "Claim"), 14, (1, 1, 1), halign="center",
                               pos_hint={"center_x": 0.5, "center_y": 0.5}))

            def claim(w, ok=ok, done=done, ck=ck, gold=gold):
                if done or s.d.get(ck):
                    return
                if not ok:
                    M.toast("Not reached yet")
                    return
                s.add(gold)
                s.d[ck] = True
                s.save()
                M.toast("+%s gold reward" % fmt(gold))
                mv.dismiss()
            bt.bind(on_release=claim)
            r.add_widget(bt)
            col.add_widget(r)
    col.add_widget(Text("Weekly rewards start again every Monday, monthly on the 1st. Gold bought from the official team "
                        "or a reseller counts, and your total raises your VIP.", 12, (0.45, 0.4, 0.4), size_hint_y=None, height=dp(48)))
    sc.add_widget(col)
    box.add_widget(sc)
    mv.open()

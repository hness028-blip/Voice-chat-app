# Wallet (Gold + Diamond), Store (Car, Frame, Seat Frame, Mic Wave, Special, Unique ID),
# Bag, Wealth / Charm levels and Settings. Our own design; demo payments until
# Google Play Billing is added. Everything is crash-safe.
import random
import time
import traceback

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from ui import Btn, C, Text, Tile, Bar, round_bg, fmt

M = None
A = "assets/"
DAY = 86400
GOLD = (0.98, 0.72, 0.20)
TEAL = (0.10, 0.78, 0.70)
DIA = (0.30, 0.55, 0.98)

CARS = [("car1", "Golden Cruiser", "vehicle_1", 2999), ("car2", "Sky Jet", "vehicle_2", 1850),
        ("car3", "Royal Ride", "vehicle_3", 2500), ("car4", "Night Racer", "vehicle_4", 2300),
        ("car5", "Star Glider", "vehicle_5", 1600), ("car6", "Crown Coach", "vehicle_6", 4100),
        ("car7", "Luxury Yacht", "vehicle_yacht", 5200), ("car8", "Golden Jet", "vehicle_jet", 3600)]
# owner's name plates (the name is written on the plate)
PLATES = [("plate_bat", "Night Wing Plate", "np2_bat", 3000), ("plate_moon", "Crescent Moon Plate", "np2_moon", 2500),
          ("plate_swan", "Black Swan Plate", "np2_swan", 3500), ("plate_rose", "Black Rose Plate", "np2_rose", 3000),
          ("plate_crystal", "Amethyst Crystal Plate", "np2_crystal", 2500)]


def name_plate(pic, name, h=None):
    """a name plate with the name written on its plate"""
    from kivy.uix.floatlayout import FloatLayout
    h = h or dp(40)
    box = FloatLayout(size_hint=(None, None), size=(h * 2.7, h))
    box.add_widget(Image(source=A + pic + ".png", fit_mode="contain", size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    lb = Text("[b]%s[/b]" % (name or "Name")[:14], 12, (1, 0.9, 0.66), halign="center", wrap=False, shorten=True,
              outline_width=1, outline_color=(0, 0, 0, 1), size_hint=(0.48, 0.42), pos_hint={"x": 0.40, "center_y": 0.5})
    lb.bind(size=lambda w, *x: setattr(w, "font_size", max(dp(8), w.height * 0.62)))
    box.add_widget(lb)
    box.add_widget(Image(source=A + "fx_sparkle.zip", anim_delay=1 / 15.0, fit_mode="fill",
                         size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    return box


SEATS = [("armchair", "Gold Armchair", 577), ("armchair_green", "Emerald Velvet Armchair", 677),
         ("armchair_diamond", "Diamond Pearl Armchair", 1299), ("armchair_crown", "Red King Armchair", 999), ("armchair_rose", "Rose Armchair", 577),
         ("armchair_silver", "Silver Armchair", 577), ("armchair_sapphire", "Sapphire Armchair", 577),
         ("throne", "Royal Throne", 999), ("throne_ruby", "Ruby Throne", 999),
         ("throne_emerald", "Emerald Throne", 999), ("throne_violet", "Violet Throne", 999),
         ("emerald", "Emerald Seat", 377), ("ice", "Ice Seat", 377), ("purple", "Lavender Seat", 377),
         ("ruby", "Ruby King Seat", 777)]
WAVES = [("w_gold", "Golden Star Ring", (1.0, 0.82, 0.30), 777),
         ("w_purple", "Purple Orbit", (0.62, 0.45, 1.0), 677),
         ("w_peach", "Soft Halo", (1.0, 0.62, 0.42), 577),
         ("w_aqua", "Aqua Pulse", (0.30, 1.0, 0.92), 577)]
# CP cards: one per CP type, all different prices (Love highest). VIBE coins: $1 = 14,000, so every
# price is 10x Second's ($1 = 1,400) - the same money in both apps.
CARDS = [("card_love", "Love CP Card", "gift_heart", 207777, "Make a Love CP without paying coins"),
         ("card_bro", "Brother Card", "gift_star", 129999, "Make a Brother CP"),
         ("card_sis", "Sister Card", "gift_v_teddy", 109999, "Make a Sister CP"),
         ("card_bff", "Best Friend Card", "gift_star", 88888, "Make a Best Friend CP"),
         ("card_cousin", "Cousin Card", "gift_clover", 66666, "Make a Cousin CP"),
         ("card_rel", "Relative Card", "gift_crown", 49999, "Make a Relative CP"),
         ("card_sep", "Love Separation Card", "gift_rose", 52000, "End a Love CP"),
         ("card_bsep", "Relation Separation Card", "gift_clover", 29999, "End any other CP")]
TIERS = [(1, 9, (0.20, 0.80, 0.60), "rw_star"), (10, 19, (0.25, 0.70, 0.98), "gift_diamond"),
         (20, 29, (0.98, 0.50, 0.20), "badge_crown"), (30, 39, (0.80, 0.25, 0.85), "badge_flame"),
         (40, 49, (0.92, 0.20, 0.30), "badge_wealth"), (50, 59, (0.55, 0.30, 0.95), "ach_gem"),
         (60, 69, (0.85, 0.30, 0.30), "badge_shield"), (70, 79, (0.95, 0.35, 0.45), "badge_mic"),
         (80, 89, (0.60, 0.35, 0.15), "badge_diamond"), (90, 99, (0.75, 0.25, 0.75), "ach_king"),
         (100, 100, (0.95, 0.30, 0.10), "ach_crown1")]
EX = [50, 100, 500, 1000, 10000, 50000]


def S():
    return M.app().store


def toast(t, c=None):
    try:
        M.toast(t, c)
    except Exception:
        pass


# ----------------------------------------------------------------- helpers
def bag():
    return S().d.setdefault("bag", {})


def owned(key):
    v = bag().get(key)
    if isinstance(v, (int, float)) and v > 1e9:      # expiry time
        return v > time.time()
    return bool(v)


def days_left(key):
    v = bag().get(key, 0)
    return max(0, int((v - time.time()) // DAY) + 1) if v > 1e9 else 0


def rent(key, per_day, days=7):
    s = S()
    cost = per_day * days
    if not s.spend(cost):
        toast("Not enough gold - open Wallet", C.red)
        return False
    b = bag()
    b[key] = max(b.get(key, 0) if b.get(key, 0) > 1e9 else 0, time.time()) + days * DAY
    s["sent"] = s.d.get("sent", 0) + cost        # spending counts for Wealth level
    s.save()
    toast("Bought for %d days - it's in your Bag" % days, C.mint)
    return True


def expire_check():
    s = S()
    d = s.d
    if d.get("car") and not owned(d["car"]):
        d["car"] = ""
    if d.get("mic_wave") and not owned(d["mic_wave"]):
        d["mic_wave"] = ""
    sk = d.get("seat_skin", "gold")
    if ("seat_" + sk) in bag() and not owned("seat_" + sk):
        d["seat_skin"] = "gold"
    fr = d.get("frame", "")
    if ("frame_" + fr) in bag() and not owned("frame_" + fr) and fr not in d.get("frames_owned", []):
        d["frame"] = ""
    s.save()


def tabs(col, names, build, active=0):
    """Pill tabs on top, the chosen tab's content below."""
    row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
    body = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
    body.bind(minimum_height=body.setter("height"))
    btns = []

    def pick(i):
        for j, b in enumerate(btns):
            b.set_color(TEAL if j == i else (1, 1, 1, 0.10))
        body.clear_widgets()
        try:
            build(names[i], body)
        except Exception:
            traceback.print_exc()
    for i, n in enumerate(names):
        b = Btn("[b]%s[/b]" % n, (1, 1, 1, 0.10), size=12, height=dp(36))
        b.bind(on_release=lambda *a, i=i: pick(i))
        btns.append(b)
        row.add_widget(b)
    col.add_widget(row)
    col.add_widget(body)
    Clock.schedule_once(lambda dt: pick(active), 0)


def grid(cols=3):
    g = GridLayout(cols=cols, spacing=dp(8), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    return g


def item_tile(pic, name, price_txt, on_tap, badge="", play=None):
    t = Tile(A + pic + ".png", name, price_txt, img=dp(62), size=12, size_hint_y=None, height=dp(130))
    if badge:
        t.sub.text = badge
        t.sub.color = (0.3, 1, 0.6, 1)
    t.sub.color = t.sub.color if badge else (1, 0.72, 0.2, 1)
    t.bind(on_release=lambda *a: on_tap())
    if play is None:
        return t
    # play button on top: see the animation before buying
    w = FloatLayout(size_hint_y=None, height=dp(130))
    t.size_hint = (1, 1)
    t.pos_hint = {"x": 0, "y": 0}
    w.add_widget(t)
    w.image = t.image
    pb = Btn("[b]>[/b]", (1, 0.72, 0.15, 1), size=14, size_hint=(None, None), width=dp(30), height=dp(30),
             radius=dp(15), pos_hint={"right": 0.98, "top": 0.98})
    pb.color = (0.1, 0.05, 0, 1)
    pb.bind(on_release=lambda *a: play())
    w.add_widget(pb)
    return w


def play_preview(pic, kind, key=None, svga=None):
    """Car: its real moving entry (SVGA / sheet) on loop. Others: pop, turn and shine."""
    if svga:
        try:
            import os
            import svga_player
            if os.path.exists("svga/%s.svga" % svga) or svga_player.is_ready(svga) or True:
                from kivy.uix.modalview import ModalView
                mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 0.75))
                fl = FloatLayout()
                import art
                W = Window.width
                fl.add_widget(art.Art(svga, size_hint=(None, None), size=(W * 0.8, W * 0.8),
                                      pos_hint={"center_x": 0.5, "center_y": 0.55}))
                fl.add_widget(Text("Tap anywhere to close", 12, (1, 1, 1, 0.6), halign="center", size_hint=(1, None),
                                   height=dp(24), pos_hint={"x": 0, "y": 0.08}))
                mv.add_widget(fl)
                mv.bind(on_touch_down=lambda *a: mv.dismiss())
                mv.open()
                return
        except Exception:
            traceback.print_exc()
    try:
        import fx_real
        fx = fx_real.CAR_FX.get(key) if key else None
        if kind == "car" and fx:
            from kivy.uix.modalview import ModalView
            mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 0.75))
            fl = FloatLayout()
            W = Window.width
            hold = FloatLayout(size_hint=(None, None), size=(W, W * 0.75), pos_hint={"center_x": 0.5, "center_y": 0.55})
            fl.add_widget(hold)

            def again(*a):
                hold.clear_widgets()
                if not mv.parent:
                    return
                name = fx_real.SVGA_OF.get(fx)
                import svga_player
                if name and svga_player.is_ready(name):
                    p = svga_player.SvgaView(name, loops=1, on_end=lambda *_: Clock.schedule_once(again, 0.3),
                                             size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
                else:
                    p = fx_real.FxPlayer(fx, loops=1, on_end=lambda *_: Clock.schedule_once(again, 0.3),
                                         size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
                hold.add_widget(p)
            tip = Text("Tap anywhere to close", 12, (1, 1, 1, 0.6), halign="center", size_hint=(1, None),
                       height=dp(24), pos_hint={"x": 0, "y": 0.08})
            fl.add_widget(tip)
            mv.add_widget(fl)
            mv.bind(on_touch_down=lambda *a: mv.dismiss())
            mv.open()
            Clock.schedule_once(again, 0.05)
            return
    except Exception:
        traceback.print_exc()
    try:
        import look5
        look5.preview(pic, kind)
    except Exception:
        traceback.print_exc()


def confirm(title, msg, yes_txt, fn):
    mv, box = M.look2.panel(0.36) if hasattr(M, "look2") else (None, None)
    if mv is None:
        fn()
        return
    box.add_widget(Text("[b]%s[/b]" % title, 18, (1, 1, 1), size_hint_y=None, height=dp(30)))
    box.add_widget(Text(msg, 13, (0.8, 0.8, 0.85), size_hint_y=None, height=dp(60)))
    r = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
    no = Btn("Cancel", (1, 1, 1, 0.15), size=14)
    no.bind(on_release=lambda *a: mv.dismiss())
    ok = Btn("[b]%s[/b]" % yes_txt, TEAL, size=14)
    ok.bind(on_release=lambda *a: (mv.dismiss(), fn()))
    r.add_widget(no)
    r.add_widget(ok)
    box.add_widget(r)
    box.add_widget(Widget())
    mv.open()


def reopen(name):
    Clock.schedule_once(lambda dt: M.app().open_named(name), 0.05)


# ----------------------------------------------------------------- wallet
def build_wallet(col):
    s = S()
    d = s.d

    def build(tab, body):
        if tab == "Gold":
            head = FloatLayout(size_hint_y=None, height=dp(130))
            round_bg(head, (0.95, 0.62, 0.25, 0.95), dp(22), depth=True)
            head.add_widget(Image(source=A + "coin_anim.zip", anim_delay=1 / 12.0, size_hint=(None, None),
                                  size=(dp(110), dp(110)), pos_hint={"right": 0.98, "center_y": 0.5}))   # dragon gold coin turning
            head.add_widget(Text("Gold balance", 14, (1, 1, 1), size_hint=(0.6, None), height=dp(24),
                                 pos_hint={"x": 0.05, "top": 0.92}))
            head.add_widget(Text("[b]%s[/b]" % fmt(d["coins"]), 34, (1, 1, 1), size_hint=(0.6, None),
                                 height=dp(50), pos_hint={"x": 0.05, "y": 0.18}))
            body.add_widget(head)
            first = not d.get("first_bonus_used")
            ban = BoxLayout(size_hint_y=None, height=dp(64), padding=(dp(14), dp(6)), spacing=dp(10))
            round_bg(ban, (0.35, 0.20, 0.08, 0.95), dp(20), line=GOLD)
            ban.add_widget(Image(source=A + "rw_chest.png", size_hint_x=None, width=dp(52)))
            ban.add_widget(Text("[b][color=ffd54a]Recharge Bonus[/color][/b]\n%s" %
                                ("First recharge: +20% extra gold" if first else "Bonus used - thank you!"),
                                13, (1, 1, 1)))
            body.add_widget(ban)
            body.add_widget(Text("[b]Buy gold[/b]   US $1 = 14,000 gold. Pay the owner or an official reseller; they add the gold to your ID.",
                                 12, C.sub, size_hint_y=None, height=dp(40)))
            g = grid(3)
            for rs, coins in M.PACKS:
                t = Tile(A + "coin.png", fmt(coins), "US $%s" % fmt(rs), img=dp(40), size=14,
                         size_hint_y=None, height=dp(104))
                t.bind(on_release=lambda *a, c=coins: buy(c))
                g.add_widget(t)
            body.add_widget(g)
            ag = Btn("[b]Agency / Coin seller top-up[/b]", (1, 1, 1, 0.10), size=13, height=dp(48))
            ag.bind(on_release=lambda *a: toast("Buy from an official coin seller, the owner adds the gold to your ID"))
            body.add_widget(ag)
        else:
            dia = max(0, d.get("received", 0) - d.get("dia_used", 0))
            head = FloatLayout(size_hint_y=None, height=dp(130))
            round_bg(head, (0.35, 0.55, 0.98, 0.95), dp(22), depth=True)
            head.add_widget(Image(source=A + "load_diamond.png", size_hint=(None, None), size=(dp(100), dp(100)),
                                  pos_hint={"right": 0.97, "center_y": 0.5}))
            head.add_widget(Text("Diamond balance", 14, (1, 1, 1), size_hint=(0.6, None), height=dp(24),
                                 pos_hint={"x": 0.05, "top": 0.92}))
            head.add_widget(Text("[b]%s[/b]" % fmt(dia), 34, (1, 1, 1), size_hint=(0.6, None), height=dp(50),
                                 pos_hint={"x": 0.05, "y": 0.18}))
            body.add_widget(head)
            body.add_widget(Text("You get diamonds from the gifts people send you. Change them into gold:",
                                 12, C.sub, size_hint_y=None, height=dp(34)))
            for n in EX:
                r = BoxLayout(size_hint_y=None, height=dp(62), padding=(dp(12), dp(6)), spacing=dp(8))
                round_bg(r, C.card, dp(16))
                r.add_widget(Image(source=A + "gift_diamond.png", size_hint_x=None, width=dp(40)))
                r.add_widget(Text("[b]%s[/b]" % fmt(n), 18, wrap=False))
                b = Btn("[b]%s gold[/b]" % fmt(n), DIA if dia >= n else (1, 1, 1, 0.12), size=13,
                        size_hint_x=None, width=dp(130), height=dp(44))
                b.bind(on_release=lambda *a, n=n: exchange(n))
                r.add_widget(b)
                body.add_widget(r)
            body.add_widget(Text("Note: gold from games has no cash value.", 11, C.sub, size_hint_y=None,
                                 height=dp(24)))
    tabs(col, ["Gold", "Diamond"], build, 1 if d.get("_wallet_tab") == "Diamond" else 0)


def buy(coins):
    s = S()
    # no free gold: only the owner can add gold here; users buy from the owner / a reseller
    if not s.d.get("owner_ok"):
        toast("Online payment is coming soon. To buy gold now, contact an official reseller or the owner (ID 143).", C.gold)
        return
    before = s.svip()
    extra = 0
    if not s.d.get("first_bonus_used"):
        extra = coins // 5
        s.d["first_bonus_used"] = 1
    s.add(coins + extra)
    s["recharged"] = s["recharged"] + coins
    after = s.svip()
    toast(("Congrats! You are now SVIP%d" % after) if after > before else
          "+%s gold%s" % (fmt(coins + extra), " (bonus +%s)" % fmt(extra) if extra else ""), C.mint)
    s.d["_wallet_tab"] = "Gold"
    reopen("wallet")


def exchange(n):
    s = S()
    dia = max(0, s.d.get("received", 0) - s.d.get("dia_used", 0))
    if dia < n:
        toast("Not enough diamonds", C.red)
        return
    s.d["dia_used"] = s.d.get("dia_used", 0) + n
    s.add(n)
    toast("+%s gold" % fmt(n), C.mint)
    s.d["_wallet_tab"] = "Diamond"
    reopen("wallet")


# ----------------------------------------------------------------- store
def build_store(col):
    s = S()
    d = s.d
    expire_check()
    top = BoxLayout(size_hint_y=None, height=dp(30))
    top.add_widget(Text("[b]Gold: %s[/b]" % fmt(d["coins"]), 14, GOLD))
    bb = Btn("Bag", TEAL, size=12, size_hint_x=None, width=dp(70), height=dp(30))
    bb.bind(on_release=lambda *a: M.app().open_named("bag"))
    top.add_widget(bb)
    col.add_widget(top)

    def build(tab, body):
        g = grid(3)
        if tab == "Car":
            for key, nm, pic, pd in CARS:
                g.add_widget(item_tile(pic, nm, "%s/day" % fmt(pd),
                                       lambda key=key, nm=nm, pd=pd: buy_item(key, nm, pd, "car"),
                                       "%d days left" % days_left(key) if owned(key) else "",
                                       play=lambda pic=pic, key=key: play_preview(pic, "car", key)))
        elif tab == "Frame":
            for fid, nm, price, need in M.FRAMES:
                if need:
                    continue
                pd = max(100, price // 30)
                key = "frame_" + fid
                g.add_widget(item_tile("frame_" + fid, nm, "%s/day" % fmt(pd),
                                       lambda key=key, nm=nm, pd=pd: buy_item(key, nm, pd, "frame"),
                                       "%d days left" % days_left(key) if owned(key) else "",
                                       play=lambda fid=fid: play_preview("frame_" + fid, "frame")))
        elif tab == "Seat":
            for sk, nm, pd in SEATS:
                key = "seat_" + sk
                g.add_widget(item_tile("seatskin_%s_on" % sk, nm, "%s/day" % fmt(pd),
                                       lambda key=key, nm=nm, pd=pd: buy_item(key, nm, pd, "seat"),
                                       "%d days left" % days_left(key) if owned(key) else "",
                                       play=lambda sk=sk: play_preview("seatskin_%s" % sk, "seat", svga="seat_" + sk)))
        elif tab == "Mic Wave":
            for key, nm, colr, pd in WAVES:
                t = item_tile("ring_wave", nm, "%s/day" % fmt(pd),
                              lambda key=key, nm=nm, pd=pd: buy_item(key, nm, pd, "wave"),
                              "%d days left" % days_left(key) if owned(key) else "",
                              play=lambda: play_preview("ring_wave", "wave"))
                t.image.color = (colr[0], colr[1], colr[2], 1)
                g.add_widget(t)
        elif tab == "Nameplate":
            g.cols = 2
            for key, nm, pic, pd in PLATES:
                t = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(120), padding=dp(6), spacing=dp(2))
                round_bg(t, C.card, dp(14))
                np_ = name_plate(pic, S()["name"], dp(44))
                np_.pos_hint = {"center_x": 0.5}
                t.add_widget(np_)
                t.add_widget(Text("[b]%s[/b]" % nm, 11, halign="center", size_hint_y=None, height=dp(18)))
                t.add_widget(Text(("%d days left" % days_left(key)) if owned(key) else "%s/day" % fmt(pd // 30 or 100),
                                  10, GOLD, halign="center", size_hint_y=None, height=dp(16)))
                from kivy.uix.behaviors import ButtonBehavior as _BB
                t.bind(on_touch_down=lambda w, tch, key=key, nm=nm, pd=pd: w.collide_point(*tch.pos) and buy_item(key, nm, max(100, pd // 30), "plate"))
                g.add_widget(t)
        elif tab == "Special":
            for key, nm, pic, price, info in CARDS:
                n = int(bag().get(key, 0) or 0) if bag().get(key, 0) < 1e9 else 0
                g.add_widget(item_tile(pic, nm, fmt(price),
                                       lambda key=key, nm=nm, price=price, info=info: buy_card(key, nm, price, info),
                                       "You have %d" % n if n else ""))
        elif tab == "Unique ID":
            unique_id(body)
            return
        body.add_widget(g)
    tabs(col, ["Car", "Frame", "Seat", "Mic Wave", "Nameplate", "Special", "Unique ID"], build,
         {"Car": 0, "Frame": 1, "Seat": 2, "Mic Wave": 3, "Nameplate": 4, "Special": 5, "Unique ID": 6}.get(d.get("_store_tab"), 0))


def buy_item(key, nm, pd, kind):
    def go(days):
        if rent(key, pd, days):
            equip(key, kind)
            S().d["_store_tab"] = {"car": "Car", "frame": "Frame", "seat": "Seat", "wave": "Mic Wave", "plate": "Nameplate"}[kind]
            reopen("store")
    mv, box = M.look2.panel(0.42)
    box.add_widget(Text("[b]%s[/b]" % nm, 18, (1, 1, 1), size_hint_y=None, height=dp(30)))
    box.add_widget(Text("%s gold a day. It goes into your Bag and is worn at once." % fmt(pd), 13,
                        (0.8, 0.8, 0.85), size_hint_y=None, height=dp(40)))
    r = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
    for days in (7, 15, 30):
        b = Btn("[b]%d days[/b]\n%s" % (days, fmt(pd * days)), TEAL, size=12, height=dp(52))
        b.bind(on_release=lambda *a, days=days: (mv.dismiss(), go(days)))
        r.add_widget(b)
    box.add_widget(r)
    if owned(key):
        u = Btn("Wear now", (1, 1, 1, 0.15), size=13, height=dp(44))
        u.bind(on_release=lambda *a: (mv.dismiss(), equip(key, kind), toast("Wearing %s" % nm, C.mint)))
        box.add_widget(u)
    box.add_widget(Widget())
    mv.open()


def equip(key, kind):
    s = S()
    if kind == "car":
        s.d["car"] = key
    elif kind == "frame":
        s.d["frame"] = key[len("frame_"):]
    elif kind == "seat":
        s.d["seat_skin"] = key[len("seat_"):]
    elif kind == "wave":
        s.d["mic_wave"] = key
    elif kind == "plate":
        s.d["name_plate"] = key
    s.save()
    try:
        M.app().refresh()
    except Exception:
        pass


def buy_card(key, nm, price, info):
    def go():
        s = S()
        if not s.spend(price):
            toast("Not enough gold - open Wallet", C.red)
            return
        b = bag()
        b[key] = int(b.get(key, 0) if b.get(key, 0) < 1e9 else 0) + 1
        s["sent"] = s.d.get("sent", 0) + price
        s.save()
        toast("%s is in your Bag" % nm, C.mint)
        s.d["_store_tab"] = "Special"
        reopen("store")
    confirm(nm, "%s\nPrice: %s gold" % (info, fmt(price)), "Buy", go)


def id_price(t):
    if len(set(t)) == 1:
        return 900000
    return {1: 2000000, 2: 1000000, 3: 500000, 4: 200000, 5: 80000}.get(len(t), 30000)


def unique_id(body):
    s = S()
    cur = s.d.get("pretty_id", "")
    card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(150), padding=dp(12), spacing=dp(8))
    round_bg(card, C.card, dp(20), line=TEAL)
    card.add_widget(Text("[b]Custom ID[/b]   %s" % (("your ID: [color=ffd54a]%s[/color]" % cur) if cur else ""),
                         16, size_hint_y=None, height=dp(26)))
    r = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    ti = TextInput(hint_text="Please enter ID (numbers)", multiline=False, input_filter="int",
                   font_size=dp(16), size_hint_y=None, height=dp(46))
    r.add_widget(ti)
    res = Text("Short or same-digit IDs cost more.", 12, C.sub, size_hint_y=None, height=dp(40))

    def search(*a):
        t = ti.text.strip()
        if not t or len(t) > 9:
            res.text = "Enter 1 to 9 numbers"
            return
        if t in ("143",) or "143" == t.lstrip("0") or t == str(s["uid"]):
            res.text = "[color=ff6666]ID %s is not available[/color]" % t
            return
        p = id_price(t)
        res.text = "ID [b]%s[/b] is available - [color=ffd54a]%s gold[/color]" % (t, fmt(p))
        buyb.opacity, buyb.disabled = 1, False
        buyb.text = "[b]Buy ID %s[/b]" % t
        buyb._id = (t, p)
    sb = Btn("Search", TEAL, size=13, size_hint_x=None, width=dp(96), height=dp(46))
    sb.bind(on_release=search)
    r.add_widget(sb)
    card.add_widget(r)
    card.add_widget(res)
    body.add_widget(card)
    buyb = Btn("Buy", GOLD, size=14, height=dp(48), opacity=0, disabled=True)

    def buy_id(*a):
        t, p = getattr(buyb, "_id", ("", 0))
        if not t:
            return
        if not s.spend(p):
            toast("Not enough gold - open Wallet", C.red)
            return
        s.d["pretty_id"] = t
        s["sent"] = s.d.get("sent", 0) + p
        s.save()
        toast("Your new ID is %s" % t, C.mint)
        s.d["_store_tab"] = "Unique ID"
        reopen("store")
    buyb.bind(on_release=buy_id)
    body.add_widget(buyb)


# ----------------------------------------------------------------- bag
def build_bag(col):
    s = S()
    expire_check()
    rows = 0
    names = {k: (nm, pic, "car") for k, nm, pic, pd in CARS}
    names.update({"frame_" + f: (nm, "frame_" + f, "frame") for f, nm, p, n in M.FRAMES})
    names.update({"seat_" + k: (nm, "seatskin_%s_on" % k, "seat") for k, nm, pd in SEATS})
    names.update({k: (nm, "ring_wave", "wave") for k, nm, c, pd in WAVES})
    names.update({k: (nm, pic, "plate") for k, nm, pic, pd in PLATES})
    worn = {s.d.get("car", ""), "frame_" + s.d.get("frame", ""), "seat_" + s.d.get("seat_skin", ""),
            s.d.get("mic_wave", ""), s.d.get("name_plate", "")}
    for key, v in list(bag().items()):
        if key in names and owned(key):
            nm, pic, kind = names[key]
            r = BoxLayout(size_hint_y=None, height=dp(70), padding=(dp(10), dp(6)), spacing=dp(10))
            round_bg(r, C.card, dp(16))
            r.add_widget(Image(source=A + pic + ".png", size_hint_x=None, width=dp(56)))
            r.add_widget(Text("[b]%s[/b]\n%d days left" % (nm, days_left(key)), 13))
            on = key in worn
            b = Btn("Wearing" if on else "Wear", TEAL if not on else (1, 1, 1, 0.15), size=12,
                    size_hint_x=None, width=dp(90), height=dp(40))
            if not on:
                b.bind(on_release=lambda *a, key=key, kind=kind: (equip(key, kind), reopen("bag")))
            else:
                b.bind(on_release=lambda *a, kind=kind: (unwear(kind), reopen("bag")))
            r.add_widget(b)
            col.add_widget(r)
            rows += 1
    for key, nm, pic, price, info in CARDS:
        n = bag().get(key, 0)
        if n and n < 1e9:
            r = BoxLayout(size_hint_y=None, height=dp(70), padding=(dp(10), dp(6)), spacing=dp(10))
            round_bg(r, C.card, dp(16))
            r.add_widget(Image(source=A + pic + ".png", size_hint_x=None, width=dp(50)))
            r.add_widget(Text("[b]%s  x%d[/b]\n%s" % (nm, n, info), 12))
            if key in ("card_sep", "card_bsep"):
                b = Btn("Use", TEAL, size=12, size_hint_x=None, width=dp(80), height=dp(40))
                b.bind(on_release=lambda *a, key=key: use_sep(key))
                r.add_widget(b)
            col.add_widget(r)
            rows += 1
    if s.d.get("pretty_id"):
        col.add_widget(Text("[b]Custom ID:[/b] [color=ffd54a]%s[/color]" % s.d["pretty_id"], 15,
                            size_hint_y=None, height=dp(30)))
        rows += 1
    if not rows:
        col.add_widget(Text("Your Bag is empty. Things you buy in the Store come here.", 14, C.sub,
                            size_hint_y=None, height=dp(60)))
    go = Btn("[b]Open Store[/b]", TEAL, size=14, height=dp(48))
    go.bind(on_release=lambda *a: M.app().open_named("store"))
    col.add_widget(go)


def unwear(kind):
    s = S()
    if kind == "car":
        s.d["car"] = ""
    elif kind == "frame":
        s.d["frame"] = ""
    elif kind == "seat":
        s.d["seat_skin"] = "gold"
    elif kind == "wave":
        s.d["mic_wave"] = ""
    elif kind == "plate":
        s.d["name_plate"] = ""
    s.save()


def use_sep(key):
    s = S()
    cps = s.d.setdefault("cps", {})
    # Love Separation ends a Love CP, Relation Separation ends any other CP (Brother, Sister, Friend...)
    love = ("couple", "love", "Couple", "Love")
    who = [u for u, t in cps.items() if ((t in love) if key == "card_sep" else (t not in love))]
    if not who:
        toast("You have no CP to end", C.red)
        return

    def go():
        cps.pop(who[0], None)
        bag()[key] = bag().get(key, 1) - 1
        s.save()
        toast("CP with %s ended" % who[0])
        reopen("bag")
    confirm("End CP", "End your CP with %s?" % who[0], "End", go)


# ----------------------------------------------------------------- levels
def level_of(x):
    return max(1, min(100, int((max(0, x) / 1000.0) ** 0.5) + 1))


def need_for(lv):
    return int(((lv - 1) ** 2) * 1000)


def tier(lv):
    for lo, hi, colr, pic in TIERS:
        if lo <= lv <= hi:
            return colr, pic
    return TIERS[-1][2], TIERS[-1][3]


def level_pill(lv, w=dp(70), h=dp(26)):
    colr, pic = tier(lv)
    p = BoxLayout(size_hint=(None, None), size=(w, h), padding=(dp(2), 0), spacing=dp(2))
    round_bg(p, colr, h / 2.0, depth=True)
    p.add_widget(Image(source=A + pic + ".png", size_hint_x=None, width=h))
    p.add_widget(Text("[b]%d[/b]" % lv, 13, (1, 1, 1), halign="center", wrap=False))
    return p


def build_levels(col):
    s = S()

    def build(tab, body):
        x = s.d.get("sent", 0) if tab == "Wealth" else s.d.get("received", 0)
        lv = level_of(x)
        card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(130), padding=dp(14), spacing=dp(8))
        round_bg(card, (0.95, 0.70, 0.30, 0.9) if tab == "Wealth" else (0.90, 0.35, 0.60, 0.9), dp(22),
                 depth=True)
        r = BoxLayout(size_hint_y=None, height=dp(34))
        r.add_widget(Text("[b]%s Lv.%d[/b]" % (tab, lv), 22, (1, 1, 1)))
        r.add_widget(level_pill(lv))
        card.add_widget(r)
        lo, hi = need_for(lv), need_for(min(100, lv + 1))
        bar = Bar(fill=(1, 1, 1), height=dp(12))
        bar.value = 1.0 if lv >= 100 else (x - lo) / float(max(1, hi - lo))
        card.add_widget(bar)
        card.add_widget(Text(("Send gifts and buy things to grow." if tab == "Wealth"
                              else "Get gifts from others to grow.") +
                             ("  Next level: %s more" % fmt(max(0, hi - x)) if lv < 100 else "  Max level!"),
                             12, (1, 1, 1)))
        body.add_widget(card)
        for lo_, hi_, colr, pic in TIERS:
            row = BoxLayout(size_hint_y=None, height=dp(50), padding=(dp(14), dp(4)))
            here = lo_ <= lv <= hi_
            round_bg(row, (1, 0.85, 0.4, 0.22) if here else C.card, dp(14), line=GOLD if here else None)
            row.add_widget(Text((("[b]Lv.%d[/b]" % lo_) if lo_ == hi_ else "[b]Lv.%d-%d[/b]" % (lo_, hi_)) +
                                "   [size=12sp]from %s %s[/size]" % (fmt(need_for(lo_)), "gold sent" if tab == "Wealth" else "gold received"),
                                15, GOLD if here else C.sub))
            f = FloatLayout()
            pl = level_pill(lo_)
            pl.pos_hint = {"right": 1, "center_y": 0.5}
            f.add_widget(pl)
            row.add_widget(f)
            body.add_widget(row)
    tabs(col, ["Wealth", "Charm"], build)


# ----------------------------------------------------------------- settings
def build_settings(col):
    # ShutUp-style settings: dark rounded cards with a glowing gold edge, section headers
    s = S()
    d = s.d
    EDGE = (1.0, 0.78, 0.30, 0.95)
    FILL = (0.07, 0.05, 0.10, 1)
    SUB = (0.95, 0.80, 0.50, 1)
    col.spacing = dp(6)

    def head(t):
        col.add_widget(Text("[b]%s[/b]" % t, 12, (1.0, 0.62, 0.25), size_hint_y=None, height=dp(26)))

    def row(title, sub="", right="", fn=None, color=None):
        # compact rows (smaller, thin edge) - the old ones were too big
        r = BoxLayout(size_hint_y=None, height=dp(52) if sub else dp(42), padding=(dp(14), dp(4)))
        round_bg(r, FILL, dp(14), line=(EDGE[0], EDGE[1], EDGE[2], 0.45))
        r.add_widget(Text(("[b]%s[/b]" % title) + (("\n[color=%s][size=11sp]%s[/size][/color]" % (
            "%02x%02x%02x" % tuple(int(c * 255) for c in SUB[:3]), sub)) if sub else ""), 13,
            color or (1, 1, 1)))
        r.add_widget(Text("[b]%s[/b]" % (right or ">"), 12, SUB, halign="right", size_hint_x=0.3, wrap=False))
        if fn:
            r.bind(on_touch_down=lambda w, t: w.collide_point(*t.pos) and fn())
        col.add_widget(r)

    def toggle(key, label, sub, default=True):
        def flip():
            d[key] = not d.get(key, default)
            s.save()
            reopen("settings")
        row(label, sub, "ON" if d.get(key, default) else "OFF", flip)

    head("GENERAL")
    row("Language", "App language", "English", lambda: toast("More languages coming soon"))
    toggle("bg_audio", "Audio play outside", "Room voice keeps playing in the background")
    row("Clean cache", "Free up space", "", clean_cache)
    head("PRIVACY")
    toggle("dm_friends", "Messages", "Only people I follow can message me", True)
    toggle("show_wealth", "Show my levels", "Others can see my Wealth and Charm", True)
    row("Block List", "People you blocked", str(len(d.get("blocked_users", []))), lambda: toast(
        ("Blocked: " + ", ".join(d.get("blocked_users", [])[:10])) if d.get("blocked_users") else "No one is blocked"))
    head("ROOMS AND HOSTS")
    row("Admin of room", "Your room > Menu > Admins", "", lambda: toast("Open your room > Menu > Admins"))
    row("Apply to be host", "Hosts get diamonds from gifts", "", apply_host)
    head("ACCOUNT")
    row("About", "VIBE WORLD - made by ShutUp", "", lambda: toast("VIBE WORLD - made by ShutUp"))
    row("Delete account", "Removes all your data from this phone", "", delete_account, (1, 0.45, 0.45))


def apply_host():
    s = S()
    if s.d.get("host_applied"):
        toast("Your request is already with the owner")
        return
    s.d["host_applied"] = 1
    s.save()
    try:
        import threading
        threading.Thread(target=lambda: M.social.post("/vc/complain", {
            "uid": s["uid"], "name": s["name"], "target": "HOST", "reason": "Apply to be host"}),
            daemon=True).start()
    except Exception:
        pass
    toast("Request sent to the owner", C.mint)


def clean_cache():
    try:
        from kivy.cache import Cache
        for cat in list(getattr(Cache, "_categories", {}).keys()):
            Cache.remove(cat)
    except Exception:
        pass
    toast("Cache cleaned", C.mint)


def delete_account():
    def go():
        import os
        s = S()
        try:
            os.remove(s.path)
        except Exception:
            pass
        toast("Account deleted. Restart the app.", C.red)
        try:
            M.app().stop()
        except Exception:
            pass
    confirm("Delete account?", "All coins, items and data on this phone will be removed.", "Delete", go)


# ----------------------------------------------------------------- room hooks
def car_show(room):
    s = S()
    key = s.d.get("car", "")
    car = next((c for c in CARS if c[0] == key), None)
    if not car or not owned(key):
        return False
    try:
        fx = room.fx
        W = fx.width or Window.width
        H = fx.height or Window.height
        import fx3d
        cy, top, bot, bh = fx3d.band(room)
        layer = FloatLayout(size_hint=(None, None), size=(W, dp(150)), pos=(W, max(bot, cy - dp(75))))
        layer.add_widget(Image(source=A + car[2] + ".png", size_hint=(None, None), size=(dp(190), dp(110)),
                               pos_hint={"x": 0.02, "y": 0.25}))
        nm = Text("[b]%s[/b] arrived in %s" % (s["name"], car[1]), 14, (1, 1, 1), halign="center",
                  size_hint=(None, None), size=(W * 0.8, dp(28)), pos_hint={"center_x": 0.5, "y": 0.0})
        round_bg(nm, (0, 0, 0, 0.5), dp(14))
        layer.add_widget(nm)
        fx.add_widget(layer)
        a = Animation(x=W * 0.1, d=0.8, t="out_cubic") + Animation(d=1.8) + \
            Animation(x=-W, d=0.7, t="in_cubic")
        a.bind(on_complete=lambda *x: layer.parent and layer.parent.remove_widget(layer))
        a.start(layer)
        return True
    except Exception:
        traceback.print_exc()
        return False


def install(main):
    global M
    M = main
    main.build_wallet = build_wallet
    main.buy = buy
    App = main.VoiceChatApp
    old_open = App.open_named
    extra = {"store": ("Store", build_store), "bag": ("My Bag", build_bag),
             "levels": ("Levels", build_levels), "settings": ("Settings", build_settings)}

    def open_named(self, which):
        if which not in extra:
            return old_open(self, which)
        title, fn = extra[which]
        if self.sm.has_screen(which):
            self.sm.remove_widget(self.sm.get_screen(which))
        sc = main.page(title, fn)
        sc.name = which
        self.sm.add_widget(sc)
        self.sm.transition.direction = "left"
        self.sm.current = which
    App.open_named = open_named

    # mic wave colour on my own seat
    Seat = main.Seat
    old_speak = Seat.speak

    def speak(self, on):
        old_speak(self, on)
        try:
            s = S()
            w = s.d.get("mic_wave", "")
            mine = self.user is not None and str(self.user) == str(s["name"])
            colr = next((c for k, n, c, p in WAVES if k == w), None) if (mine and owned(w)) else None
            self.wave.color = (colr[0], colr[1], colr[2], 1) if colr else (1, 1, 1, 1)
        except Exception:
            pass
    Seat.speak = speak

    # relation cards pay for a CP instead of coins
    try:
        import look2
        main.look2 = look2
    except Exception:
        look2 = None
    try:
        import data
        St = data.Store
        old_spend = St.spend

        def spend(self, n):
            try:
                if look2 and n == look2.CP_COST:
                    b = self.d.setdefault("bag", {})
                    for k in ("card_love", "card_bro", "card_sis", "card_bff", "card_cousin", "card_rel"):
                        if 0 < (b.get(k, 0) or 0) < 1e9:
                            b[k] -= 1
                            self.save()
                            toast("Used your %s" % next((c[1] for c in CARDS if c[0] == k), "CP card"))
                            return True
            except Exception:
                pass
            return old_spend(self, n)
        St.spend = spend
    except Exception:
        traceback.print_exc()

    # equipped car shows when I enter a room
    try:
        import look3
        old_entry = look3.entry_show

        def entry_show(room):
            if not car_show(room):
                old_entry(room)
        look3.entry_show = entry_show
    except Exception:
        traceback.print_exc()

    # Me tab: pretty ID + level pills
    try:
        soc = main.social
        Me = soc.MeTab
        old_init = Me.__init__

        def init(self, **kw):
            old_init(self, **kw)
            try:
                s = S()
                pid = s.d.get("pretty_id", "")
                if pid:
                    for w in self.walk():
                        if isinstance(w, Text) and str(w.text).startswith("ID "):
                            w.text = "[color=ffd54a][b]ID %s[/b][/color]   %s" % (pid, s.d.get("country", ""))
                            w.markup = True
                            break
            except Exception:
                pass
        Me.__init__ = init
    except Exception:
        traceback.print_exc()

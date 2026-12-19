# Real animated effects made from the owner's SVGA / MP4 files.
# Each effect is a sprite sheet (assets/fx_*.png) + its frame info (assets/fx_*.json).
# Used for: luxury gifts, entry cars / chariots (Store > Car and SVIP entries).
import json
import traceback

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image

M = None
A = "assets/"
_SHEETS = {}

# gift id -> effect sheet
GIFT_FX = {
    "rx_party_lamp": "fx_party_lamp",
    "rx_party_pizza": "fx_party_pizza",
    "rx_party_moon": "fx_party_moon",
    "rx_party_hero": "fx_party_hero",
    "rx_party_bouquet": "fx_party_bouquet",
    "rx_party_trophy": "fx_party_trophy",
    "rx_party_icecream": "fx_party_icecream",
    "rx_party_clover": "fx_party_clover",
    "rx_party_guitar": "fx_party_guitar",
    "rx_party_unicorn": "fx_party_unicorn",
    "rx_party_giftbox": "fx_party_giftbox",
    "rx_party_soundwave": "fx_party_soundwave",
    "rx_party_music": "fx_party_music",
    "rx_party_confetti": "fx_party_confetti",
    "rx_party_lantern": "fx_party_lantern",
    "rx_hearts": "fx_hearts", "rx_chest": "fx_chest", "rx_lion": "fx_lion",
    "rx_icelion": "fx_lion_ice", "rx_car": "fx_car_gold", "rx_rubycar": "fx_car_ruby",
    "rx_chariot": "fx_chariot_gold", "rx_crown": "fx_crown", "rx_rubycrown": "fx_rubycrown",
}
NEW_GIFTS = [
    ("rx_party_lamp", "Magic Lamp Wish", 4499, "party_lamp_icon"),
    ("rx_party_pizza", "Pizza Party", 1999, "party_pizza_icon"),
    ("rx_party_moon", "Moon and Stars Hug", 2999, "party_moon_icon"),
    ("rx_party_hero", "Superhero Mic", 5999, "party_hero_icon"),
    ("rx_party_bouquet", "Flower Bouquet", 3499, "party_bouquet_icon"),
    ("rx_party_trophy", "Gaming Trophy XP", 6999, "party_trophy_icon"),
    ("rx_party_icecream", "Ice Cream Smile", 1999, "party_icecream_icon"),
    ("rx_party_clover", "Lucky Clover", 2499, "party_clover_icon"),
    ("rx_party_guitar", "Rock Star Guitar", 5499, "party_guitar_icon"),
    ("rx_party_unicorn", "Rainbow Unicorn", 7999, "party_unicorn_icon"),
    ("rx_party_giftbox", "Gift Box Pop-Up", 4999, "party_giftbox_icon"),
    ("rx_party_soundwave", "Soundwave Hug", 2999, "party_soundwave_icon"),
    ("rx_party_music", "Music Party", 3999, "party_music_icon"),
    ("rx_party_confetti", "Confetti Toast", 3499, "party_confetti_icon"),
    ("rx_party_lantern", "Cozy Lantern", 2499, "party_lantern_icon"),
    ("rx_hearts", "Love Burst", 9999, "fx_hearts_icon"),
    ("rx_chest", "Treasure Chest", 29999, "fx_chest_icon"),
    ("rx_car", "Gold Supercar", 39999, "fx_car_gold_icon"),
    ("rx_rubycar", "Ruby Supercar", 39999, "fx_car_ruby_icon"),
    ("rx_lion", "Fire Lion King", 59999, "fx_lion_icon"),
    ("rx_icelion", "Ice Lion King", 59999, "fx_lion_ice_icon"),
    ("rx_chariot", "Royal Chariot", 129999, "fx_chariot_gold_icon"),
    ("rx_crown", "Diamond Crown", 99999, "fx_crown_icon"),
    ("rx_rubycrown", "Ruby Crown", 99999, "fx_rubycrown_icon"),
]
# store cars with a real moving entry: key, name, picture, price per day, sheet
NEW_CARS = [
    ("xcar_gold", "Gold Supercar", "fx_car_gold_icon", 3999, "fx_car_gold"),
    ("xcar_ruby", "Ruby Supercar", "fx_car_ruby_icon", 3999, "fx_car_ruby"),
    ("xcar_sapphire", "Sapphire Supercar", "fx_car_sapphire_icon", 3999, "fx_car_sapphire"),
    ("xcar_emerald", "Emerald Supercar", "fx_car_emerald_icon", 3999, "fx_car_emerald"),
    ("xcar_pink", "Pink Diamond Supercar", "fx_car_pink_icon", 3999, "fx_car_pink"),
    ("xcar_black", "Black Pearl Supercar", "fx_car_black_icon", 4500, "fx_car_black"),
    ("xcar_silver", "Silver Ghost Supercar", "fx_car_silver_icon", 4500, "fx_car_silver"),
    ("xchariot_gold", "Royal Gold Chariot", "fx_chariot_gold_icon", 7777, "fx_chariot_gold"),
    ("xchariot_silver", "Silver Pegasus Chariot", "fx_chariot_silver_icon", 6666, "fx_chariot_silver"),
    ("xchariot_rose", "Rose Pegasus Chariot", "fx_chariot_rose_icon", 6666, "fx_chariot_rose"),
    ("xchariot_sapphire", "Sapphire Pegasus Chariot", "fx_chariot_sapphire_icon", 6666, "fx_chariot_sapphire"),
    ("xcar_dragon", "Dragon Fire Supercar", "fx_car_dragon_icon", 8888, "fx_car_dragon"),
    ("xcar_red", "Red Grand Tourer", "fx_car_red_icon", 2999, "fx_car_red"),
    ("xcar_pinkcab", "Pink Dream Cabrio", "fx_car_pinkcab_icon", 3333, "fx_car_pinkcab"),
    ("xyacht", "Royal Gold Yacht", "fx_yacht_icon", 9999, "fx_yacht"),
    ("xjet", "Golden Private Jet", "fx_jet_icon", 9999, "fx_jet"),
    ("xcar_bluedragon", "Blue Dragon Supercar", "fx_car_bluedragon_icon", 8888, "fx_car_bluedragon"),
    ("xcar_bluegt", "Blue Grand Tourer", "fx_car_bluegt_icon", 2999, "fx_car_bluegt"),
    ("xyacht_rose", "Rose Gold Yacht", "fx_yacht_rose_icon", 9999, "fx_yacht_rose"),
    ("xjet_emerald", "Emerald Private Jet", "fx_jet_emerald_icon", 9999, "fx_jet_emerald"),
]
CAR_FX = {c[0]: c[4] for c in NEW_CARS}
# old store vehicles that now get a real moving entry too
CAR_FX.update({"car7": "fx_yacht", "car8": "fx_jet"})
CAR_NAME = {c[0]: c[1] for c in NEW_CARS}
CAR_NAME.update({"car7": "Luxury Yacht", "car8": "Golden Jet"})


def anim(pic):
    """Animated (zip) version of a badge / nameplate if we have one, else the png."""
    import os
    alt = {"badge_shield": "abadge_shield", "badge_flame": "abadge_flame", "badge_diamond": "abadge_diamond",
           "badge_crown": "abadge_crown", "badge_mic": "abadge_mic", "badge_wealth": "abadge_wealth",
           "nameplate_leader": "anp_leader", "nameplate_member": "anp_member"}.get(pic, pic)
    if alt != pic and os.path.exists(A + alt + ".zip"):
        return A + alt + ".zip"
    return A + pic + ".png"


def id_level_pic(lv):
    """Animated ID-level medal: low (1-19), mid (20-49), high (50+)."""
    return A + ("aidlv_high" if lv >= 50 else "aidlv_mid" if lv >= 20 else "aidlv_low") + ".zip"
NEW_FRAMES = [("pulse_vip4", "VIP4 Tiger Frame", 120000, 0),
              ("pulse_vip5", "VIP5 Eagle Frame", 150000, 0),
              ("pulse_vip7", "VIP7 Lion Frame", 220000, 0),
              ("pulse_vip8", "VIP8 Phoenix Frame", 300000, 0),
              ("pulse_gold", "Royal Pulse Gold", 250000, 0),
              ("pulse_purple", "Royal Pulse Purple", 200000, 0),
              ("pulse_ice", "Royal Pulse Ice", 200000, 0)]


SVGA_OF = {
    "fx_car_dragon": "dragon_car_entry", "fx_car_bluedragon": "blue_dragon_car_entry",
    "fx_car_red": "entry_car", "fx_car_bluegt": "blue_entry_car", "fx_car_pinkcab": "pink_car_entry",
    "fx_yacht": "yacht_entry", "fx_yacht_rose": "rose_yacht_entry",
    "fx_jet": "jet_entry", "fx_jet_emerald": "emerald_jet_entry",
    "fx_crown": "gift_crown", "fx_rubycrown": "ruby_crown_gift",
}
# every sheet effect also has its own smooth 30 fps SVGA (svga/fx_*.svga, tools/sheet_to_svga.py)
for _n in ["fx_car_black", "fx_car_emerald", "fx_car_gold", "fx_car_pink", "fx_car_ruby", "fx_car_sapphire",
           "fx_car_silver", "fx_chariot_gold", "fx_chariot_rose", "fx_chariot_sapphire", "fx_chariot_silver",
           "fx_chest", "fx_hearts", "fx_lion", "fx_lion_ice"]:
    SVGA_OF.setdefault(_n, _n)
for _n in ("giftbox","soundwave","music","confetti","lantern","lamp","pizza","moon","hero","bouquet","trophy","icecream","clover","guitar","unicorn"):
    SVGA_OF["fx_party_" + _n] = "party_" + _n
# his real roaring lion (both lion gifts)
for _k in ("fx_lion", "fx_lion_ice"):
    SVGA_OF[_k] = "lion_real"
# his real moving yacht (night sea clip)
SVGA_OF["fx_lion_ice"] = "lion_ice"
SVGA_OF["fx_yacht"] = "yacht_real"
SVGA_OF["fx_yacht_rose"] = "yacht_rose"
# his real moving car (night road clip): EVERY car entry plays this one animation (svga/car_real.svga)
for _k in list(SVGA_OF):
    if _k.startswith("fx_car_"):
        SVGA_OF[_k] = "car_real"
# SVGA-only effects: which sheet to use until the file is downloaded
SHEET_OF = {"fx_car_bluedragon": "fx_car_dragon", "fx_car_bluegt": "fx_car_red",
            "fx_yacht_rose": "fx_yacht", "fx_jet_emerald": "fx_jet", "fx_rubycrown": "fx_crown"}


def svga_ready(name):
    try:
        import svga_player
        return name in SVGA_OF and svga_player.is_ready(SVGA_OF[name])
    except Exception:
        return False


def prefetch_all():
    try:
        import svga_player
        svga_player.prefetch(sorted(set(SVGA_OF.values())))
    except Exception:
        traceback.print_exc()


def sheet(name):
    name = SHEET_OF.get(name, name)
    if name.startswith("fx_party_"):
        return [], {"w": 256, "h": 256}
    if name not in _SHEETS:
        info = json.load(open(A + name + ".json"))
        tex = CoreImage(A + name + ".png").texture
        frames = []
        H = tex.height
        for i in range(info["n"]):
            r, c = divmod(i, info["cols"])
            frames.append(tex.get_region(c * info["w"], H - (r + 1) * info["h"], info["w"], info["h"]))
        _SHEETS[name] = (frames, info)
    return _SHEETS[name]


class FxPlayer(Image):
    """Plays a sprite sheet once (or `loops` times) and removes itself."""

    def __init__(self, name, loops=1, on_end=None, **kw):
        kw.setdefault("fit_mode", "contain")
        super().__init__(**kw)
        self.frames, info = sheet(name)
        self.left = len(self.frames) * loops
        self.i = 0
        self.on_end = on_end
        self.texture = self.frames[0]
        self.ev = Clock.schedule_interval(self.step, 1.0 / max(1, info["fps"]))

    def step(self, dt):
        self.i += 1
        if self.i >= self.left:
            self.ev.cancel()
            if self.on_end:
                self.on_end(self)
            elif self.parent:
                self.parent.remove_widget(self)
            return False
        self.texture = self.frames[self.i % len(self.frames)]


def _band(room):
    import fx3d
    return fx3d.band(room)


# effects made from videos on a black background: drawn with "screen" blending so the
# black disappears and only the lion / hearts / chest show (no dark box)
DARK_BG = ("lion_real", "lion_ice", "fx_hearts", "fx_chest", "fx_lion", "fx_lion_ice", "gift_fx_hearts", "gift_fx_chest", "gift_fx_lion", "gift_fx_lion_ice")


def _screen_blend(layer):
    try:
        from kivy.graphics import Callback
        from kivy.graphics.opengl import (glBlendFunc, GL_ONE, GL_ONE_MINUS_SRC_COLOR,
                                          GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        with layer.canvas.before:
            Callback(lambda *_: glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR))
        with layer.canvas.after:
            Callback(lambda *_: glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA))
    except Exception:
        traceback.print_exc()


def play(room, name, wide=True, loops=1, label=None, big=False):
    """Effect in the room. Entries play in the band between seats and chat;
    gifts (big=True) play large across the middle of the whole screen."""
    try:
        fx = room.fx
        W = fx.width or Window.width
        cy, top, bot, bh = _band(room)
        if big:
            H = Window.height
            cy, bh = H * 0.5, H * 0.62
        frames, info = sheet(name)
        ratio = info["h"] / float(info["w"])
        if SVGA_OF.get(name) in ("car_real", "yacht_real", "lion_real", "lion_ice", "yacht_rose") or (SVGA_OF.get(name) or "").startswith("party_"):
            ratio = 270 / 480.0
        w = W * (1.25 if big else (1.0 if wide else 0.75))
        h = w * ratio
        if h > bh * 1.15:
            h = bh * 1.15
            w = h / ratio
        layer = FloatLayout(size_hint=(None, None), size=(W, h + dp(34)), pos=(0, cy - h / 2 - dp(17)))

        def done(p):
            Animation(opacity=0, d=0.3).start(layer)
            Clock.schedule_once(lambda dt: layer.parent and layer.parent.remove_widget(layer), 0.35)
        if svga_ready(name):
            import svga_player
            mvr = svga_player._MOVIES.get(SVGA_OF[name])
            if mvr is not None or svga_player.local_path(SVGA_OF[name]):
                p = svga_player.SvgaView(SVGA_OF[name], loops=max(1, loops), on_end=done,
                                         size_hint=(None, None), size=(w, h),
                                         pos_hint={"center_x": 0.5, "top": 1})
            else:
                p = FxPlayer(name, loops=loops, on_end=done, size_hint=(None, None), size=(w, h),
                             pos_hint={"center_x": 0.5, "top": 1})
        else:
            prefetch_all()
            p = FxPlayer(name, loops=loops, on_end=done, size_hint=(None, None), size=(w, h),
                         pos_hint={"center_x": 0.5, "top": 1})
        layer.add_widget(p)
        if SVGA_OF.get(name) in DARK_BG or name in DARK_BG:
            _screen_blend(layer)
        if label:
            from ui import Text
            t = Text(label, 14, (1, 0.95, 0.8), halign="center", size_hint=(None, None),
                     pos_hint={"center_x": 0.5, "y": 0},
                     outline_width=1, outline_color=(0, 0, 0, 0.85))
            t.width, t.height = W * 0.86, dp(28)
            layer.add_widget(t)
        fx.add_widget(layer)
        return True
    except Exception:
        traceback.print_exc()
        return False


def install(main):
    global M
    M = main
    from kivy.clock import Clock as _C
    _C.schedule_once(lambda dt: prefetch_all(), 8)
    _C.schedule_once(lambda dt: __import__('art').prefetch_all(), 14)
    import data
    # gifts
    have = {g[0] for g in data.GIFTS}
    for g in NEW_GIFTS:
        if g[0] not in have:
            data.GIFTS.append(g)
    # frames (animated on seats / profile, see frame_src)
    have = {f[0] for f in data.FRAMES}
    for f in NEW_FRAMES:
        if f[0] not in have:
            data.FRAMES.append(f)
    # gift panel: a "Luxury" tab with the real effects
    try:
        import look2
        old_tabs = look2.gift_tabs

        def gift_tabs():
            # only gifts with a real moving animation - the old still / spinning pictures are gone
            try:                            # gifts the owner switched off are not shown
                import main as _m
                _off = set(_m.app().store.admin.get("gifts_off") or [])
            except Exception:
                _off = set()
            by = {g[0]: g for g in NEW_GIFTS if g[1] not in _off}
            pick = lambda keys: [("Effect", by[k]) for k in keys if k in by]
            party = sorted([g for g in NEW_GIFTS if g[0].startswith("rx_party_") and g[1] not in _off], key=lambda g: g[2])
            return [("Popular", [("Effect", g) for g in party]),
                    ("Lucky", pick(["rx_party_clover", "rx_party_lamp", "rx_party_giftbox", "rx_chest"])),
                    ("Couple", pick(["rx_hearts", "rx_party_moon", "rx_party_bouquet", "rx_party_soundwave"])),
                    ("RelationShip", pick(["rx_car", "rx_rubycar", "rx_chariot"])),
                    ("Luxury", pick(["rx_lion", "rx_icelion", "rx_crown", "rx_rubycrown", "rx_chariot"]))]
        look2.gift_tabs = gift_tabs
    except Exception:
        traceback.print_exc()
    # play the real effect when a luxury gift is sent
    try:
        R = main.RoomScreen
        old_play = R.play_gift
        by_pic = {g[3]: GIFT_FX[g[0]] for g in NEW_GIFTS}

        def play_gift(self, pic, n, price, won):
            if pic in by_pic:
                # only the real moving effect - no second spinning picture behind it
                play(self, by_pic[pic], wide=True, big=True)
                return None
            return old_play(self, pic, n, price, won)
        R.play_gift = play_gift
    except Exception:
        traceback.print_exc()
    # store cars + entry show
    try:
        import store5
        have = {c[0] for c in store5.CARS}
        for c in NEW_CARS:
            if c[0] not in have:
                store5.CARS.append(c[:4])
        old_show = store5.car_show

        def car_show(room):
            s = store5.S()
            key = s.d.get("car", "")
            if key in CAR_FX and store5.owned(key):
                nm = CAR_NAME.get(key, "a car")
                return play(room, CAR_FX[key], label="[b]%s[/b] arrived in %s" % (s["name"], nm))
            return old_show(room)
        store5.car_show = car_show
    except Exception:
        traceback.print_exc()
    # SVIP entry without a car: SVIP7-8 Royal Chariot, SVIP4-6 Gold Supercar
    try:
        import look3
        old_entry = look3.entry_show

        def entry_show(room):
            try:
                s = M.app().store
                key = s.d.get("car", "")
                lv = look3.svip_of(s)
                if not (key and key in CAR_FX) and lv >= 4:
                    import store5
                    if not (key and store5.owned(key)):
                        nm = "Royal Chariot" if lv >= 7 else "Gold Supercar"
                        play(room, "fx_chariot_gold" if lv >= 7 else "fx_car_gold",
                             label="[b]%s[/b] (SVIP%d) arrived in %s" % (s["name"], lv, nm))
                        return
            except Exception:
                traceback.print_exc()
            old_entry(room)
        look3.entry_show = entry_show
    except Exception:
        traceback.print_exc()

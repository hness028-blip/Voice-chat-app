# Everything the app remembers (coins, SVIP, family ...) and the owner's
# control settings (winning rate, lucky backup). For now it is saved on the
# phone; later the same numbers will come from the owner's server.
import json
import os
import random
import threading
import time

SVIP_NEED = [50000, 200000, 600000, 1500000, 4000000, 10000000, 25000000]

SVIP_PERKS = [
    # (unlocks at SVIP level, perk name)
    (1, "SVIP medal"), (1, "Colored name"), (1, "Avatar frame"),
    (2, "Colored ID"), (2, "Upgrade announcement"), (2, "Entry sparkle"),
    (3, "Colored room name"), (3, "Seat glow"), (3, "Profile card"),
    (4, "Entry vehicle"), (4, "Room banner"), (4, "30-seat room"),
    (5, "SVIP gifts"), (5, "Event promotion"), (5, "Kick protection"),
    (6, "Special homepage"), (6, "Custom ID"), (6, "Hide in room"),
    (7, "Golden crown entry"), (7, "VIP support"), (7, "All perks"),
]

GIFTS = [
    # id, name, price, picture
    ("heart", "Heart", 10, "gift_heart"),
    ("rose", "Rose", 50, "gift_rose"),
    ("star", "Star", 199, "gift_star"),
    ("cake", "Cake", 499, "gift_cake"),
    ("diamond", "Diamond", 999, "gift_diamond"),
    ("crown", "Crown", 2999, "gift_crown"),
    ("car", "Sports Car", 9999, "gift_car"),
    ("rocket", "Rocket", 29999, "gift_rocket"),
    ("kiss", "Kiss Box", 99, "gift_kiss"),
    ("kitten", "Kittens", 299, "gift_kitten"),
    ("dolphin", "Dolphin Fountain", 1999, "gift_dolphin"),
    ("lion", "Fire Lion", 4999, "gift_lion"),
    ("castle", "Castle Box", 13140, "gift_slide"),
    ("tree", "Money Tree", 52000, "gift_tree"),
    # VIBE WORLD collection
    ("v_rose", "Crystal Rose", 30, "gift_v_rose"),
    ("v_heart", "Ruby Heart", 99, "gift_v_heart"),
    ("v_pinkheart", "Pink Heart", 199, "gift_v_pinkheart"),
    ("v_roses", "Rose Vase", 299, "gift_v_roses"),
    ("v_teddy", "Teddy Love", 520, "gift_v_teddy"),
    ("v_ring", "Diamond Ring", 1314, "gift_v_ring"),
    ("v_diamond", "Big Diamond", 1999, "gift_v_diamond"),
    ("v_crownstand", "Royal Crown", 3999, "gift_v_crownstand"),
    # premium gifts: big full-screen animation
    ("pg_lion", "Golden Lion", 19999, "gift_pg_lion"),
    ("pg_tiger", "White Tiger", 19999, "gift_pg_tiger"),
    ("pg_car", "Neon Supercar", 29999, "gift_pg_car"),
    ("pg_heli", "Party Heli", 39999, "gift_pg_heli"),
    ("pg_icedragon", "Ice Dragon", 66666, "gift_pg_icedragon"),
    ("pg_dragon", "Fire Dragon", 99999, "gift_pg_dragon"),
]

LUCKY_GIFTS = [
    ("clover", "Lucky Clover", 20, "gift_clover"),
    ("lucky", "Lucky Box", 100, "gift_lucky"),
    ("lstar", "Lucky Star", 500, "gift_star"),
]

# Avatar frames: id, name, price in coins, SVIP level needed (0 = anyone)
# only the good-looking frames are sold (the flat ring ones, the cut-off "reflection" ones and the
# VIP crest ones that covered the face were taken out on 2026-12-19)
FRAMES = [
    ("p_dragon", "Golden Dragon", 120000, 0),
    ("blackdragon", "Black Dragon", 150000, 0),
    ("icephoenix", "Ice Phoenix", 150000, 0),
    ("emerald2", "Emerald Crown", 90000, 0),
    ("whitecrown", "White-Gold Crown", 200000, 0),
]

# Animated (GIF) gifts - only SVIP6 and up can send them
GIF_SVIP = 6
GIF_GIFTS = [
    ("fireworks", "Fireworks", 50000, "gifticon_fireworks"),
    ("starshower", "Star Shower", 99999, "gifticon_starshower"),
    ("crown", "Royal Crown", 199999, "gifticon_crown"),
]
GIF_FRAMES = 16

STICKERS = ["hello", "hearts", "v1", "v2", "v3", "v4", "v5", "bear_cool", "bear_laugh", "bear_love", "bear_party", "bear_wave", "bear_shy",
            "bear_cry", "bear_angry"]
EMOJIS = STICKERS + ["smile", "laugh", "love", "wink", "cool", "wow", "kiss", "star", "sad", "oops"]

PACKS = [  # US dollars -> coins, same rate as before (Rs 1,000 = 50,000 coins -> $1 = 14,000 coins)
    (1, 14000), (5, 70000), (10, 140000), (25, 350000), (50, 700000), (100, 1400000),
]

FAMILY_REWARDS = [(2, 2000), (3, 5000), (5, 20000), (8, 50000), (10, 100000)]

TASKS = [
    ("gift", "Send 1 gift today", 300),
    ("game", "Play 1 game today", 300),
    ("mic", "Take a mic seat", 200),
    ("emoji", "Send emoji on mic", 100),
]

def is_reserved_name(name):
    """The name ShutUp (also in disguised spellings) belongs only to the owner."""
    n = str(name).lower()
    for a, b in (("0", "o"), ("@", "o"), ("1", "i"), ("!", "i"), ("|", "i"), ("3", "e"),
                 ("$", "s"), ("5", "s")):
        n = n.replace(a, b)
    n = "".join(ch for ch in n if "a" <= ch <= "z")
    return "shutup" in n


DEFAULT_ADMIN = {
    "win_rate": 0.45,       # games: chance of winning (0.0 - 1.0)
    "lucky_backup": 0.60,   # lucky gifts: on average this part of the price comes back
    "server": "https://voicechat.hness028.workers.dev",   # owner's control server
}


class Store:
    def __init__(self, folder):
        self.path = os.path.join(folder, "voicechat_data.json")
        self.d = {
            "name": "Guest%d" % random.randint(1000, 9999), "uid": str(random.randint(100000, 999999)),
            "coins": 20000, "recharged": 0, "sent": 0, "received": 0,
            "family": "", "family_exp": 0, "family_claimed": [],
            "checkin": "", "tasks_day": "", "tasks_done": [], "tasks_claimed": [],
            "seats": 15, "theme": "Ocean", "room_name": "ShutUp Room",
            "frames_owned": [], "frame": "", "wallpaper": "room_moon.jpg",
            "seat_skin": "gold", "avatar": "avatar.png", "following": [],
        }
        self.admin = dict(DEFAULT_ADMIN)
        try:
            with open(self.path) as f:
                self.d.update(json.load(f))
        except Exception:
            pass
        # the old demo Wallet gave free coins (and SVIP) to anyone: take that back once, never from the owner
        if not self.d.get("owner_ok") and not self.d.get("demo_wiped"):
            free = int(self.d.get("recharged", 0) or 0)
            if free > 0:
                if self.d.get("first_bonus_used"):
                    free += free // 5
                self.d["coins"] = max(0, int(self.d.get("coins", 0) or 0) - free)
                self.d["recharged"] = 0
                self.d["first_bonus_used"] = 0
            self.d["demo_wiped"] = 1
        if self.d.get("owner_ok"):           # owner: ID 143 + name ShutUp, always
            self.d["uid"], self.d["name"] = "143", "SHUT UP"
        elif self.d.get("uid") == "143":     # nobody else may hold 143
            self.d["uid"] = str(random.randint(100000, 999999))
        here = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(here, "admin.json")) as f:
                self.admin.update(json.load(f))
        except Exception:
            pass
        self._new_day()
        threading.Thread(target=self._fetch_admin, daemon=True).start()

    def _post(self, path, payload):
        url = self.admin.get("server")
        if not url:
            return None
        import ssl
        import urllib.request
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = None
        req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(payload).encode(),
                                     headers={"User-Agent": "VoiceChatApp",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
            return json.loads(r.read().decode())

    def admin_call(self, what, payload=None):
        """Owner panel inside the app: the same controls as the web admin page."""
        url = self.admin.get("server")
        import ssl
        import urllib.request
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = None
        req = urllib.request.Request(
            url.rstrip("/") + "/vc/admin/" + what,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"User-Agent": "VoiceChatApp", "Content-Type": "application/json",
                     "x-pass": self.d.get("admin_pass", "")})
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            return json.loads(r.read().decode())

    def public_tags(self):
        """What others must see on my card / seat / chat: VIP, levels, family, special ID."""
        out = {}
        try:
            import look5
            out["vip"] = look5.vip_lv(self)
            out["wl"] = look5.wealth_lv(self)
            out["cl"] = look5.charm_lv(self)
        except Exception:
            pass
        out["fam"] = str(self.d.get("family", "") or "")[:20]
        out["pretty"] = 1 if self.d.get("pretty_id") else 0
        return out

    def ping(self):
        """Ask the owner's server: am I blocked? any coins for me? new settings?"""
        try:
            r = self._post("/vc/ping", {"uid": self.d["uid"], "name": self.d["name"],
                                        "svip": self.svip(), "coins": self.d["coins"],
                                        "hidden": 1 if self.hidden() else 0, **self.public_tags()})
        except Exception:
            return None
        if r and isinstance(r.get("settings"), dict):
            self.admin.update(r["settings"])
        try:
            import social
            social.ensure_dp_shared()
        except Exception:
            pass
        if r and "role" in r and r.get("role", "") != self.d.get("role", ""):
            self.d["role"] = r.get("role", "")
            self.save()
        return r

    # ----- follow + messages (no follow = only 1 message to that person) -----
    def follow(self, target, on=True):
        r = self._post("/vc/follow", {"uid": self.d["uid"], "target": str(target), "on": on})
        f = self.d.setdefault("following", [])
        if r and r.get("ok"):
            if on and str(target) not in f:
                f.append(str(target))
            if not on and str(target) in f:
                f.remove(str(target))
            self.save()
        return r

    def dm_send(self, to, text):
        return self._post("/vc/dm/send", {"from": self.d["uid"], "to": str(to), "text": text})

    def dm_inbox(self):
        return self._post("/vc/dm/inbox", {"uid": self.d["uid"]})

    def report(self, against, against_name, reason):
        try:
            return self._post("/vc/report", {"from": self.d["uid"], "from_name": self.d["name"],
                                             "against": against, "against_name": against_name,
                                             "reason": reason})
        except Exception:
            return None

    def _fetch_admin(self):
        url = self.admin.get("server")
        if not url:
            return
        try:
            import ssl
            import urllib.request
            try:
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ctx = None
            req = urllib.request.Request(url.rstrip("/") + "/vc/settings",
                                         headers={"User-Agent": "VoiceChatApp"})
            with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
                self.admin.update(json.loads(r.read().decode()))
        except Exception:
            pass

    def save(self):
        try:
            with open(self.path, "w") as f:
                json.dump(self.d, f)
        except Exception:
            pass

    def __getitem__(self, k):
        return self.d[k]

    def __setitem__(self, k, v):
        self.d[k] = v
        self.save()

    # ----- coins -----
    def spend(self, n):
        if self.d["coins"] < n:
            return False
        self["coins"] = self.d["coins"] - n
        return True

    def add(self, n):
        self["coins"] = self.d["coins"] + int(n)

    def hidden(self):
        """owner's invisible mode: no visitor mark, no 'joined' announcement"""
        return bool((self.d.get("owner_ok") or str(self.d.get("uid")) == "143") and self.d.get("hidden"))

    def add_free(self, n):
        """Free gold (daily check-in, tasks, family claim, free games, free lucky box): CLOSED.
        Gold only from the owner or a reseller. The owner can open it again (admin setting free_gold)."""
        if self.d.get("owner_ok") or (getattr(self, "admin", {}) or {}).get("free_gold"):
            self.add(n)

    # ----- SVIP -----
    def svip(self):
        if self.d.get("owner_ok"):           # owner ID 143: SVIP8 forever
            return 8
        lv = 0
        for i, need in enumerate(SVIP_NEED):
            if self.d["recharged"] >= need:
                lv = i + 1
        return lv

    def has(self, perk):
        lv = self.svip()
        return any(p == perk and l <= lv for l, p in SVIP_PERKS)

    # ----- family -----
    def fam_level(self):
        exp, lv = self.d["family_exp"], 1
        while exp >= 2000 * lv * lv:
            lv += 1
        return lv

    def fam_progress(self):
        lv = self.fam_level()
        lo, hi = 2000 * (lv - 1) ** 2, 2000 * lv * lv
        return (self.d["family_exp"] - lo) / float(hi - lo), hi

    # ----- daily tasks -----
    def _new_day(self):
        today = time.strftime("%Y-%m-%d")
        if self.d.get("tasks_day") != today:
            self.d.update(tasks_day=today, tasks_done=[], tasks_claimed=[])
            self.save()

    def task(self, key):
        self._new_day()
        if key not in self.d["tasks_done"]:
            self.d["tasks_done"].append(key)
            self.save()

    # ----- owner controlled luck -----
    def win(self, scale=1.0):
        return random.random() < float(self.admin.get("win_rate", 0.45)) * scale

    def lucky_return(self, price):
        """Lucky gift: how many coins come back. Average = lucky_backup x price."""
        b = float(self.admin.get("lucky_backup", 0.6))
        r = random.random()
        if r < b * 0.02:
            return price * 20, 20
        if r < b * 0.02 + b * 0.04:
            return price * 5, 5
        if r < b * 0.02 + b * 0.04 + b * 0.20:
            return price * 2, 2
        return 0, 0

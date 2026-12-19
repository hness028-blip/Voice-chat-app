# Look 5: cleaner profile and room details.
#   - Me tab: compact header (photo + frame, name, ID + copy, one row of small chips),
#     Friends / Following / Followers / Visitors (+new), Balance and SVIP cards, and a
#     clean list with icons and arrows. Small, even fonts.
#   - Tap on someone (seat, people list) -> small card at the bottom first (photo, name,
#     ID copied, levels, SVIP, roles, Follow / Gift / Message / Full profile).
#   - Tap on Room:ID -> ID copied.
#   - My profile page with Edit, "Laga hua" (what I am wearing, days left, tap to see it)
#     and what I own but don't wear, with "Lagao".
#   - Visitors list with date + time, newest first, new ones counted.
#   - Room themes picker in the room Menu; every entry also writes a chat line.
#   - Owner (ID 143): OWNER + CEO + Official everywhere.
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
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from look2 import Tap

M = None
A = "assets/"
OWNER_ID = "143"
GOLD = (1.0, 0.80, 0.32)


def S():
    return M.app().store


def ui():
    import ui as _ui
    return _ui


def copy_id(uid, what="ID"):
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(str(uid))
    except Exception:
        pass
    M.toast("%s %s copied" % (what, uid), M.C.mint)


def is_owner_id(uid):
    return str(uid) == OWNER_ID


def vip_lv(s):
    """VIP1-8 from the wealth level: VIP1 at Lv1, then one VIP every 10 levels (VIP8 at Lv70+)."""
    try:
        if str(s["uid"]) == OWNER_ID:
            return 8
        try:
            import room_rewards
            paid = room_rewards.vip_from_bought(s)       # VIP by how much gold was bought
        except Exception:
            paid = 0
        return max(paid, min(8, wealth_lv(s) // 10))   # a new ID starts with no VIP (VIP1 at wealth Lv10)
    except Exception:
        return 0


def fx_over(box, kind="fx_sparkle"):
    """owner's moving sparkles / embers over a badge or plate (box must be a FloatLayout)"""
    try:
        box.add_widget(Image(source=A + kind + ".zip", anim_delay=1 / 15.0, fit_mode="fill",
                             size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    except Exception:
        pass
    return box


def family_badge(name, h=None):
    """Family badge: the owner's golden dragon badge with the family name on the plate."""
    h = h or dp(22)
    w = h * 2.264
    box = FloatLayout(size_hint=(None, None), size=(w, h))
    box.add_widget(Image(source=A + "family_dragon.png", fit_mode="fill", size_hint=(1, 1), pos_hint={"x": 0, "y": 0}))
    lb = ui().Text("[b][i]%s[/i][/b]" % (name or "FAMILY")[:10], 11, (1, 0.95, 0.84), halign="center", wrap=False,
                   shorten=True, outline_width=1, outline_color=(0.25, 0.0, 0.0, 1),
                   size_hint=(0.52, 0.6), pos_hint={"x": 0.40, "center_y": 0.5})
    lb.bind(size=lambda w_, *x: setattr(w_, "font_size", max(dp(8), w_.height * 0.62)))
    box.add_widget(lb)
    return fx_over(box, "fx_embers")


def vip_badge(lv, h=None):
    h = h or dp(22)
    k = max(1, min(8, lv))
    if h >= dp(40):          # big places: the owner's moving crown-and-wings VIP badge
        return Image(source=A + "badge_vipanim%d.zip" % k, anim_delay=1 / 14.0, size_hint=(None, None),
                     size=(h * 1.7, h), fit_mode="contain")
    return Image(source=A + "vip%d.png" % k, size_hint=(None, None),
                 size=(h * 2.8, h), fit_mode="contain")


def wealth_lv(s):
    try:
        import store5
        return store5.level_of(s.d.get("sent", 0))
    except Exception:
        return 1


def charm_lv(s):
    try:
        import store5
        return store5.level_of(s.d.get("received", 0))
    except Exception:
        return 1


# ---------------------------------------------------------------- small chips
def chip(text, color, size=10, text_color=(1, 1, 1)):
    """Roles use the shiny gold-framed badge pictures (assets/rb_*.png); other text a pill."""
    import os
    p = A + "rb_%s.png" % text.lower().replace(" ", "_")
    if os.path.exists(p):
        try:
            import json
            ratio = json.load(open(A + "rb_sizes.json")).get(text.lower().replace(" ", "_"), 3.4)
        except Exception:
            ratio = 3.4
        return Image(source=p, size_hint=(None, None), size=(dp(22) * ratio, dp(22)), fit_mode="contain")
    import look2
    return look2.pill(text, color, size=size, text_color=text_color)


_LV_TIERS = [   # (from level, dark, light) - wealth; charm uses the pink set
    (0, (0.16, 0.55, 0.30), (0.45, 0.90, 0.55)),
    (10, (0.10, 0.35, 0.80), (0.45, 0.75, 1.00)),
    (20, (0.42, 0.18, 0.80), (0.78, 0.55, 1.00)),
    (30, (0.80, 0.42, 0.05), (1.00, 0.82, 0.30)),
    (50, (0.75, 0.08, 0.10), (1.00, 0.70, 0.25)),
]
_LV_CHARM = [
    (0, (0.75, 0.25, 0.55), (1.00, 0.62, 0.85)),
    (20, (0.62, 0.10, 0.55), (1.00, 0.50, 0.85)),
    (40, (0.55, 0.05, 0.35), (1.00, 0.40, 0.65)),
]
_grad_cache = {}


def _grad(c1, c2):
    """small vertical gradient texture: light on top, dark at the bottom (glossy look)."""
    k = (c1, c2)
    if k not in _grad_cache:
        from kivy.graphics.texture import Texture
        h = 16
        buf = bytearray()
        for y in range(h):
            f = y / (h - 1.0)                 # 0 = bottom
            f = f ** 0.8
            for c in range(3):
                buf.append(int(255 * (c1[c] * (1 - f) + c2[c] * f)))
            buf.append(255)
        t = Texture.create(size=(1, h), colorfmt="rgba")
        t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
        _grad_cache[k] = t
    return _grad_cache[k]


def lv_chip(kind, lv):
    """Wealth / Charm level badge like the big apps: glossy two-tone pill, tier crest on the left,
    bold "Lv.N", and a light that sweeps across. Higher levels shine brighter and faster."""
    u = ui()
    from kivy.graphics import Color as _C, RoundedRectangle as _RR, Rectangle as _R
    from kivy.animation import Animation
    try:
        import store5
        _colr, pic = store5.tier(lv)
    except Exception:
        pic = "rw_star"
    tiers = _LV_CHARM if kind == "c" else _LV_TIERS
    dark, light = tiers[0][1], tiers[0][2]
    for frm, d_, l_ in tiers:
        if lv >= frm:
            dark, light = d_, l_
    w = dp(64)
    p = FloatLayout(size_hint=(None, None), size=(w, dp(22)))
    body = FloatLayout(size_hint=(None, None), size=(w - dp(8), dp(18)), pos_hint={"right": 1, "center_y": 0.5})
    with body.canvas.before:
        _C(1, 0.92, 0.6, 1)                                     # thin gold rim
        rim = _RR(radius=[dp(9)])
        _C(1, 1, 1, 1)
        fill = _RR(radius=[dp(8)], texture=_grad(dark, light))
        _C(1, 1, 1, 0.28)                                       # glossy top half
        gloss = _RR(radius=[dp(8), dp(8), 0, 0])

    def lay(wd, *x):
        rim.pos, rim.size = wd.pos, wd.size
        fill.pos, fill.size = (wd.x + dp(1), wd.y + dp(1)), (wd.width - dp(2), wd.height - dp(2))
        gloss.pos, gloss.size = (wd.x + dp(1), wd.y + wd.height / 2), (wd.width - dp(2), wd.height / 2 - dp(1))
    body.bind(pos=lay, size=lay)
    with body.canvas.after:
        sc = _C(1, 1, 1, 0.0)
        sh = _R(size=(dp(10), dp(18)))
    lab = u.Text("[b][i]Lv.%d[/i][/b]" % lv, 11, (1, 1, 1), halign="center", wrap=False,
                 outline_width=1, outline_color=(*dark, 1), size_hint=(1, 1), pos_hint={"x": 0.12, "y": 0})
    body.add_widget(lab)
    p.add_widget(body)
    crest = Image(source=A + pic + ".png", size_hint=(None, None), size=(dp(24), dp(24)),
                  pos_hint={"x": -0.04, "center_y": 0.5})
    p.add_widget(crest)
    try:
        sp = max(0.5, 1.6 - lv / 60.0)
        st = {"x": 0.0}

        def sweep(dt):                               # light running across the badge
            st["x"] = (st["x"] + dt / sp) % 1.6
            f = st["x"]
            x = body.x + body.width * f - dp(10)
            lo, hi = body.x + dp(2), body.right - dp(2)
            x0, x1 = max(lo, x), min(hi, x + dp(10))          # stay inside the badge
            sh.pos = (x0, body.y + dp(2))
            sh.size = (max(0, x1 - x0), body.height - dp(4))
            sc.a = (0.30 + min(0.45, lv / 120.0)) if f < 1.0 else 0.0
        from kivy.clock import Clock
        ev = Clock.schedule_interval(sweep, 1 / 30.0)
        p.bind(parent=lambda wd, par: ev.cancel() if par is None else None)
        a = Animation(size=(dp(27), dp(27)), d=0.6, t="in_out_sine") + Animation(size=(dp(23), dp(23)), d=0.6, t="in_out_sine")
        a.repeat = True
        a.start(crest)
    except Exception:
        pass
    return p


ROLE_ORDER = ["Reseller", "BD", "Agency", "Agent", "Host", "CS", "Admin", "Manager", "Supervisor",
              "Super Admin", "Official"]
ROLE_COL = {"Reseller": (0.85, 0.45, 0.10), "BD": (0.75, 0.20, 0.15), "Agency": (0.60, 0.10, 0.25),
            "Agent": (0.20, 0.45, 0.75), "Host": (0.85, 0.30, 0.55), "CS": (0.15, 0.55, 0.45),
            "Admin": (0.30, 0.35, 0.80), "Manager": (0.45, 0.25, 0.70), "Supervisor": (0.45, 0.20, 0.75),
            "Super Admin": (0.75, 0.55, 0.05), "Official": (0.10, 0.45, 0.85)}


def _svip_img(lv):
    return Image(source=A + "svip%d.png" % max(1, min(8, int(lv))), size_hint=(None, None),
                 size=(dp(62), dp(22)), fit_mode="contain")


def _roles_sorted(roles):
    roles = [r for r in roles if r]
    return sorted(set(roles), key=lambda r: ROLE_ORDER.index(r) if r in ROLE_ORDER else 99)


def role_chips(uid, role="", svip=0, family="", roles=None, vip=0, wl=0, cl=0, pretty=0):
    """Badge order: special ID, SVIP, VIP/levels, family, then roles
    (Reseller, BD, Agency, Agent, ... Supervisor, Super Admin)."""
    out = []
    if is_owner_id(uid):
        out.append(chip("ID %s" % uid, (0.85, 0.62, 0.05)))
    elif pretty:
        out.append(chip("ID %s" % uid, (0.85, 0.10, 0.16)))
    if is_owner_id(uid):
        svip, vip = 8, 8
    if svip:
        out.append(_svip_img(svip))
    if vip:
        out.append(vip_badge(vip))
    if wl:
        out.append(lv_chip("w", wl))
    if cl:
        out.append(lv_chip("c", cl))
    if family:
        out.append(family_badge(family))
    if is_owner_id(uid):
        out += [chip("OWNER", (0.80, 0.08, 0.08)), chip("CEO", (0.85, 0.58, 0.05)),
                chip("Official", (0.10, 0.45, 0.85))]
    for r in _roles_sorted([role] + list(roles or [])):
        out.append(chip(r, ROLE_COL.get(r, (0.35, 0.30, 0.65))))
    return out


def chips_row(items, height=dp(22)):
    """Badges wrap onto more lines instead of running off the screen."""
    from kivy.uix.stacklayout import StackLayout
    row = StackLayout(size_hint_y=None, spacing=dp(4), orientation="lr-tb")
    for w in items:
        if w.size_hint_x is not None:
            w.size_hint_x = None
            w.width = max(getattr(w, "width", dp(60)), dp(40))
        w.size_hint_y = None
        w.height = height
        row.add_widget(w)
    row.bind(minimum_height=row.setter("height"))
    row.height = height
    return row


def my_chips(s):
    lv = s.svip()
    items = []
    if is_owner_id(s["uid"]) or s.d.get("pretty_id"):
        items.append(chip("ID %s" % s["uid"], (0.85, 0.10, 0.16)))     # special ID: red like AYOME
    if lv:
        items.append(_svip_img(lv))
    if vip_lv(s) > 0:
        items.append(vip_badge(vip_lv(s)))
    items += [lv_chip("w", wealth_lv(s)), lv_chip("c", charm_lv(s))]
    if s.d.get("family"):
        items.append(family_badge(s.d["family"]))
    if is_owner_id(s["uid"]):
        items += [chip("OWNER", (0.80, 0.08, 0.08)), chip("CEO", (0.85, 0.58, 0.05))]
    seen = {"OWNER", "CEO"} if is_owner_id(s["uid"]) else set()
    for r in _roles_sorted([s.d.get("role", "")] + list(s.d.get("roles", []) or [])):
        if str(r).upper() in seen:           # never show OWNER / CEO (or any role) twice
            continue
        seen.add(str(r).upper())
        items.append(chip(r, ROLE_COL.get(r, (0.35, 0.30, 0.65))))
    return items


# ---------------------------------------------------------------- bottom user card
def user_card(name, uid="", svip=0, room=None, seat=None):
    """First step: a small card at the bottom. Full profile only on the second tap."""
    u = ui()
    s = S()
    uid = str(uid or "")
    me = uid and uid == str(s["uid"])
    mv = ModalView(size_hint=(1, None), height=dp(250), pos_hint={"x": 0, "y": 0},
                   background="", background_color=(0, 0, 0, 0.35))
    box = BoxLayout(orientation="vertical", padding=(dp(16), dp(12)), spacing=dp(8))
    u.round_bg(box, M.C.panel, dp(22))
    top = BoxLayout(size_hint_y=None, height=dp(78), spacing=dp(12))
    av = Image(source=A + (s.d.get("avatar", "avatar.png") if me else "avatar.png"),
               size_hint=(None, None), size=(dp(70), dp(70)), fit_mode="cover")
    try:
        from look4 import make_round
        make_round(av)
    except Exception:
        pass
    top.add_widget(av)
    info = BoxLayout(orientation="vertical", spacing=dp(2))
    info.add_widget(u.Text("[b]%s[/b]" % (name or "User"), 16, wrap=False, shorten=True,
                           size_hint_y=None, height=dp(24)))
    idrow = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
    if svip or is_owner_id(uid):
        # SVIP / owner: gold ID crest + red number with a light sweeping across it
        idl = u.Text("[b][color=f2b51e][i]ID[/i][/color]  [color=e01818]%s[/color][/b]" % (uid or "-"), 15, (1, 1, 1),
                     wrap=False, size_hint_x=None, width=dp(130), outline_width=1, outline_color=(1, 0.78, 0.2, 0.9))
        try:
            from kivy.animation import Animation as _An
            _a = _An(outline_color=(1, 0.95, 0.6, 1), duration=0.6) + _An(outline_color=(1, 0.6, 0.1, 0.5), duration=0.6)
            _a.repeat = True
            _a.start(idl)
        except Exception:
            pass
    else:
        idl = u.Text("ID %s" % (uid or "-"), 12, M.C.sub, wrap=False, size_hint_x=None, width=dp(110))
    idrow.add_widget(idl)
    if uid:
        cp = u.Btn("Copy", M.C.soft, size=10, size_hint=(None, None), width=dp(52), height=dp(22),
                   radius=dp(11))
        cp.bind(on_release=lambda *a: copy_id(uid))
        idrow.add_widget(cp)
    idrow.add_widget(Widget())
    info.add_widget(idrow)
    tags = role_chips(uid, "", svip, "")
    if me:
        tags = my_chips(s)
    chip_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(22))
    first_row = chips_row(tags)
    chip_box.add_widget(first_row)
    first_row.bind(height=lambda w, h: setattr(chip_box, "height", h))
    info.add_widget(chip_box)

    def _fill(r, e):
        # the person's newest VIP / SVIP / levels / family / role from the server
        if not r or not r.get("found") or me:
            return
        try:
            row = chips_row(role_chips(uid, r.get("role", ""), int(r.get("svip", 0) or 0), r.get("fam", ""),
                                       vip=int(r.get("vip", 0) or 0), wl=int(r.get("wl", 0) or 0),
                                       cl=int(r.get("cl", 0) or 0), pretty=r.get("pretty", 0)))
            chip_box.clear_widgets()
            chip_box.add_widget(row)
            row.bind(height=lambda w, h: setattr(chip_box, "height", h))
        except Exception:
            pass
    if uid and uid.isdigit() and not me:
        try:
            M._bg_call(lambda: s._post("/vc/user", {"uid": uid, "me": ""}), _fill)
        except Exception:
            pass
    top.add_widget(info)
    box.add_widget(top)
    acts = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))

    def do_follow(*a):
        on = uid not in s.d.get("following", [])
        M._bg_call(lambda: s.follow(uid, on),
                   lambda r, e: M.toast(("Following" if on else "Unfollowed") if (r and r.get("ok"))
                                        else "Not done - check internet", M.C.mint if r else M.C.red))
        fb.text = "Unfollow" if on else "Follow"

    if not me:
        _lbl = ("Unfollow" if uid in s.d.get("following", []) else
                ("Follow back" if uid in s.d.get("followers_ids", []) else "Follow"))
        fb = u.Btn(_lbl, M.C.two, size=12, height=dp(40))
        fb.bind(on_release=do_follow)
        acts.add_widget(fb)
        if room is not None and seat is not None:
            g = u.Btn("Gift", M.C.main, size=12, height=dp(40))
            g.bind(on_release=lambda *a: (mv.dismiss(), room.open_gifts(seat)))
            acts.add_widget(g)
        if uid:
            m = u.Btn("Message", M.C.soft, size=12, height=dp(40))
            m.bind(on_release=lambda *a: (mv.dismiss(), __import__("chat_tab").open_thread(uid, name)))
            acts.add_widget(m)
    full = u.Btn("Full profile", (0.25, 0.20, 0.45), size=12, height=dp(40))

    def open_full(*a):
        mv.dismiss()
        if me:
            my_profile_page()
            return
        import look2
        look2.open_profile_page(name, uid or None, seat, room)   # big-photo profile like the big apps
        if uid.isdigit():
            try:                                                   # still records my visit on the server
                st = S()
                M._bg_call(lambda: st._post("/vc/user", {"uid": uid, "me": "" if st.hidden() else st["uid"]}), lambda r, e: None)
            except Exception:
                pass
    full.bind(on_release=open_full)
    acts.add_widget(full)
    box.add_widget(acts)
    if room is not None and seat is not None and not me:
        more = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        try:
            if room.can_move_mics() and not room.protected(seat):
                k = u.Btn("Remove from mic", M.C.soft, size=11, height=dp(32))
                k.bind(on_release=lambda *a: (mv.dismiss(), room.remove_from_mic(seat)))
                more.add_widget(k)
        except Exception:
            pass
        r = u.Btn("Report", (0.45, 0.15, 0.20), size=11, height=dp(32))
        r.bind(on_release=lambda *a: (mv.dismiss(), room.report_user(seat)))
        more.add_widget(r)
        box.add_widget(more)
        mv.height = dp(290)
    mv.add_widget(box)

    import time as _t
    opened = [_t.time()]

    def _second_tap(w, t):
        if not box.collide_point(*t.pos):
            return
        # double tap anywhere on the card, the 2nd tap of a fast double tap on the name,
        # or one tap on the picture / name / ID opens the full profile
        if uid and idrow.children and any(c.collide_point(*t.pos) for c in idrow.children if hasattr(c, "bind") and getattr(c, "text", "") == "Copy"):
            return
        if t.is_double_tap or _t.time() - opened[0] < 0.7 or av.collide_point(*t.pos) or info.collide_point(*t.pos):
            open_full()
            return True
    box.bind(on_touch_down=_second_tap)
    mv.open()
    if uid:
        copy_id(uid)


# ---------------------------------------------------------------- my profile page
def _section(title):
    u = ui()
    return u.Text("[b]%s[/b]" % title, 14, size_hint_y=None, height=dp(26))


def preview(pic, kind):
    """Plays the item so you can see it: cars slide in, frames/badges pop and turn."""
    W, H = Window.size
    mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 0.6))
    fl = FloatLayout()
    big = kind in ("car", "entry")
    im = Image(source=A + pic + ".png", size_hint=(None, None),
               size=(W * 0.8, W * 0.5) if big else (W * 0.55, W * 0.55), fit_mode="contain", opacity=0)
    fl.add_widget(im)
    mv.add_widget(fl)
    mv.bind(on_touch_down=lambda *a: mv.dismiss())
    mv.open()
    if big:
        im.pos = (W, H / 2 - im.height / 2)
        a = Animation(opacity=1, x=(W - im.width) / 2, d=0.8, t="out_back") + Animation(d=1.4) + \
            Animation(x=-W, d=0.7, t="in_cubic")
    else:
        im.center = (W / 2, H / 2)
        s0 = im.size
        im.size = (s0[0] * 0.2, s0[1] * 0.2)
        im.center = (W / 2, H / 2)
        a = Animation(opacity=1, size=s0, center=(W / 2, H / 2), d=0.6, t="out_back") + \
            Animation(size=(s0[0] * 1.06, s0[1] * 1.06), center=(W / 2, H / 2), d=0.5) + \
            Animation(size=s0, center=(W / 2, H / 2), d=0.5) + Animation(d=0.6)
    a.bind(on_complete=lambda *x: mv.dismiss())
    a.start(im)


def worn_items(s):
    """(title, name, picture, kind, key) of what I am wearing now."""
    out = []
    try:
        import store5
        lv = s.svip()
        fr = s.d.get("frame", "")
        if fr:
            nm = next((f[1] for f in M.FRAMES if f[0] == fr), fr)
            out.append(("Frame", nm, "frame_" + fr, "frame", "frame_" + fr))
        car = s.d.get("car", "")
        c = next((x for x in store5.CARS if x[0] == car), None)
        if c:
            out.append(("Entry vehicle", c[1], c[2], "car", car))
        elif lv:
            out.append(("Entry vehicle", "SVIP%d car" % lv, "vehicle_%d" % min(lv, 6), "car", ""))
        if lv:
            out.append(("Entry banner", "SVIP%d banner" % lv, "entry_svip%d" % lv, "entry", ""))
        sk = s.d.get("seat_skin", "gold")
        sn = next((x[1] for x in store5.SEATS if x[0] == sk), sk.title() + " seat")
        out.append(("Seat style", sn, "seatskin_%s_on" % sk, "seat", "seat_" + sk))
        wv = s.d.get("mic_wave", "")
        w = next((x for x in store5.WAVES if x[0] == wv), None)
        if w:
            out.append(("Mic wave", w[1], "ring_wave", "wave", wv))
        if lv:
            out.append(("Chat bubble", "SVIP%d bubble" % lv, "bubble_svip%d" % lv, "bubble", ""))
            out.append(("Badge", "SVIP%d" % lv, "svip%d" % lv, "badge", ""))
    except Exception:
        traceback.print_exc()
    return out


def owned_not_worn(s):
    out = []
    try:
        import store5
        worn = {s.d.get("car", ""), "frame_" + s.d.get("frame", ""), "seat_" + s.d.get("seat_skin", ""),
                s.d.get("mic_wave", "")}
        names = {k: (nm, pic, "car") for k, nm, pic, pd in store5.CARS}
        names.update({"frame_" + f[0]: (f[1], "frame_" + f[0], "frame") for f in M.FRAMES})
        names.update({"seat_" + k: (nm, "seatskin_%s_on" % k, "seat") for k, nm, pd in store5.SEATS})
        names.update({k: (nm, "ring_wave", "wave") for k, nm, c, pd in store5.WAVES})
        for key in list(store5.bag().keys()):
            if key in names and store5.owned(key) and key not in worn:
                nm, pic, kind = names[key]
                out.append((nm, pic, kind, key))
        for fid in s.d.get("frames_owned", []):
            key = "frame_" + fid
            if key not in worn and key in names and not any(o[3] == key for o in out):
                nm, pic, kind = names[key]
                out.append((nm, pic, kind, key))
    except Exception:
        traceback.print_exc()
    return out


def days_text(key):
    try:
        import store5
        d = store5.days_left(key) if key else 0
        return ("%d days left" % d) if d else "Forever"
    except Exception:
        return ""


def my_profile_page():
    u = ui()
    s = S()
    mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 1), auto_dismiss=False)
    root = BoxLayout(orientation="vertical")
    u.round_bg(root, M.C.bg, 0)
    head = BoxLayout(size_hint_y=None, height=dp(48), padding=(dp(8), dp(6)), spacing=dp(8))
    bk = u.Btn("<", M.C.soft, size=16, size_hint=(None, None), width=dp(40), height=dp(36))
    bk.bind(on_release=lambda *a: mv.dismiss())
    head.add_widget(bk)
    head.add_widget(u.Text("[b]My profile[/b]", 16))
    ed = u.Btn("Edit", M.C.two, size=12, size_hint=(None, None), width=dp(70), height=dp(34))
    ed.bind(on_release=lambda *a: (mv.dismiss(), M.social.edit_profile()))
    head.add_widget(ed)
    root.add_widget(head)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=(dp(12), dp(4), dp(12), dp(20)))
    col.bind(minimum_height=col.setter("height"))
    # ---- hero header (like the big apps): banner, picture, name, ID, badges
    from kivy.graphics import Color as _Co, Rectangle as _Re, RoundedRectangle as _RR
    hero = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(10), dp(10)), spacing=dp(8))
    hero.bind(minimum_height=lambda w, h: setattr(w, "height", max(h, dp(118 + 30 + 36))))
    with hero.canvas.before:
        _Co(1, 1, 1, 1)
        _bg = _RR(source=A + "banner_1.png", radius=[dp(18)])
        _Co(0.10, 0.04, 0.18, 0.72)          # darker so the text and badges read clearly
        _sh = _RR(radius=[dp(18)])

    def _lay(*a):
        _bg.pos = _sh.pos = hero.pos
        _bg.size = _sh.size = hero.size
    hero.bind(pos=_lay, size=_lay)
    owner = is_owner_id(s["uid"])
    special = owner or bool(s.d.get("pretty_id"))
    top = BoxLayout(size_hint_y=None, height=dp(118), spacing=dp(8))
    avbox = FloatLayout(size_hint=(None, None), size=(dp(118), dp(118)))   # room for frame wings
    av = M.social.avatar_widget(dp(92), s)
    av.size_hint = (None, None)
    av.pos_hint = {"center_x": 0.5, "center_y": 0.5}
    avbox.add_widget(av)
    top.add_widget(avbox)
    inf = BoxLayout(orientation="vertical", spacing=dp(4), padding=(0, dp(14)))
    flag = s.d.get("country", "")
    nm = M.owner_name_markup(26) if owner else "[b]%s[/b]" % s["name"]
    inf.add_widget(u.Text("%s  [size=12sp]%s[/size]" % (nm, flag), 19, wrap=False, shorten=True,
                          size_hint_y=None, height=dp(38)))
    idr = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(6))
    if special:          # one red glowing ID only (no second plain ID)
        idr.add_widget(chip("ID %s" % s["uid"], (0.85, 0.10, 0.16)))
    else:
        idr.add_widget(u.Text("[b]ID %s[/b]" % s["uid"], 13, GOLD, wrap=False, size_hint_x=None, width=dp(92)))
    cp = u.Btn("Copy", (1, 1, 1, 0.18), size=10, size_hint=(None, None), width=dp(50), height=dp(22), radius=dp(11))
    cp.bind(on_release=lambda *a: copy_id(s["uid"]))
    idr.add_widget(cp)
    idr.add_widget(Widget())
    inf.add_widget(idr)
    top.add_widget(inf)
    hero.add_widget(top)
    # badges on their own full-width rows under the picture (never over the banner text)
    chips = [w for w in my_chips(s) if not (special and isinstance(getattr(w, "text", None), str)
                                           and str(w.text).replace("[b]", "").startswith("ID "))]
    # one row that slides sideways: badges can never grow over the picture or the banner text
    from kivy.uix.scrollview import ScrollView as _SV
    _bsv = _SV(do_scroll_y=False, size_hint_y=None, height=dp(30), bar_width=0)
    _brow = BoxLayout(size_hint=(None, None), height=dp(28), spacing=dp(5))
    _brow.bind(minimum_width=_brow.setter("width"))
    for _w in chips:
        _w.size_hint = (None, None)
        _w.height = dp(26)
        if not getattr(_w, "width", 0) or _w.width < dp(40):
            _w.width = dp(60)
        _brow.add_widget(_w)
    _bsv.add_widget(_brow)
    hero.add_widget(_bsv)
    try:
        import art
        if vip_lv(s) > 0 or s.svip() >= 5 or owner:      # nameplate only once you have VIP / SVIP5+
            npb = FloatLayout(size_hint_y=None, height=dp(56))
            np_ = art.Art(art.nameplate_for(vip_lv(s), s.svip(), owner), size_hint=(None, None), size=(dp(170), dp(56)),
                          pos_hint={"center_x": 0.5, "center_y": 0.5})
            npb.add_widget(np_)
            # the name sits inside the plate so it is never empty
            npb.add_widget(u.Text(M.owner_name_markup(15) if owner else "[b]%s[/b]" % s["name"], 13, GOLD,
                                  halign="center", wrap=False, shorten=True, size_hint=(None, None), size=(dp(110), dp(24)),
                                  pos_hint={"center_x": 0.5, "center_y": 0.5}))
            hero.add_widget(npb)
    except Exception:
        traceback.print_exc()
    col.add_widget(hero)
    # ---- counts
    stats = BoxLayout(size_hint_y=None, height=dp(58))
    fol = len(s.d.get("following", []))
    fans = int(s.d.get("fans", 0) or len(s.d.get("followers_ids", [])))
    friends = len(set(s.d.get("following", [])) & set(s.d.get("followers_ids", [])))
    visits = int(s.d.get("visitors_count", 0) or 0)
    for v, k in ((fol, "Follow"), (fans, "Fans"), (friends, "Friends"), (visits, "Visitors")):
        c_ = Tap(orientation="vertical")
        c_.add_widget(u.Text("[b]%s[/b]" % u.fmt(v), 20, halign="center", size_hint_y=None, height=dp(30)))
        c_.add_widget(u.Text(k, 11, M.C.sub, halign="center", size_hint_y=None, height=dp(18)))
        if k == "Visitors":
            c_.bind(on_release=lambda *a: (mv.dismiss(), visitors_page()) if "visitors_page" in globals() else None)
        stats.add_widget(c_)
    col.add_widget(stats)
    # ---- Balance + SVIP cards
    cards = BoxLayout(size_hint_y=None, height=dp(84), spacing=dp(10))
    for title, val, c1, page in (("Balance", u.fmt(s["coins"]), (0.20, 0.26, 0.42, 1), "wallet"),
                                 ("SVIP", ("SVIP%d" % s.svip()) if s.svip() else "GO", (0.55, 0.10, 0.16, 1), "svip")):
        t = Tap(orientation="vertical", padding=(dp(14), dp(10)))
        u.round_bg(t, c1, dp(16))
        t.add_widget(u.Text("[b][i]%s[/i][/b]" % title, 20, GOLD, size_hint_y=None, height=dp(30)))
        t.add_widget(u.Text("[b]%s  >[/b]" % val, 13, (1, 1, 1, 0.92), size_hint_y=None, height=dp(22)))
        t.bind(on_release=lambda *a, page=page: (mv.dismiss(), M.app().open_named(page)))
        cards.add_widget(t)
    col.add_widget(cards)
    # ---- simple menu list
    menu = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(6), dp(4)))
    menu.bind(minimum_height=menu.setter("height"))
    u.round_bg(menu, M.C.card, dp(16))
    rows = [("Store", lambda: M.app().open_named("store")),
            ("My bag", lambda: M.app().open_named("bag")),
            ("Family", lambda: M.app().open_named("family")),
            ("Level", lambda: M.app().open_named("levels")),
            ("Daily tasks", lambda: M.app().open_named("tasks")),
            ("Edit profile", lambda: M.social.edit_profile()),
            ("Settings", lambda: M.app().open_named("settings"))]
    if str(s["uid"]) == "143":
        rows.insert(0, ("Owner Panel", lambda: M.app().open_named("owner")))
    for label, fn in rows:
        r = Tap(size_hint_y=None, height=dp(50), padding=(dp(12), 0))
        r.add_widget(u.Text(label, 16, wrap=False, halign="left"))
        r.add_widget(u.Text(">", 16, M.C.sub, halign="right", size_hint_x=None, width=dp(24)))
        r.bind(on_release=lambda *a, fn=fn: (mv.dismiss(), fn()))
        menu.add_widget(r)
    col.add_widget(menu)
    col.add_widget(_section("My dress"))
    # worn now
    g = GridLayout(cols=3, spacing=dp(8), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    for title, nm, pic, kind, key in worn_items(s):
        t = Tap(orientation="vertical", size_hint_y=None, height=dp(124), padding=dp(6), spacing=dp(2))
        u.round_bg(t, M.C.card, dp(14))
        t.add_widget(u.Text(title, 10, M.C.sub, halign="center", wrap=False, size_hint_y=None, height=dp(14)))
        t.add_widget(Image(source=A + pic + ".png", fit_mode="contain"))
        t.add_widget(u.Text("[b]%s[/b]" % nm, 10, halign="center", wrap=False, shorten=True,
                            size_hint_y=None, height=dp(14)))
        t.add_widget(u.Text(days_text(key), 9, GOLD, halign="center", wrap=False, size_hint_y=None, height=dp(12)))
        t.bind(on_release=lambda *x, pic=pic, kind=kind: preview(pic, kind))
        g.add_widget(t)
    col.add_widget(g)
    col.add_widget(u.Text("Tap any item to see it play.", 10, M.C.sub, size_hint_y=None, height=dp(16)))
    # owned, not worn
    rest = owned_not_worn(s)
    col.add_widget(_section("In my bag (not worn)"))
    if not rest:
        col.add_widget(u.Text("Nothing else yet - visit the Store.", 12, M.C.sub, size_hint_y=None, height=dp(22)))
    for nm, pic, kind, key in rest:
        r = BoxLayout(size_hint_y=None, height=dp(60), padding=(dp(10), dp(6)), spacing=dp(10))
        u.round_bg(r, M.C.card, dp(14))
        imt = Tap(size_hint_x=None, width=dp(50))
        imt.add_widget(Image(source=A + pic + ".png"))
        imt.bind(on_release=lambda *x, pic=pic, kind=kind: preview(pic, kind))
        r.add_widget(imt)
        r.add_widget(u.Text("[b]%s[/b]\n[size=10sp]%s[/size]" % (nm, days_text(key)), 12))
        b = u.Btn("Lagao", M.C.main, size=12, size_hint=(None, None), width=dp(76), height=dp(36))

        def wear(*a, key=key, kind=kind):
            import store5
            store5.equip(key, kind)
            mv.dismiss()
            M.toast("Equipped", M.C.mint)
            Clock.schedule_once(lambda dt: my_profile_page(), 0.2)
        b.bind(on_release=wear)
        r.add_widget(b)
        col.add_widget(r)
    # visitors
    col.add_widget(_section("Visitors"))
    vl = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    vl.bind(minimum_height=vl.setter("height"))
    col.add_widget(vl)
    fill_visitors(vl, limit=5, more=True)
    sv = ScrollView(do_scroll_x=False, bar_width=0)
    sv.add_widget(col)
    root.add_widget(sv)
    mv.add_widget(root)
    mv.open()


# ---------------------------------------------------------------- visitors
def ago(t):
    d = max(0, time.time() - t / 1000.0)
    if d < 60:
        return "just now"
    if d < 3600:
        return "%d min ago" % (d // 60)
    if d < 86400:
        return "%d h ago" % (d // 3600)
    return "%d days ago" % (d // 86400)


def when(t):
    try:
        return time.strftime("%d %b, %I:%M %p", time.localtime(t / 1000.0))
    except Exception:
        return ""


def load_visitors(done, mark=False):
    s = S()
    M._bg_call(lambda: s._post("/vc/visitors", {"uid": s["uid"], "mark_seen": mark}),
               lambda r, e: done(r if (r and not e and isinstance(r, dict)) else None))


def visitor_row(v):
    u = ui()
    r = Tap(size_hint_y=None, height=dp(56), padding=(dp(8), dp(4)), spacing=dp(10))
    u.round_bg(r, M.C.card, dp(14))
    im = Image(source=A + "avatar.png", size_hint_x=None, width=dp(42))
    r.add_widget(im)
    nm = v.get("name") or "User"
    sv = int(v.get("svip", 0) or 0)
    r.add_widget(u.Text("[b]%s[/b]%s\n[size=10sp]ID %s[/size]" % (nm, ("  [color=ffd36a]SVIP%d[/color]" % sv) if sv else "",
                                                                v.get("id", "")), 12))
    r.add_widget(u.Text("%s\n[size=10sp][color=ffd36a]%s[/color][/size]" % (when(v.get("t", 0)), ago(v.get("t", 0))),
                        10, M.C.sub, halign="right", size_hint_x=None, width=dp(118)))
    r.bind(on_release=lambda *x, v=v: user_card(nm, v.get("id", ""), sv))
    return r


def fill_visitors(box, limit=100, more=False):
    u = ui()
    box.clear_widgets()
    box.add_widget(u.Text("Loading...", 12, M.C.sub, size_hint_y=None, height=dp(22)))

    def done(r):
        box.clear_widgets()
        vs = (r or {}).get("visitors") or []
        if r is None:
            box.add_widget(u.Text("Server not reachable (the new server code may not be deployed yet).",
                                  11, M.C.sub, size_hint_y=None, height=dp(30)))
            return
        if not vs:
            box.add_widget(u.Text("No visitors yet.", 12, M.C.sub, size_hint_y=None, height=dp(22)))
        for v in vs[:limit]:
            box.add_widget(visitor_row(v))
        if more and len(vs) > limit:
            b = u.Btn("See all %d" % len(vs), M.C.soft, size=12, height=dp(38))
            b.bind(on_release=lambda *a: visitors_page())
            box.add_widget(b)
    load_visitors(done)


def visitors_page():
    mv, box = M.sheet("Visitors", 0.85)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    box.add_widget(M.scroll(lst))
    mv.open()
    fill_visitors(lst)
    load_visitors(lambda r: None, mark=True)       # opening the list = seen


# ---------------------------------------------------------------- Me tab
INK = (0.14, 0.10, 0.20)          # dark text on the light Me page
INK2 = (0.45, 0.40, 0.52)


class MeTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        u = ui()
        a = M.app()
        s = a.store
        INK = (1, 1, 1)                        # dark glowing page now (like Second's Me, VIBE's own violet colours)
        INK2 = (0.80, 0.74, 0.95)
        # light lavender page (like AYOME, a little different colour than Second's warm orange) - never dark
        from kivy.graphics import Rectangle
        from kivy.graphics import Color as _Cw, Ellipse as _El
        with self.canvas.before:
            _Cw(0.10, 0.05, 0.22, 1)               # deep violet
            self._bgr = Rectangle(pos=self.pos, size=self.size)
            _Cw(0.45, 0.15, 0.70, 0.35)            # soft glows
            self._g1 = _El()
            _Cw(0.95, 0.35, 0.65, 0.18)
            self._g2 = _El()
            _Cw(1, 1, 1, 1)

        def _lay(*x):
            self._bgr.pos, self._bgr.size = self.pos, self.size
            self._g1.pos = (self.x - self.width * 0.3, self.top - self.height * 0.45)
            self._g1.size = (self.width * 1.1, self.height * 0.5)
            self._g2.pos = (self.right - self.width * 0.6, self.y + self.height * 0.2)
            self._g2.size = (self.width * 0.9, self.height * 0.45)
        self.bind(pos=_lay, size=_lay)
        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                        padding=(dp(12), dp(6), dp(12), dp(90)))
        col.bind(minimum_height=col.setter("height"))
        # header
        hd = BoxLayout(size_hint_y=None, height=dp(150), spacing=dp(10), padding=(dp(2), dp(4)))
        av = M.social.avatar_widget(dp(140), s)
        avt = Tap(size_hint=(None, None), size=(dp(144), dp(144)))
        avt.add_widget(av)
        avt.bind(on_release=lambda *x: my_profile_page())
        hd.add_widget(avt)
        inf = BoxLayout(orientation="vertical", spacing=dp(3), padding=(0, dp(8)))
        nr = BoxLayout(size_hint_y=None, height=dp(38))
        if s.d.get("owner_ok") or str(s["uid"]) == "143":
            nr.add_widget(u.Text(M.owner_name_markup(34), 28, INK, wrap=False, shorten=True))   # big bold stylish SHUT UP
        else:
            nr.add_widget(u.Text("[b]%s[/b]" % s["name"], 24, INK, wrap=False, shorten=True))
        go = u.Btn(">", (1, 1, 1, 0.08), size=15, size_hint=(None, None), width=dp(30), height=dp(26), radius=dp(13))
        go.bind(on_release=lambda *x: my_profile_page())
        nr.add_widget(go)
        inf.add_widget(nr)
        idr = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
        special = str(s["uid"]) == "143" or bool(s.d.get("pretty_id"))
        if special:
            # special ID (owner / bought): red glowing pill like AYOME, breathing light
            idl = u.Text("[b]  ID %s  [/b]" % s["uid"], 15, (1, 1, 1), wrap=False, size_hint_x=None, width=dp(120))
            u.round_bg(idl, (0.85, 0.12, 0.18), dp(11), line=(1, 0.75, 0.55, 1))
            try:
                from kivy.animation import Animation as _An
                _a = _An(opacity=0.75, d=0.8) + _An(opacity=1, d=0.8)
                _a.repeat = True
                _a.start(idl)
            except Exception:
                pass
        else:
            idl = u.Text("[b]ID %s[/b]" % s["uid"], 15, INK, wrap=False, size_hint_x=None, width=dp(110))
        idr.add_widget(idl)
        cp = u.Btn("Copy", (1, 1, 1, 0.10), size=10, size_hint=(None, None), width=dp(46), height=dp(20), radius=dp(10))
        cp.bind(on_release=lambda *x: copy_id(s["uid"]))
        idr.add_widget(cp)
        idr.add_widget(Widget())
        inf.add_widget(idr)
        inf.add_widget(chips_row(my_chips(s)))
        hd.add_widget(inf)
        col.add_widget(hd)
        # stats
        st = BoxLayout(size_hint_y=None, height=dp(52))
        self.cnt = {}
        for key, lbl in (("friends", "Friends"), ("following", "Following"), ("followers", "Followers"),
                         ("visitors", "Visitors")):
            b = FloatLayout()
            inner = Tap(orientation="vertical", pos_hint={"x": 0, "y": 0})
            v = u.Text("[b]%s[/b]" % (len(s.d.get("following", [])) if key == "following" else "0"), 20, INK,
                       halign="center", wrap=False)
            inner.add_widget(v)
            inner.add_widget(u.Text(lbl, 13, INK2, halign="center", wrap=False))
            b.add_widget(inner)
            self.cnt[key] = v
            if key == "visitors":
                self.new_badge = u.Text("", 9, (1, 1, 1), halign="center", wrap=False, size_hint=(None, None),
                                        pos_hint={"right": 0.95, "top": 1.05})
                self.new_badge.size = (dp(28), dp(16))
                self.new_badge.opacity = 0
                u.round_bg(self.new_badge, (0.95, 0.25, 0.35), dp(8))
                b.add_widget(self.new_badge)
            inner.bind(on_release=lambda *x, key=key: (
                visitors_page() if key == "visitors" else M.social.my_profile_lists(key)))
            st.add_widget(b)
        col.add_widget(st)

        def got(r):
            if not r:
                return
            for k in ("following", "followers", "visitors"):
                if k in r:
                    self.cnt[k].text = "[b]%s[/b]" % u.fmt(r[k])
        M.social.my_counts(got)

        def got_v(r):
            n = (r or {}).get("new", 0)
            if n:
                self.new_badge.text = "+%d" % n
                self.new_badge.opacity = 1
        load_visitors(got_v)
        # big SVIP card (gold edge) with Enter, then a 4-icon panel - like Second's Me, VIBE colours
        lv = s.svip()
        sv = Tap(size_hint_y=None, height=dp(112), padding=(dp(16), dp(10)), spacing=dp(8))
        u.round_bg(sv, (0.30, 0.10, 0.42, 0.95), dp(22), line=(0.98, 0.80, 0.40, 1))
        stt = BoxLayout(orientation="vertical", spacing=dp(2))
        stt.add_widget(u.Text("[b]%s[/b]" % (("SVIP%d" % lv) if lv else "SVIP"), 34, GOLD, wrap=False))
        stt.add_widget(u.Text(("SVIP%d active" % lv) if lv else "Frames, entry, bubble, mic wave", 13, INK2, wrap=False))
        en = u.Text("[b]Enter  >[/b]", 14, GOLD, halign="center", wrap=False, size_hint=(None, None), size=(dp(96), dp(28)))
        u.round_bg(en, (0, 0, 0, 0.25), dp(14), line=(0.98, 0.80, 0.40, 1))
        stt.add_widget(en)
        sv.add_widget(stt)
        sv.add_widget(Image(source=A + "svip%d.png" % max(1, min(8, lv or 1)), size_hint_x=None, width=dp(140),
                            fit_mode="contain"))
        sv.bind(on_release=lambda *x: a.open_named("svip"))
        col.add_widget(sv)
        qp = BoxLayout(size_hint_y=None, height=dp(86), padding=(dp(6), dp(8)))
        u.round_bg(qp, (1, 1, 1, 0.08), dp(20), line=(0.75, 0.55, 1, 0.6))
        for ic, nm, fn in (("coin", "Wallet", lambda: a.open_named("wallet")),
                           ("li_medal", "Badges", lambda: M.social.open_rewards("badges")),
                           ("li_store", "Store", lambda: a.open_named("store")),
                           ("li_dress", "VIP", lambda: a.open_named("svip"))):
            q = Tap(orientation="vertical", spacing=dp(4))
            q.add_widget(Image(source=A + ic + ".png", fit_mode="contain"))
            q.add_widget(u.Text(nm, 13, INK, halign="center", wrap=False, size_hint_y=None, height=dp(20)))
            q.bind(on_release=lambda *x, fn=fn: fn())
            qp.add_widget(q)
        col.add_widget(qp)
        bal = None
        # clean list
        lst = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(6), dp(4)))
        u.round_bg(lst, (1, 1, 1, 0.07), dp(18), line=(0.75, 0.55, 1, 0.35))
        # same order as AYOME
        rows = [("li_bd", "BD center", lambda: a.open_named("staff") if s.d.get("role", "") else M.toast("Ask the official team on WhatsApp (Feedback & Help) to join as BD / Agency / Host")),
                ("li_invite", "Invite friends", lambda: invite_friends(s)),
                ("li_theme", "Upload room theme", lambda: a.open_named("custom")),
                ("li_medal", "Medal gallery", lambda: M.social.open_rewards("badges")),
                ("li_store", "Store", lambda: a.open_named("store")),
                ("li_dress", "My dress", lambda: my_profile_page()),
                ("li_family", "Family", lambda: a.open_named("family")),
                ("li_level", "Level", lambda: a.open_named("levels")),
                ("li_feedback", "Feedback & Help", lambda: feedback()),
                ("li_settings", "Settings", lambda: a.open_named("settings")),
                ("li_bag", "Bag", lambda: a.open_named("bag")),
                ("li_rewards", "Rewards", lambda: __import__("room_rewards").open_buy_page()),
                ("li_tasks", "Tasks & Daily reward", lambda: M.social.open_rewards("missions")),
                ("li_ranking", "Ranking", lambda: M.social.open_rewards("leaderboard")),
                ("li_search", "Find people", lambda: M.social.search_user()),
                ("li_login", "Login / link account", lambda: __import__("login").login_sheet(force=True)),
                ("li_logout", "Log out", lambda: __import__("login").logout())]
        if s.d.get("owner_ok") or s.d.get("admin_pass"):
            rows.insert(0, ("li_bd", "Owner Panel", lambda: a.open_named("owner")))
        elif s.d.get("role", "") in ("Super Admin", "Manager", "Admin", "CS", "Reseller"):
            rows.append(("ic_admin", "Staff Panel", lambda: a.open_named("staff")))
        for pic, title, fn in rows:
            r = Tap(size_hint_y=None, height=dp(54), padding=(dp(16), dp(4)), spacing=dp(14))
            r.add_widget(Image(source=A + pic + ".png", size_hint_x=None, width=dp(28), fit_mode="contain"))
            tl = u.Text(title, 17, (1, 1, 1), wrap=False, halign="left")
            tl.bind(size=lambda w, *x: setattr(w, "text_size", w.size))   # keep the name on the left, next to its icon
            r.add_widget(tl)
            if title == "Level":
                r.add_widget(lv_chip("w", wealth_lv(s)))
                r.add_widget(lv_chip("c", charm_lv(s)))
            r.add_widget(u.Text(">", 17, INK, halign="right", wrap=False, size_hint_x=None, width=dp(20)))
            r.bind(on_release=lambda *x, fn=fn: fn())
            lst.add_widget(r)
        lst.height = dp(58) * len(rows) + dp(8)
        col.add_widget(lst)
        if not (s.d.get("owner_ok") or s.d.get("admin_pass")):
            ob = u.Btn("Owner login", (1, 1, 1, 0.06), M.C.sub, size=10, height=dp(28))
            ob.bind(on_release=lambda *x: a.open_named("owner"))
            col.add_widget(ob)
        col.add_widget(u.Text("VIBE WORLD - game rewards are free coins / XP with no cash value.", 10,
                              M.C.sub, halign="center", size_hint_y=None, height=dp(24)))
        sc = ScrollView(do_scroll_x=False, bar_width=0)
        sc.add_widget(col)
        self.add_widget(sc)


def invite_friends(s):
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy("Join me on VIBE WORLD! My ID: %s - download: https://github.com/hness028-blip/Voice-chat-app/releases/latest" % s["uid"])
        M.toast("Invite text copied - paste it to your friends", M.C.mint)
    except Exception:
        M.toast("My ID: %s" % s["uid"])


def feedback():
    """Official WhatsApp numbers (owner sets them in the Owner Panel); tap = open WhatsApp."""
    s = S()
    nums = [x for x in (s.admin.get("contacts") or []) if "|" in x]
    import re as _re0
    if not any(_re0.sub(r"[^0-9]", "", x).endswith("2269712554") for x in nums):
        nums.insert(0, "Official | +1 226 971 2554")     # the owner's own number is always the main one
    if nums:
        u = ui()
        mv, box = M.sheet("Feedback & Help", 0.6)
        box.add_widget(u.Text("Talk to the official team on WhatsApp. Buy gold only from these numbers.", 13,
                              M.C.sub, size_hint_y=None, height=dp(40)))
        for i, x in enumerate(nums):
            nm, num = [p.strip() for p in x.split("|", 1)]
            b = u.Btn("%s%s   %s" % ("[MAIN] " if i == 0 else "", nm, num), (0.15, 0.75, 0.40), size=15, height=dp(50))

            def go(*a, num=num):
                import re as _re
                import webbrowser
                try:
                    webbrowser.open("https://wa.me/" + _re.sub(r"[^0-9]", "", num))
                except Exception:
                    M.toast("WhatsApp: " + num)
            b.bind(on_release=go)
            box.add_widget(b)
        mv.open()
        return
    try:
        import room_ui
        room_ui.open_inbox(None, OWNER_ID)
    except Exception:
        M.toast("Send a message to ID 143 from Chat")


# ---------------------------------------------------------------- room themes picker
def themes_picker(room):
    import room_ui
    u = ui()
    s = S()
    mv, box = M.sheet("Room theme", 0.8)
    box.add_widget(u.Text("[b]Background[/b]", 13, size_hint_y=None, height=dp(20)))
    g = GridLayout(cols=3, spacing=dp(8), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    for wp in room_ui.WALLPAPERS:
        t = Tap(size_hint_y=None, height=dp(130), padding=dp(3))
        u.round_bg(t, GOLD if s.d.get("wallpaper") == wp else (1, 1, 1, 0.08), dp(12))
        t.add_widget(Image(source=A + wp, fit_mode="cover"))

        def pick(*x, wp=wp):
            s.d["wallpaper"] = wp
            s.save()
            room_ui.apply_wallpaper(room)
            mv.dismiss()
            M.toast("Room theme changed", M.C.mint)
        t.bind(on_release=pick)
        g.add_widget(t)
    box.add_widget(u.Text("[b]App colours[/b]", 13, size_hint_y=None, height=dp(20)))
    th = GridLayout(cols=3, spacing=dp(8), size_hint_y=None)
    th.bind(minimum_height=th.setter("height"))
    for nm in list(M.THEMES.keys()):
        b = u.Btn(nm, M.THEMES[nm]["main"], size=11, height=dp(40))

        def setc(*x, nm=nm):
            s["theme"] = nm
            M.C.apply(nm)
            mv.dismiss()
            room.build()
            M.toast("Theme: %s" % nm, M.C.mint)
        b.bind(on_release=setc)
        th.add_widget(b)
    inner = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    inner.bind(minimum_height=inner.setter("height"))
    inner.add_widget(th)
    inner.add_widget(u.Text("[b]Backgrounds[/b]", 13, size_hint_y=None, height=dp(20)))
    inner.add_widget(g)
    sv = ScrollView(do_scroll_x=False, bar_width=0)
    sv.add_widget(inner)
    box.add_widget(sv)
    mv.open()


# ---------------------------------------------------------------- install
def install(main):
    global M
    M = main
    main.MeTab = MeTab
    main.look5 = __import__(__name__)
    RS = main.RoomScreen

    # seat tap -> small card first
    def open_profile(self, seat):
        uid = str(getattr(seat, "uid", "") or "")
        sv = 0
        try:
            sv = int(getattr(seat, "svip_lv", 0) or getattr(seat, "lv", 0) or 0)
        except Exception:
            pass
        user_card(seat.user, uid, sv, self, seat)
    RS.open_profile = open_profile

    # seats remember the SVIP level; the owner's seat shows OWNER
    try:
        Seat = main.Seat
        old_set = Seat.set_user

        def set_user(self, user, svip=0, me=False, *a, **kw):
            old_set(self, user, svip, me, *a, **kw)
            self.svip_lv = svip
            try:
                if user and (user == "ShutUp" or (me and S().d.get("owner_ok"))):
                    self.name.text = "[color=ff5050][b]OWNER[/b][/color] [b]%s[/b]" % user
            except Exception:
                pass
        Seat.set_user = set_user
    except Exception:
        traceback.print_exc()

    # chat lines: the owner's name carries OWNER + CEO
    try:
        old_nm = main.name_markup

        def name_markup(name, store):
            out = old_nm(name, store)
            try:
                if store.d.get("owner_ok") and name == store["name"]:
                    out = "[color=ff4b4b]OWNER[/color] [color=ffb020]CEO[/color] " + out
            except Exception:
                pass
            return out
        main.name_markup = name_markup
    except Exception:
        traceback.print_exc()

    # every entry also writes a chat line with my badges
    old_open = RS.open_room

    def open_room(self, *a, **kw):
        old_open(self, *a, **kw)
        try:
            s = S()
            tags = []
            if is_owner_id(s["uid"]):
                tags.append("[color=ff4b4b][b]OWNER[/b][/color] [color=ffb020][b]CEO[/b][/color]")
            if s.svip():
                tags.append("[color=ffd36a][b]SVIP%d[/b][/color]" % s.svip())
            tags.append("[color=b9a6ff]Lv.%d[/color]" % wealth_lv(s))
            self.add_line("%s [b]%s[/b] entered the room" % (" ".join(tags), s["name"]))
            enter_slide(self, s["name"], wealth_lv(s), s.svip(), is_owner_id(s["uid"]), "entered")
        except Exception:
            traceback.print_exc()
    RS.open_room = open_room

    # leaving: a chat line + a small slide so everyone sees who left
    old_leave_mic = RS.leave_mic

    def leave_mic(self, *a, **kw):
        old_leave_mic(self, *a, **kw)
    RS.leave_mic = leave_mic

    # Room:ID tap -> copied
    try:
        import look2
        old_header = look2.room_header

        def room_header(room):
            w = old_header(room)
            try:
                for ch in w.walk():
                    if hasattr(ch, "text") and str(ch.text).startswith("Room:"):
                        def tap(lbl, t, room=room):
                            if lbl.collide_point(*t.pos):
                                copy_id(room.rid, "Room ID")
                                return True
                            return False
                        ch.bind(on_touch_down=tap)
                        break
            except Exception:
                traceback.print_exc()
            return w
        look2.room_header = room_header
    except Exception:
        traceback.print_exc()

    # room menu: theme -> full picker (backgrounds + app colours)
    try:
        import room_ui
        room_ui.room_theme = themes_picker
        room_ui.next_wallpaper = themes_picker
    except Exception:
        traceback.print_exc()

    # owner: if a password is saved but the claim never stuck, try again quietly
    def retry(dt):
        try:
            s = S()
            if s.d.get("admin_pass") and not s.d.get("owner_ok"):
                main.claim_owner()
        except Exception:
            traceback.print_exc()
    Clock.schedule_once(retry, 4)



# ---------------------------------------------------------------- entry / exit slide
def slide_tier(lv, svip=0, owner=False):
    """Bigger, shinier slide as the level goes up: (height dp, colours, border, glow)."""
    if owner:
        return 54, ((0.85, 0.10, 0.12, 0.95), (0.45, 0.02, 0.05, 0.95)), (1.0, 0.82, 0.30, 1), True
    t = max((lv - 20) // 10 + 1, svip)
    tiers = [
        (34, ((0.25, 0.30, 0.45, 0.85), (0.12, 0.14, 0.24, 0.85)), (0.7, 0.75, 0.9, 1), False),
        (38, ((0.20, 0.45, 0.80, 0.90), (0.08, 0.20, 0.45, 0.90)), (0.6, 0.85, 1.0, 1), False),
        (42, ((0.45, 0.25, 0.80, 0.92), (0.20, 0.08, 0.45, 0.92)), (0.85, 0.70, 1.0, 1), True),
        (46, ((0.80, 0.30, 0.55, 0.94), (0.40, 0.08, 0.25, 0.94)), (1.0, 0.75, 0.85, 1), True),
        (50, ((0.90, 0.60, 0.10, 0.95), (0.50, 0.25, 0.02, 0.95)), (1.0, 0.90, 0.50, 1), True),
    ]
    return tiers[min(len(tiers) - 1, t // 2)]


def enter_slide(room, name, lv, svip=0, owner=False, what="entered"):
    """A banner slides in from the right under the header: who entered / left the room.
    Only from level 20 up (and always for the owner); higher level = bigger, shinier slide."""
    if not owner and lv < 20:
        return
    try:
        from kivy.graphics import Color, RoundedRectangle, Line
        u = ui()
        h, cols, border, glow = slide_tier(lv, svip, owner)
        H = dp(h)
        W = Window.width
        bar = BoxLayout(size_hint=(None, None), size=(W * 0.86, H), padding=(dp(10), 0), spacing=dp(6))
        with bar.canvas.before:
            if glow:
                Color(border[0], border[1], border[2], 0.35)
                g = RoundedRectangle(radius=[H / 2])
            Color(*cols[0])
            r1 = RoundedRectangle(radius=[H / 2])
            Color(*cols[1])
            r2 = RoundedRectangle(radius=[H / 2])
            Color(*border)
            ln = Line(width=dp(1.4))

        def lay(*a):
            if glow:
                g.pos = (bar.x - dp(4), bar.y - dp(4))
                g.size = (bar.width + dp(8), bar.height + dp(8))
            r1.pos, r1.size = bar.pos, bar.size
            r2.pos, r2.size = bar.pos, (bar.width, bar.height / 2)
            ln.rounded_rectangle = (bar.x, bar.y, bar.width, bar.height, H / 2)
        bar.bind(pos=lay, size=lay)
        tag = "[color=ff6b6b]OWNER[/color] " if owner else ""
        tag += ("[color=ffd36a]SVIP%d[/color] " % svip) if svip else ""
        tag += "[color=d8c8ff]Lv.%d[/color]" % lv
        bar.add_widget(u.Text("%s  [b]%s[/b]  %s the room" % (tag, name, what), 12 + min(4, h // 12 - 2),
                              (1, 1, 1), wrap=False, shorten=True))
        fx = getattr(room, "fx", None) or room
        y = Window.height * 0.62
        bar.pos = (W, y)
        fx.add_widget(bar)
        an = (Animation(x=W * 0.07, d=0.45, t="out_cubic") + Animation(d=2.2) +
              Animation(x=-W, d=0.45, t="in_cubic"))
        an.bind(on_complete=lambda *a: bar.parent and bar.parent.remove_widget(bar))
        an.start(bar)
    except Exception:
        traceback.print_exc()

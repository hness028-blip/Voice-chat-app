# VIBE WORLD profile + social:
#   - Edit profile: picture from the phone gallery (or built-in pictures), name, bio,
#     gender, country, profile cover
#   - Search a user by ID -> their profile with Follow / Following / Follow back and Message
#   - Followers / Following / Friends (= follow each other) / Visitors
#   - new Me tab (glass cards, frame + wings, counts, XP level, menu grid)
import os
import time
import traceback

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from ui import Bar, Btn, C, Text, Tile, fmt, rgba, round_bg

M = None
A = "assets/"
PINK = (1.00, 0.36, 0.70)
COVERS = ["vibe_bg.jpg", "bg_vibe_stage.jpg", "bg_space.jpg", "room_moon2.jpg", "bg_stage.jpg",
          "bg_galaxy.jpg", "bg_aurora.jpg", "bg_sunset.jpg"]


def store():
    return M.app().store


def post(path, payload):
    return store()._post(path, payload)


def bg(fn, done):
    M._bg_call(fn, done)


# ------------------------------------------------------------------ avatar helpers
def avatar_src(s=None):
    import os
    s = s or store()
    av = s.d.get("avatar", "avatar.png") or "avatar.png"
    if os.path.isabs(av):
        return av if os.path.exists(av) else A + "avatar.png"
    return A + av


_HOLES = None


def frame_hole(fid):
    """(dx, dy, diameter) of the photo opening of frame_<fid>.png, as parts of its size,
    measured from the picture itself (assets/frame_holes.json). None = no opening."""
    global _HOLES
    if _HOLES is None:
        try:
            import json as _j
            with open(A + "frame_holes.json") as f:
                _HOLES = _j.load(f)
        except Exception:
            _HOLES = {}
    return _HOLES.get(fid)


def share_dp(bmp):
    """Send a small copy of my picture to the server so everyone sees my DP (seats, chat, cards)."""
    try:
        from jnius import autoclass
        Bitmap = autoclass("android.graphics.Bitmap")
        CompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")
        BAOS = autoclass("java.io.ByteArrayOutputStream")
        B64 = autoclass("android.util.Base64")
        sm = Bitmap.createScaledBitmap(bmp, 160, 160, True)
        bo = BAOS()
        sm.compress(CompressFormat.JPEG, 80, bo)
        b64 = str(B64.encodeToString(bo.toByteArray(), 2))   # NO_WRAP
        st = store()
        import threading
        threading.Thread(target=lambda: st._post("/vc/pic/save", {"uid": st["uid"], "b64": b64}), daemon=True).start()
    except Exception:
        traceback.print_exc()


def ensure_dp_shared():
    """Shares my current DP once (for pictures chosen before sharing existed)."""
    try:
        st = store()
        av = st.d.get("avatar", "") or ""
        if "user_dp" not in av or not av.endswith(".jpg") or st.d.get("dp_shared") == av:
            return
        path = av if os.path.isabs(av) else os.path.join(M.app().user_data_dir, os.path.basename(av))
        if not os.path.exists(path):
            return
        from jnius import autoclass
        bmp = autoclass("android.graphics.BitmapFactory").decodeFile(path)
        if bmp is None:
            return
        share_dp(bmp)
        st.d["dp_shared"] = av
        st.save()
    except Exception:
        traceback.print_exc()


def pic_url(uid, pv):
    """Web address of someone's shared DP ('' when they have none)."""
    try:
        if not pv:
            return ""
        base = (store().admin.get("server") or "").rstrip("/")
        return "%s/vc/pic/%s.jpg?v=%s" % (base, uid, pv) if base else ""
    except Exception:
        return ""


def avatar_widget(size, s=None, frame=True, wings=True):
    """Round picture with the user's frame and (high SVIP) wings."""
    s = s or store()
    lv = 0
    try:
        lv = s.svip()
    except Exception:
        pass
    fl = FloatLayout(size_hint=(None, None), size=(size, size))
    items = []
    if wings and lv >= 4:
        w = Image(source=A + ("wings_gold.png" if lv >= 6 else "wings_dark.png"),
                  size_hint=(None, None), size=(size * 1.7, size * 0.95))
        fl.add_widget(w)
        items.append((w, 0, -0.02))
    pic = Image(source=avatar_src(s), size_hint=(None, None), size=(size * 0.62, size * 0.62),
                fit_mode="cover" if "user_dp" in s.d.get("avatar", "") else "contain")
    fl.add_widget(pic)
    items.append((pic, 0, 0))
    try:                                   # round picture, never square
        from look4 import make_round
        make_round(pic)
    except Exception:
        pass
    fr_id = s.d.get("frame") or ""
    hole = frame_hole(fr_id) if (frame and fr_id) else None
    if hole:
        # the photo sits exactly inside the frame's opening (never covering the art)
        dx, dy, d = hole
        pic.size = (size * d * 1.02, size * d * 1.02)
        items[-1] = (pic, dx, dy)
        f = Image(source=A + ("frame_%s.zip" if str(fr_id).startswith("pulse_") else "frame_%s.png") % fr_id, size_hint=(None, None), size=(size, size),
                  fit_mode="contain")
        fl.add_widget(f)
        items.append((f, 0, 0))
        # picture ON TOP of the frame: an exact circle with a thin gold ring (the frame's oval hole can't cut it)
        fl.remove_widget(pic)
        fl.add_widget(pic)
        from kivy.graphics import Color as _Cg, Line as _Lg
        with pic.canvas.after:
            _Cg(1, 0.83, 0.42, 1)
            _gl = _Lg(width=dp(1.4))
        pic.bind(pos=lambda w, *x: setattr(_gl, "circle", (w.center_x, w.center_y, w.width / 2)),
                 size=lambda w, *x: setattr(_gl, "circle", (w.center_x, w.center_y, w.width / 2)))
    else:
        # badge-style frames (SVIP art) have no opening: never put the photo inside them.
        # Clean round photo with a gold ring instead, SVIP badge under it.
        pic.size = (size * 0.80, size * 0.80)
        ring = Widget(size_hint=(None, None), size=(size * 0.86, size * 0.86))
        from kivy.graphics import Color as _Co, Line as _Li
        with ring.canvas.after:
            _Co(1, 0.80, 0.30, 1)
            _ln = _Li(width=dp(2.2))

        def _rl(*x):
            _ln.ellipse = (ring.x, ring.y, ring.width, ring.height)
        ring.bind(pos=_rl, size=_rl)
        fl.add_widget(ring)
        items.append((ring, 0, 0))
        if frame and lv:
            bd = Image(source=A + "svip%d.png" % min(lv, 8), size_hint=(None, None),
                       size=(size * 0.62, size * 0.30), fit_mode="contain")
            fl.add_widget(bd)
            items.append((bd, 0, -0.42))

    def place(*a):
        for w, dx, dy in items:
            w.center = (fl.center_x + dx * size, fl.center_y + dy * size)
    fl.bind(pos=place, size=place)
    return fl


# ------------------------------------------------------------------ picture from the gallery
_PICK = 4247


def pick_from_gallery(done, wall=False):
    """Open the phone gallery; the picked picture is copied into the app (512 px)."""
    try:
        from jnius import autoclass
        from android import activity
    except Exception:
        M.toast("Gallery works on the phone only")
        return False
    Intent = autoclass("android.content.Intent")
    PythonActivity = autoclass("org.kivy.android.PythonActivity")

    def on_result(req, res, data):
        if req != _PICK:
            return
        try:
            activity.unbind(on_activity_result=on_result)
        except Exception:
            pass
        if res != -1 or data is None:
            return
        try:
            uri = data.getData()
            act = PythonActivity.mActivity
            mime = str(act.getContentResolver().getType(uri) or "")
            if "gif" in mime and not wall:     # moving (GIF) picture: SVIP6 and up only
                try:
                    lv = max(store().svip(), __import__("look5").vip_lv(store()))
                except Exception:
                    lv = 0
                if lv < 6 and not store().d.get("owner_ok"):
                    Clock.schedule_once(lambda dt: M.toast("Moving (GIF) picture unlocks at VIP6 / VIP7 / VIP8", C.red), 0)
                    return
                folder = M.app().user_data_dir
                for old in os.listdir(folder):
                    if old.startswith("user_dp_"):
                        try:
                            os.remove(os.path.join(folder, old))
                        except Exception:
                            pass
                path = os.path.join(folder, "user_dp_%d.gif" % int(time.time()))
                ins = act.getContentResolver().openInputStream(uri)
                FileOutputStream = autoclass("java.io.FileOutputStream")
                out = FileOutputStream(path)
                buf = bytearray(65536)
                total = 0
                while True:
                    n = ins.read(buf)
                    if n is None or n <= 0:
                        break
                    out.write(buf, 0, n)
                    total += n
                    if total > 8 * 1024 * 1024:
                        break
                out.close()
                ins.close()
                Clock.schedule_once(lambda dt: done(path), 0)
                return
            stream = act.getContentResolver().openInputStream(uri)
            BitmapFactory = autoclass("android.graphics.BitmapFactory")
            Bitmap = autoclass("android.graphics.Bitmap")
            CompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")
            FileOutputStream = autoclass("java.io.FileOutputStream")
            bmp = BitmapFactory.decodeStream(stream)
            stream.close()
            w, h = bmp.getWidth(), bmp.getHeight()
            if wall:                       # room background: keep the whole picture, 720 wide
                nw = min(720, w)
                sm = Bitmap.createScaledBitmap(bmp, nw, max(1, int(h * nw / float(w))), True)
            else:
                side = min(w, h)
                sq = Bitmap.createBitmap(bmp, (w - side) // 2, (h - side) // 2, side, side)
                sm = Bitmap.createScaledBitmap(sq, 512, 512, True)
            folder = M.app().user_data_dir
            pre = "user_wall_" if wall else "user_dp_"
            for old in os.listdir(folder):
                if old.startswith(pre):
                    try:
                        os.remove(os.path.join(folder, old))
                    except Exception:
                        pass
            path = os.path.join(folder, pre + "%d.jpg" % int(time.time()))
            out = FileOutputStream(path)
            sm.compress(CompressFormat.JPEG, 90, out)
            out.close()
            if not wall:
                share_dp(sm)
            Clock.schedule_once(lambda dt: done(path), 0)
        except Exception:
            err = traceback.format_exc()
            Clock.schedule_once(lambda dt: M.toast("Picture not loaded", C.red), 0)
            print(err)
    activity.bind(on_activity_result=on_result)
    i = Intent(Intent.ACTION_GET_CONTENT)
    i.setType("image/*")
    PythonActivity.mActivity.startActivityForResult(i, _PICK)
    return True


def set_avatar_file(path):
    """Kivy pictures are loaded as 'assets/' + name, so keep a path relative to assets/."""
    s = store()
    try:
        rel = os.path.relpath(path, os.path.abspath("assets"))
    except Exception:
        rel = path
    s["avatar"] = rel
    s.save()
    M.toast("Profile picture saved", C.mint)
    M.app().refresh()


# ------------------------------------------------------------------ edit profile
def edit_profile():
    s = store()
    mv, box = M.sheet("Edit profile", 0.92)
    col = M.vbox(spacing=dp(10))
    top = BoxLayout(size_hint_y=None, height=dp(120), spacing=dp(12))
    av_holder = BoxLayout(size_hint_x=None, width=dp(110))
    av_holder.add_widget(avatar_widget(dp(110), s, wings=False))
    top.add_widget(av_holder)
    bts = BoxLayout(orientation="vertical", spacing=dp(8))
    gal = Btn("Choose from gallery", PINK, size=13, height=dp(44))
    bts.add_widget(gal)
    bts.add_widget(Text("Or pick one of ours below", 12, C.sub, size_hint_y=None, height=dp(20)))
    top.add_widget(bts)
    col.add_widget(top)

    def refresh_av():
        av_holder.clear_widgets()
        av_holder.add_widget(avatar_widget(dp(110), s, wings=False))

    gal.bind(on_release=lambda *a: pick_from_gallery(lambda p: (set_avatar_file(p), refresh_av())))
    pics = GridLayout(cols=5, spacing=dp(6), size_hint_y=None, height=dp(130))
    for nm in ["avatar.png"] + ["av_%d.png" % i for i in range(1, 9)] + ["vw_logo.png"]:
        t = Tile(A + nm, "", img=dp(44), padding=dp(4), size_hint_y=None, height=dp(60))
        t.bind(on_release=lambda *a, nm=nm: (s.__setitem__("avatar", nm), s.save(), refresh_av()))
        pics.add_widget(t)
    col.add_widget(pics)

    def field(label, text, hint="", filt=None):
        col.add_widget(Text(label, 13, C.sub, size_hint_y=None, height=dp(20)))
        ti = TextInput(text=text, hint_text=hint, multiline=False, size_hint_y=None, height=dp(46),
                       background_color=rgba(C.soft), foreground_color=rgba(C.text),
                       cursor_color=rgba(PINK), padding=(dp(10), dp(12)), input_filter=filt)
        col.add_widget(ti)
        return ti
    owner = bool(s.d.get("owner_ok"))
    name = field("Name" + ("  (owner name is fixed)" if owner else ""), s["name"])
    name.disabled = owner
    bio = field("Bio", s.d.get("bio", ""), "Say something about you")
    country = field("Country (2 letters, e.g. PK)", s.d.get("country", "PK"))
    col.add_widget(Text("Gender", 13, C.sub, size_hint_y=None, height=dp(20)))
    gr = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    gbtns = {}
    st = {"g": s.d.get("gender", "")}
    for g in ("Male", "Female", "Other"):
        b = Btn(g, PINK if st["g"] == g else C.soft, size=13, height=dp(42))
        b.bind(on_release=lambda *a, g=g: pick_g(g))
        gbtns[g] = b
        gr.add_widget(b)
    col.add_widget(gr)

    def pick_g(g):
        st["g"] = g
        for k, b in gbtns.items():
            b.set_color(PINK if k == g else C.soft)
    col.add_widget(Text("Profile cover", 13, C.sub, size_hint_y=None, height=dp(20)))
    cv = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(150))
    st["cover"] = s.d.get("cover", COVERS[0])
    ctiles = {}
    for c in COVERS:
        t = Tile(A + c, "", img=dp(56), padding=dp(3), size_hint_y=None, height=dp(70),
                 color=PINK if c == st["cover"] else C.card)
        t.image.fit_mode = "cover"
        t.bind(on_release=lambda *a, c=c: pick_c(c))
        ctiles[c] = t
        cv.add_widget(t)
    col.add_widget(cv)

    def pick_c(c):
        st["cover"] = c
        for k, t in ctiles.items():
            t.set_color(PINK if k == c else C.card)
    save = Btn("Save", PINK, height=dp(50))
    col.add_widget(save)

    def do_save(*a):
        nm = name.text.strip()[:16]
        if not owner and nm and nm != s["name"]:
            from data import is_reserved_name
            if is_reserved_name(nm):
                M.toast("This name is reserved for the app owner", C.red)
                return
            s["name"] = nm
        s.d["bio"] = bio.text.strip()[:120]
        s.d["country"] = (country.text.strip()[:2] or "PK").upper()
        s.d["gender"] = st["g"]
        s.d["cover"] = st["cover"]
        s.save()
        try:
            from rewards import level_info
            lvl = level_info(s)[0]
        except Exception:
            lvl = 0
        bg(lambda: post("/vc/profile/save", {"uid": s["uid"], "bio": s.d["bio"],
                                              "gender": s.d["gender"], "country": s.d["country"],
                                              "level": lvl}), lambda r, e: None)
        M.toast("Profile saved", C.mint)
        mv.dismiss()
        M.app().refresh()
    save.bind(on_release=do_save)
    box.add_widget(M.scroll(col))
    mv.open()


# ------------------------------------------------------------------ search + user profile
def search_user(prefill=""):
    mv, box = M.sheet("Find people", 0.45)
    row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
    ti = TextInput(text=prefill, hint_text="Enter user ID", multiline=False, input_filter="int",
                   size_hint_y=None, height=dp(48), background_color=rgba(C.soft),
                   foreground_color=rgba(C.text), cursor_color=rgba(PINK), padding=(dp(10), dp(12)))
    row.add_widget(ti)
    go = Btn("Search", PINK, size=14, size_hint=(None, None), width=dp(96), height=dp(48))
    row.add_widget(go)
    box.add_widget(row)
    box.add_widget(Text("Type the ID of a friend to see their profile, follow them and chat.", 12,
                        C.sub, size_hint_y=None, height=dp(40)))
    box.add_widget(Widget())

    def do(*a):
        uid = ti.text.strip()
        if uid:
            mv.dismiss()
            __import__("look5").user_card("", uid)
    go.bind(on_release=do)
    ti.bind(on_text_validate=do)
    mv.open()


def follow_btn_text(r):
    if r.get("i_follow") and r.get("follows_me"):
        return "Friends"
    if r.get("i_follow"):
        return "Following"
    if r.get("follows_me"):
        return "Follow back"
    return "Follow"


def user_profile(uid, name=None):
    s = store()
    uid = str(uid)
    if uid == str(s["uid"]):
        return __import__("look5").my_profile_page()
    mv, box = M.sheet("Profile", 0.85)
    head = BoxLayout(size_hint_y=None, height=dp(110), spacing=dp(12), padding=dp(6))
    round_bg(head, C.card, dp(20))
    head.add_widget(Image(source=A + "avatar.png", size_hint_x=None, width=dp(90)))
    info = BoxLayout(orientation="vertical")
    nm = Text("[b]%s[/b]" % (name or "Loading..."), 20, wrap=False, shorten=True)
    idl = Text("ID %s" % uid, 13, C.sub)
    bio = Text("", 12, C.sub)
    for w in (nm, idl, bio):
        info.add_widget(w)
    head.add_widget(info)
    box.add_widget(head)
    counts = BoxLayout(size_hint_y=None, height=dp(66))
    round_bg(counts, C.card, dp(18))
    box.add_widget(counts)
    acts = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
    fb = Btn("Follow", PINK, size=15, height=dp(48))
    msg = Btn("Message", C.main, size=15, height=dp(48))
    rep = Btn("Report", C.soft, size=13, size_hint=(None, None), width=dp(84), height=dp(48))
    for w in (fb, msg, rep):
        acts.add_widget(w)
    box.add_widget(acts)
    note = Text("", 12, C.sub, halign="center", size_hint_y=None, height=dp(30))
    box.add_widget(note)
    box.add_widget(Widget())
    st = {"r": {"i_follow": uid in s.d.get("following", [])}}

    def show(r):
        st["r"] = r
        if not r.get("found"):
            nm.text = "[b]%s[/b]" % (name or "User %s" % uid)
            note.text = "Server could not find this ID (or no internet)."
        else:
            lv = r.get("svip", 0)
            rl = r.get("role", "")
            if str(uid) == "143":
                rl = "OWNER  CEO"
            nm.text = "[b]%s[/b]%s%s" % (r.get("name") or "User", ("  [color=ffd36a]SVIP%d[/color]" % lv) if lv else "",
                                         ("  [color=ff5a5a][b]%s[/b][/color]" % rl) if rl else "")
            bio.text = r.get("bio", "") or ("Online now" if r.get("online") else "")
            idl.text = "ID %s   %s   %s" % (uid, r.get("country", ""), r.get("gender", ""))
        counts.clear_widgets()
        for k, v in (("Followers", r.get("followers", 0)), ("Following", r.get("following", 0)),
                     ("Visitors", r.get("visitors", 0))):
            c = BoxLayout(orientation="vertical")
            c.add_widget(Text("[b]%s[/b]" % fmt(v), 18, halign="center"))
            c.add_widget(Text(k, 11, C.sub, halign="center"))
            counts.add_widget(c)
        fb.text = follow_btn_text(r)
        fb.set_color(C.soft if r.get("i_follow") else PINK)

    def load():
        bg(lambda: post("/vc/user", {"uid": uid, "me": "" if s.hidden() else s["uid"]}),
           lambda r, e: show(r if (r and not e) else {"found": False, "i_follow": st["r"].get("i_follow")}))

    def toggle(*a):
        on = not st["r"].get("i_follow")

        def done(r, e):
            if e or not r or not r.get("ok"):
                M.toast("Not done - check internet", C.red)
                return
            M.toast("Following" if on else "Unfollowed", C.mint)
            try:
                M.vibe_note(("You followed ID %s" if on else "You unfollowed ID %s") % uid)
            except Exception:
                pass
            load()
        bg(lambda: s.follow(uid, on), done)

    def do_report(*a):
        bg(lambda: s.report(uid, nm.text, "Reported from profile"),
           lambda r, e: M.toast("Report sent to the owner", C.mint))
    fb.bind(on_release=toggle)
    msg.bind(on_release=lambda *a: (mv.dismiss(), __import__("chat_tab").open_thread(uid, name)))
    rep.bind(on_release=do_report)
    show(st["r"])
    load()
    mv.open()


def my_profile_lists(kind="followers"):
    """Followers / Following / Friends / Visitors of me."""
    s = store()
    mv, box = M.sheet("My people", 0.85)
    tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    box.add_widget(tabs)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    box.add_widget(M.scroll(lst))
    btns = {}

    def row(u):
        r = BoxLayout(size_hint_y=None, height=dp(60), padding=(dp(8), dp(6)), spacing=dp(10))
        round_bg(r, C.card, dp(14))
        r.add_widget(Image(source=A + "avatar.png", size_hint_x=None, width=dp(44)))
        r.add_widget(Text("[b]%s[/b]\n[size=11sp]ID %s[/size]" % (u.get("name") or "User", u["uid"]), 14))
        b = Btn("View", C.main, size=12, size_hint=(None, None), width=dp(70), height=dp(38))
        b.bind(on_release=lambda *a, u=u: (mv.dismiss(), __import__("look5").user_card(u.get("name") or "User", u["uid"])))
        r.add_widget(b)
        return r

    def show(k):
        for key, b in btns.items():
            b.set_color(PINK if key == k else C.soft)
        lst.clear_widgets()
        lst.add_widget(Text("Loading...", 13, C.sub, size_hint_y=None, height=dp(30)))

        def fill(items):
            lst.clear_widgets()
            if not items:
                lst.add_widget(Text({"followers": "No followers yet.", "following": "You follow nobody yet.",
                                     "friends": "Friends = people who follow each other.",
                                     }.get(k, "Nobody yet."), 13, C.sub, size_hint_y=None, height=dp(40)))
            for u in items:
                lst.add_widget(row(u))
            fb_ = Btn("+ Find people by ID", PINK, size=13, height=dp(44))
            fb_.bind(on_release=lambda *a: (mv.dismiss(), search_user()))
            lst.add_widget(fb_)

        local_following = [{"uid": x, "name": ""} for x in s.d.get("following", [])]
        if k == "following":
            bg(lambda: post("/vc/social", {"uid": s["uid"], "kind": "following"}),
               lambda r, e: fill(r if isinstance(r, list) and not e else local_following))
        elif k == "followers":
            def _got_f(r, e):
                if isinstance(r, list) and not e:
                    s.d["followers_ids"] = [str(x.get("uid")) for x in r]
                fill(r if isinstance(r, list) and not e else [])
            bg(lambda: post("/vc/social", {"uid": s["uid"], "kind": "followers"}), _got_f)
        else:
            def both():
                a = post("/vc/social", {"uid": s["uid"], "kind": "followers"}) or []
                b = post("/vc/social", {"uid": s["uid"], "kind": "following"}) or []
                ids = {x["uid"] for x in b} if isinstance(b, list) else set()
                return [x for x in a if x["uid"] in ids] if isinstance(a, list) else []
            bg(both, lambda r, e: fill(r if isinstance(r, list) and not e else []))
    for k, lbl in (("friends", "Friends"), ("following", "Following"), ("followers", "Followers")):
        b = Btn(lbl, C.soft, size=13, height=dp(40))
        b.bind(on_release=lambda *a, k=k: show(k))
        btns[k] = b
        tabs.add_widget(b)
    show(kind if kind in btns else "followers")
    mv.open()


# ------------------------------------------------------------------ Me tab
def my_counts(done):
    s = store()
    bg(lambda: post("/vc/user", {"uid": s["uid"], "me": ""}), lambda r, e: done(r if (r and not e) else {}))


class MeTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        a = M.app()
        s = a.store
        lv = s.svip()
        col = M.vbox(spacing=dp(12))
        # cover + avatar card
        card = FloatLayout(size_hint_y=None, height=dp(230))
        round_bg(card, C.card, dp(24))
        cover = Image(source=A + s.d.get("cover", "vibe_bg.jpg"), fit_mode="cover", opacity=0.55,
                      size_hint=(1, 0.5), pos_hint={"x": 0, "top": 1})
        card.add_widget(cover)
        av = avatar_widget(dp(120), s)
        av.pos_hint = {"x": 0.03, "center_y": 0.55}
        card.add_widget(av)
        info = BoxLayout(orientation="vertical", size_hint=(0.6, 0.5), pos_hint={"right": 0.98, "y": 0.42})
        info.add_widget(Text("[b]%s[/b]" % M.name_markup(s["name"], s), 21, wrap=False, shorten=True))
        info.add_widget(Text("ID %s   %s" % (s["uid"], s.d.get("country", "")), 13, C.sub))
        pills = BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(24))
        try:
            from rewards import level_info
            ulv = level_info(s)[0]
        except Exception:
            ulv = 1
        tags = []
        if str(s["uid"]) == "143":
            tags = [("OWNER", (0.80, 0.08, 0.08)), ("CEO", (0.85, 0.60, 0.05))]
        elif s.d.get("role"):
            try:
                from look2 import role_tag
                tags = [role_tag(s.d["role"])]
            except Exception:
                tags = [(s.d["role"], (0.4, 0.4, 0.5))]
        for txt, col_ in tags + [("Lv.%d" % ulv, (0.40, 0.25, 0.90)), (("SVIP%d" % lv) if lv else "", (0.85, 0.20, 0.45)),
                          (s["family"][:8] if s["family"] else "", (0.25, 0.55, 0.85))]:
            if txt:
                p = Text("[b]%s[/b]" % txt, 11, halign="center", wrap=False, size_hint_x=None,
                         width=dp(60))
                round_bg(p, col_, dp(12))
                pills.add_widget(p)
        pills.add_widget(Widget())
        info.add_widget(pills)
        card.add_widget(info)
        ed = Btn("[b]Edit[/b]", PINK, size=12, size_hint=(None, None), width=dp(64), height=dp(32),
                 pos_hint={"right": 0.97, "top": 0.97})
        ed.bind(on_release=lambda *x: edit_profile())
        card.add_widget(ed)

        def _card_tap(w, t):
            if w.collide_point(*t.pos) and not ed.collide_point(*t.pos) and abs(t.dx) < dp(8) and abs(t.dy) < dp(8):
                try:
                    __import__("look5").my_profile_page()
                except Exception:
                    traceback.print_exc()
        card.bind(on_touch_up=_card_tap)
        bio = s.d.get("bio", "") or "Tap Edit to add a bio and your own picture."
        card.add_widget(Text(bio, 12, C.sub, size_hint=(0.92, None), height=dp(36),
                             pos_hint={"center_x": 0.5, "y": 0.27}))
        # counts row
        cnt = BoxLayout(size_hint=(0.96, None), height=dp(56), pos_hint={"center_x": 0.5, "y": 0.02})
        self.cnt_lbls = {}
        for key, lbl in (("friends", "Friends"), ("following", "Following"), ("followers", "Followers"),
                         ("visitors", "Visitors")):
            b = BoxLayout(orientation="vertical")
            v = Text("[b]%s[/b]" % (len(s.d.get("following", [])) if key == "following" else "0"), 17,
                     halign="center")
            b.add_widget(v)
            b.add_widget(Text(lbl, 11, C.sub, halign="center"))
            self.cnt_lbls[key] = v
            b.bind(on_touch_down=lambda w, t, key=key: w.collide_point(*t.pos) and my_profile_lists(key))
            cnt.add_widget(b)
        card.add_widget(cnt)
        col.add_widget(card)

        def got(r):
            if not r:
                return
            for k in ("following", "followers", "visitors"):
                if k in r:
                    self.cnt_lbls[k].text = "[b]%s[/b]" % fmt(r[k])
            bg(lambda: (post("/vc/social", {"uid": s["uid"], "kind": "followers"}) or [],
                        post("/vc/social", {"uid": s["uid"], "kind": "following"}) or []),
               lambda rr, e: (not e and rr) and self.cnt_lbls["friends"].__setattr__(
                   "text", "[b]%d[/b]" % len({x["uid"] for x in rr[0]} & {x["uid"] for x in rr[1]})))
        my_counts(got)
        # XP level bar
        try:
            from rewards import level_info
            lvl, cur, need = level_info(s)
            xb = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(70), padding=dp(12),
                           spacing=dp(6))
            round_bg(xb, C.card, dp(18))
            r1 = BoxLayout(size_hint_y=None, height=dp(20))
            r1.add_widget(Text("[b]My Level  Lv.%d[/b]" % lvl, 14))
            r1.add_widget(Text("%d / %d XP" % (cur, need), 12, C.sub, halign="right"))
            xb.add_widget(r1)
            bar = Bar(fill=PINK, height=dp(12))
            bar.value = cur / float(need)
            xb.add_widget(bar)
            col.add_widget(xb)
        except Exception:
            pass
        # SVIP club banner
        vip = BoxLayout(size_hint_y=None, height=dp(76), padding=(dp(10), dp(8)), spacing=dp(10))
        round_bg(vip, (0.62, 0.22, 0.85, 0.9), dp(20))
        vip.add_widget(Image(source=A + "frame_svip%d.png" % max(1, min(8, lv or 1)), size_hint_x=None,
                             width=dp(60)))
        vt = BoxLayout(orientation="vertical")
        vt.add_widget(Text("[b]SVIP Club[/b]", 17, wrap=False))
        vt.add_widget(Text(("You are SVIP%d" % lv) if lv else "Frames, cars, entry effects", 12,
                           (1, 0.92, 1), wrap=False))
        vip.add_widget(vt)
        gv = Btn("Get SVIP" if not lv else "Open", PINK, size=13, size_hint=(None, None), width=dp(92),
                 height=dp(40))
        gv.bind(on_release=lambda *x: a.open_named("svip"))
        vip.add_widget(gv)
        col.add_widget(vip)
        # wallet + daily reward cards
        cards = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        for pic, title, val, colr, fn in (
                ("coin", "Coins", fmt(s["coins"]), (0.15, 0.55, 0.35, 0.9), lambda: a.open_named("wallet")),
                ("rw_chest", "Daily reward", "Claim", (0.85, 0.45, 0.15, 0.9), lambda: open_rewards("daily"))):
            c = BoxLayout(padding=(dp(10), dp(6)), spacing=dp(8))
            round_bg(c, colr, dp(18))
            c.add_widget(Image(source=A + pic + ".png", size_hint_x=None, width=dp(44)))
            t = BoxLayout(orientation="vertical")
            t.add_widget(Text("[b]%s[/b]" % title, 13, wrap=False))
            t.add_widget(Text(val, 15, wrap=False))
            c.add_widget(t)
            c.bind(on_touch_down=lambda w, tt, fn=fn: w.collide_point(*tt.pos) and fn())
            cards.add_widget(c)
        col.add_widget(cards)
        # menu grid
        g = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(4 * 96))
        items = [("rw_star", "Rewards", lambda: open_rewards("daily")),
                 ("crown_lb", "Ranking", lambda: open_rewards("leaderboard")),
                 ("ach_king", "Badges", lambda: open_rewards("badges")),
                 ("rw_gift", "Tasks", lambda: open_rewards("missions")),
                 ("frame_p_gold", "Frames", lambda: a.open_named("frames")),
                 ("family", "Family", lambda: a.open_named("family")),
                 ("ic_search", "Find people", lambda: search_user()),
                 ("nav_me", "My people", lambda: my_profile_lists("friends")),
                 ("rw_gems", "History", lambda: open_rewards("history")),
                 ("ic_edit", "Edit profile", lambda: edit_profile()),
                 ("ic_wall", "Customize", lambda: a.open_named("custom")),
                 ("svip1", "SVIP", lambda: a.open_named("svip")),
                 ("vehicle_1", "Store", lambda: a.open_named("store")),
                 ("rw_chest", "My Bag", lambda: a.open_named("bag")),
                 ("badge_crown", "Levels", lambda: a.open_named("levels")),
                 ("ic_edit", "Settings", lambda: a.open_named("settings"))]
        for pic, nm, fn in items:
            src = A + pic + ".png"
            if pic == "crown_lb":
                src = A + "ach_crown1.png"
            t = Tile(src, nm, img=dp(42), size=11, size_hint_y=None, height=dp(88))
            t.bind(on_release=lambda *x, fn=fn: fn())
            g.add_widget(t)
        col.add_widget(g)
        # settings
        col.add_widget(Text("[b]Theme[/b]", 15, size_hint_y=None, height=dp(24)))
        th = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(100))
        from ui import THEMES
        for nm in list(THEMES.keys())[:8]:
            b = Btn(nm, THEMES[nm]["main"], size=10, height=dp(42))
            b.bind(on_release=lambda *x, nm=nm: a.set_theme(nm))
            th.add_widget(b)
        col.add_widget(th)
        ob = Btn("Owner Panel (owner only)", (0.35, 0.15, 0.45, 0.8), size=12, height=dp(40))
        ob.bind(on_release=lambda *x: a.open_named("owner"))
        col.add_widget(ob)
        col.add_widget(Text("VIBE WORLD - all game rewards are free coins / XP with no cash value.", 11,
                            C.sub, size_hint_y=None, height=dp(30)))
        self.add_widget(M.scroll(col))


def open_rewards(which):
    try:
        import rewards
        rewards.open_page(which)
    except Exception:
        traceback.print_exc()
        M.toast("Coming soon")


def install(main):
    global M
    M = main
    main.MeTab = MeTab
    main.social = __import__(__name__)

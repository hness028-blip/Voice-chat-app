# Room panels like the big voice-chat apps: round icon bar at the bottom,
# seat action sheet (take / leave / move / lock / mute), Menu panel
# (Atmosphere + Manage), emoji panel with Fun (dice, lucky number) + Classic.
import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

M = None            # main module, set by main.py

WALLPAPERS = ["bg_desert.jpg", "bg_underwater.jpg", "bg_galaxy2.jpg", "room_moon2.jpg", "bg_stage.jpg", "bg_vibe_stage.jpg",
              "bg_dragon.jpg", "bg_stadium.jpg", "bg_lantern.jpg", "bg_scroll.jpg", "bg_silk.jpg", "bg_goldglass.jpg",
              "bg_smoke.jpg", "bg_parchment.jpg", "bg_sketch5.jpg", "bg_sketch4.jpg", "bg_sketch1.jpg", "bg_sketch2.jpg",
              "bg_sketch3.jpg"]
# plain / flat pictures that looked fake: rooms using one of them move to the default
OLD_PLAIN = {"room_moon.jpg", "bg_sunset.jpg", "bg_aurora.jpg", "bg_galaxy.jpg", "bg_city.jpg", "bg_forest.jpg",
             "room_bg.jpg", "bg_palace.jpg", "bg_jungle.jpg", "bg_bluetex.jpg", "bg_space.jpg"}
DEFAULT_WALL = "bg_desert.jpg"     # night palace with lights


class IconBtn(ButtonBehavior, Image):
    def on_press(self):
        Animation.cancel_all(self)
        self.opacity = 0.6

    def on_release(self):
        Animation(opacity=1, d=0.15).start(self)


def icon(name, size, fn):
    b = IconBtn(source=M.A + name + ".png", size_hint=(None, None), size=(size, size),
                allow_stretch=True)
    b.bind(on_release=lambda *a: fn())
    return b


def _label(txt, size=12):
    return M.Text(txt, size, M.C.white, halign="center", size_hint_y=None, height=dp(30))


SHINE = [(0.95, 0.45, 0.15), (0.20, 0.55, 0.95), (0.65, 0.30, 0.95), (0.95, 0.25, 0.45),
         (0.10, 0.70, 0.55), (0.95, 0.70, 0.15), (0.25, 0.75, 0.95), (0.85, 0.30, 0.75)]


class ShinyIcon(ButtonBehavior, BoxLayout):
    """Round glossy 3D button: coloured gradient ball, gold rim, glass shine,
    soft shadow, and the icon on top - like the big apps' menu icons."""

    def __init__(self, pic, color, size, fn, **kw):
        super().__init__(size_hint=(None, None), size=(size, size), **kw)
        from kivy.graphics import Color, Ellipse, Line
        c = color
        with self.canvas.before:
            Color(0, 0, 0, 0.35)
            self._sh = Ellipse()
            Color(c[0] * 0.45, c[1] * 0.45, c[2] * 0.45, 1)       # dark base (3D depth)
            self._d = Ellipse()
            Color(c[0], c[1], c[2], 1)                            # main ball
            self._b = Ellipse()
            Color(min(1, c[0] + 0.25), min(1, c[1] + 0.25), min(1, c[2] + 0.25), 0.55)
            self._l = Ellipse()                                   # lighter upper part
            Color(1, 1, 1, 0.45)
            self._g = Ellipse()                                   # glass shine
            Color(1.0, 0.82, 0.35, 1)
            self._r = Line(width=dp(1.6))                         # gold rim
        self.img = Image(source=M.A + pic + ".png", allow_stretch=True)
        self.add_widget(self.img)
        self.padding = size * 0.2
        self.bind(pos=self._u, size=self._u)
        self.bind(on_release=lambda *a: fn())

    def _u(self, *a):
        x, y, w, h = self.x, self.y, self.width, self.height
        self._sh.pos, self._sh.size = (x + w * 0.08, y - h * 0.06), (w * 0.84, h * 0.2)
        self._d.pos, self._d.size = (x, y - h * 0.04), (w, h)
        self._b.pos, self._b.size = (x, y), (w, h)
        self._l.pos, self._l.size = (x + w * 0.08, y + h * 0.35), (w * 0.84, h * 0.6)
        self._g.pos, self._g.size = (x + w * 0.24, y + h * 0.66), (w * 0.52, h * 0.24)
        self._r.circle = (x + w / 2, y + h / 2, w / 2 - dp(1))

    def on_press(self):
        self.opacity = 0.7

    def on_release(self):
        self.opacity = 1


_shine_i = [0]


def grid_item(pic, txt, fn, pic_size=dp(54)):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=pic_size + dp(40),
                    spacing=dp(4))
    row = BoxLayout(size_hint_y=None, height=pic_size)
    row.add_widget(Label())
    if pic.startswith("bd_"):                # these pictures are already shiny badges
        row.add_widget(icon(pic, pic_size, fn))
    else:
        col = SHINE[_shine_i[0] % len(SHINE)]
        _shine_i[0] += 1
        row.add_widget(ShinyIcon(pic, col, pic_size, fn))
    row.add_widget(Label())
    box.add_widget(row)
    box.add_widget(_label(txt))
    return box


def section(title):
    return M.Text("[b]%s[/b]" % title, 14, (1.0, 0.80, 0.35), halign="center", size_hint_y=None,
                  height=dp(28))


def dark_sheet(title, h):
    mv, box = M.sheet(title, h)
    return mv, box


# --------------------------------------------------------------- bottom bar
def bottom_bar(room):
    """Chat row (hidden until the chat icon is pressed) + the round icon bar."""
    outer = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(62))
    inp_row = BoxLayout(size_hint_y=None, height=0, opacity=0, spacing=dp(6))
    room.inp = TextInput(hint_text="Type something...", multiline=False, font_size=dp(15),
                         background_color=M.rgba(M.C.soft), foreground_color=M.rgba(M.C.text),
                         padding=(dp(12), dp(12)), cursor_color=M.rgba(M.C.main))
    room.inp.bind(on_text_validate=lambda *a: room.send_text())
    inp_row.add_widget(room.inp)
    send = M.Btn("Send", M.C.main, size=13, size_hint=(None, None), width=dp(70),
                 height=dp(46))
    send.bind(on_release=lambda *a: room.send_text())
    inp_row.add_widget(send)
    outer.add_widget(inp_row)

    def toggle_chat():
        if inp_row.height:
            inp_row.height, inp_row.opacity = 0, 0
            outer.height = dp(62)
            room.inp.focus = False
        else:
            inp_row.height, inp_row.opacity = dp(50), 1
            outer.height = dp(116)
            Clock.schedule_once(lambda dt: setattr(room.inp, "focus", True), 0.1)

    bar = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(2))
    s = dp(44)
    room.mic_btn = icon("ic_mic", s, lambda: toggle_mute(room))
    items = [icon("ic_chat", s, toggle_chat),
             icon("ic_emoji", s, lambda: open_emoji_panel(room)),
             room.mic_btn,
             icon("ic_gift", dp(60), lambda: room.open_gifts()),
             icon("ic_game", s, room.open_room_games),
             icon("ic_menu", s, lambda: open_menu(room)),
             icon("ic_msg", s, lambda: open_inbox(room))]
    for w in items:
        cell = BoxLayout()
        cell.add_widget(Label(size_hint_x=0.01))
        cell.add_widget(w)
        cell.add_widget(Label(size_hint_x=0.01))
        bar.add_widget(cell)
    # gentle pulse on the gift button
    g = items[3]
    a = Animation(size=(dp(64), dp(64)), d=0.7) + Animation(size=(dp(58), dp(58)), d=0.7)
    a.repeat = True
    a.start(g)
    outer.add_widget(bar)
    refresh_mic(room)
    return outer


def refresh_mic(room):
    b = getattr(room, "mic_btn", None)
    if b is None:
        return
    off = getattr(room, "muted", False) or room.my_seat is None
    b.source = M.A + ("ic_mic_off.png" if off else "ic_mic.png")


def toggle_mute(room):
    if room.my_seat is None:
        M.toast("Take a seat (mic) first")
        return
    room.muted = not getattr(room, "muted", False)
    if room.real_voice():
        try:
            room.voice.mute(room.muted)
        except Exception:
            pass
    refresh_mic(room)                    # the mic icon itself shows on / off (slash)


# --------------------------------------------------------------- seat sheet
def locked(room):
    return M.app().store.d.setdefault("locked_seats", {}).setdefault(str(room.rid), [])


def seat_menu(room, seat):
    """What a tap on a seat offers - nothing moves without a choice here."""
    s = M.app().store
    owner = room.is_owner()
    if seat.user is not None and seat is not room.my_seat:
        room.open_profile(seat)
        return
    opts = []
    if seat is room.my_seat:
        title = "Mic %d" % seat.n
        opts.append(("Leave the Mic", M.C.red, lambda: room.leave_mic()))
        opts.append(("Mute mic" if not getattr(room, "muted", False) else "Unmute mic",
                     None, lambda: toggle_mute(room)))
        opts.append(("Send emoji", None, lambda: open_emoji_panel(room)))
        opts.append(("Send gift", None, lambda: room.open_gifts()))
        opts.append(("Profile", None, lambda: room.open_profile(seat)))
    else:
        title = "Mic %d" % seat.n
        is_locked = seat.n in locked(room)
        if is_locked and not (owner or room.is_supervisor()):
            M.toast("The owner has locked this seat", M.C.red)
            return
        opts.append(("Take the Mic", None, lambda: room.take_seat(seat)))
        if owner or room.is_supervisor():
            opts.append(("Unlock" if is_locked else "Lock", None, lambda: toggle_lock(room, seat)))
            opts.append(("Lock all Mic", None, lambda: lock_all(room)))
        opts.append(("Invite", None, lambda: invite(room)))
    # tiny glass box right next to the tapped mic (like AYOME), not a big sheet
    from kivy.uix.modalview import ModalView
    from kivy.uix.floatlayout import FloatLayout
    from kivy.core.window import Window
    rowh, w = dp(34), dp(150)
    h = rowh * len(opts) + dp(10)
    mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 0.08),
                   auto_dismiss=True)
    lay = FloatLayout()
    box = M.vbox(spacing=dp(1), padding=(dp(5), dp(5)), size_hint=(None, None), size=(w, h))
    M.round_bg(box, (0.07, 0.05, 0.11, 0.95), dp(12), line=(1.0, 0.78, 0.30, 0.7))
    for txt, col, fn in opts:
        r = M.BoxLayout(size_hint_y=None, height=rowh - dp(1), padding=(dp(8), 0))
        r.add_widget(M.Text(txt, 12, (1, 0.5, 0.5) if col is M.C.red else (1, 1, 1), halign="center"))
        r.bind(on_touch_down=lambda wd, t, f=fn: wd.collide_point(*t.pos) and (mv.dismiss(), f()) and None)
        box.add_widget(r)
    # place it just under the seat (or above it if there is no room), kept on screen
    try:
        cx, cy = seat.to_window(seat.center_x, seat.y)
        top = seat.to_window(seat.x, seat.top)[1]
    except Exception:
        cx, cy, top = Window.width / 2, Window.height / 2, Window.height / 2
    x = min(max(dp(6), cx - w / 2), Window.width - w - dp(6))
    y = cy - h - dp(2)
    if y < dp(10):
        y = top + dp(2)
    box.pos = (x, max(dp(10), min(y, Window.height - h - dp(10))))
    lay.add_widget(box)
    mv.add_widget(lay)
    mv.open()


def lock_all(room):
    lst = locked(room)
    for st in getattr(room, "seats", []):
        if st.user is None and st.n not in lst:
            lst.append(st.n)
    M.toast("All empty mics locked", M.C.mint)
    M.app().store.save()
    paint_locks(room)


def toggle_lock(room, seat):
    lst = locked(room)
    if seat.n in lst:
        lst.remove(seat.n)
        M.toast("Seat %d unlocked" % seat.n, M.C.mint)
    else:
        lst.append(seat.n)
        M.toast("Seat %d locked" % seat.n)
    M.app().store.save()
    paint_locks(room)


def paint_locks(room):
    lst = locked(room)
    for st in getattr(room, "seats", []):
        if st.user is None:
            st.pic.source = M.A + ("ic_lock.png" if st.n in lst else "seat_gold.png")


def invite(room):
    try:
        Clipboard.copy("Join my room! Room ID: %s" % room.rid)
        M.toast("Room ID copied - share it with friends", M.C.mint)
    except Exception:
        M.toast("Room ID: %s" % room.rid)


# --------------------------------------------------------------- emoji panel
def open_emoji_panel(room):
    if room.my_seat is None:
        M.toast("Take a seat (mic) first")
        return
    mv, box = M.sheet("Emoji", 0.5)
    tabs = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
    grid = GridLayout(cols=4, spacing=dp(8), size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    b1 = M.Btn("Fun", M.C.main, size=14, height=dp(38))
    b2 = M.Btn("Classic", M.C.soft, M.C.text, 14, height=dp(38))
    tabs.add_widget(b1)
    tabs.add_widget(b2)
    box.add_widget(tabs)
    box.add_widget(M.scroll(grid))
    s = M.app().store
    name = s["name"]

    def done():
        s.task("emoji")
        mv.dismiss()

    def dice():
        n = random.randint(1, 6)
        room.my_seat.show_emoji(M.A + "dice_%d.png" % n)
        room.say_sys("%s rolled the dice: %d" % (name, n))
        done()

    def dice3():
        ns = [random.randint(1, 6) for _ in range(3)]
        room.my_seat.show_emoji(M.A + "dice_%d.png" % ns[0])
        room.say_sys("%s rolled 3 dice: %s  (total %d)" % (name, " ".join(map(str, ns)), sum(ns)))
        done()

    def lucky_no():
        n = random.randint(0, 99)
        room.my_seat.show_emoji(M.A + "ball.png")
        room.say_sys("%s lucky number: %02d" % (name, n))
        done()

    def fill(fun):
        for b, on in ((b1, fun), (b2, not fun)):
            b.set_color(M.C.main if on else M.C.soft)
            b.color = M.rgba(M.C.white if on else M.C.text)
        grid.clear_widgets()
        if fun:
            for pic, txt, fn in (("dice_5", "Dice", dice), ("dice_3", "3 Dice", dice3),
                                 ("ball", "Lucky no.", lucky_no)):
                grid.add_widget(grid_item(pic, txt, fn, dp(60)))
        else:
            for e in M.EMOJIS:
                grid.add_widget(grid_item("emo_" + e, "", lambda e=e: (
                    room.my_seat.show_emoji(e), done()), dp(60)))
    b1.bind(on_release=lambda *a: fill(True))
    b2.bind(on_release=lambda *a: fill(False))
    fill(True)
    mv.open()


# --------------------------------------------------------------- menu panel
def open_menu(room):
    import look2
    mv, box = look2.panel(0.72)
    _shine_i[0] = 0
    box.add_widget(M.Text("[b]Menu[/b]", 20, M.C.white, size_hint_y=None, height=dp(32)))
    body = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    body.bind(minimum_height=body.setter("height"))

    def run(fn):
        mv.dismiss()
        fn()

    def grid(items):
        g = GridLayout(cols=4, spacing=dp(4), size_hint_y=None)
        g.bind(minimum_height=g.setter("height"))
        for pic, txt, fn in items:
            g.add_widget(grid_item(pic, txt, lambda f=fn: run(f)))
        return g

    body.add_widget(section("Atmosphere"))
    body.add_widget(grid([
        ("bd_luckybox", "Lucky Box", lambda: lucky_box(room)),
        ("bd_pk", "PK", lambda: start_pk(room)),
        ("bd_video", "Video", lambda: M.music.open_music(room)),
        ("bd_player", "Games", lambda: M.games_free.open_room_games(room)),
        ("ic_music", "Music", lambda: M.music.open_music(room)),
        ("ic_theme", "Room Theme", lambda: room_theme(room)),
        ("ic_wall", "Wallpaper", lambda: next_wallpaper(room)),
    ]))
    body.add_widget(section("Manage"))
    speaker_off = getattr(room, "speaker_off", False)
    lock_on = M.app().store.d.get("room_lock", {}).get(str(room.rid))
    body.add_widget(grid([
        ("ic_onmic", "On-mic list", lambda: onmic_list(room)),
        ("ic_sound_off" if speaker_off else "ic_sound", "Sound", lambda: toggle_speaker(room)),
        ("ic_invite", "Invite", lambda: invite(room)),
        ("ic_lock" if lock_on else "ic_unlock", "Room lock", lambda: room_lock(room)),
        ("ic_admin", "Administrator", lambda: admins(room)),
        ("ic_black", "Blacklist", lambda: blacklist(room)),
    ]))
    box.add_widget(M.scroll(body))
    mv.open()


def lucky_box(room):
    """Free Lucky Box: once every 4 hours, no coins needed (no betting)."""
    import time as _t
    s = M.app().store
    last = s.d.get("lucky_box_t", 0)
    if _t.time() - last < 4 * 3600:
        mins = int((4 * 3600 - (_t.time() - last)) // 60)
        M.toast("Free Lucky Box opens again in %dh %dm" % (mins // 60, mins % 60))
        return
    s.d["lucky_box_t"] = _t.time()
    won = random.choice([10, 20, 30, 50])
    room.say_sys("%s opened a free Lucky Box: +%d coins" % (s["name"], won))
    try:
        M.games_free.reward(won, 5, "Free Lucky Box")
    except Exception:
        s.add_free(won)


def start_pk(room):
    ppl = [x for x in room.seats if x.user]
    if len(ppl) < 2:
        M.toast("PK needs at least 2 people on mic")
        return
    a, b = random.sample(ppl, 2)
    room.say_sys("PK started: %s  vs  %s - 60 seconds, most gifts wins!" % (
        a.user, b.user))
    sa, sb = a.hearts, b.hearts

    def end(dt):
        da, db = a.hearts - sa, b.hearts - sb
        if da == db:
            room.say_sys("PK was a draw (%d - %d)" % (da, db))
        else:
            w = a if da > db else b
            room.say_sys("PK winner: %s  (%d - %d)" % (w.user, max(da, db), min(da, db)))
    Clock.schedule_once(end, 60)


def next_wallpaper(room):
    s = M.app().store
    i = (WALLPAPERS.index(s.d.get("wallpaper", WALLPAPERS[0])) + 1) % len(WALLPAPERS) \
        if s.d.get("wallpaper") in WALLPAPERS else 1
    s.d["wallpaper"] = WALLPAPERS[i]
    s.save()
    apply_wallpaper(room)
    M.toast("Wallpaper changed (%d/%d)" % (i + 1, len(WALLPAPERS)), M.C.mint)


def apply_wallpaper(room):
    st = M.app().store
    wp = st.d.get("wallpaper", DEFAULT_WALL)
    if wp in OLD_PLAIN:
        wp = DEFAULT_WALL
    if wp.startswith("/"):                         # own picture: paid days over -> back to default
        import time as _t
        if st.d.get("wall_until", 0) < _t.time():
            wp = DEFAULT_WALL
            st.d["wallpaper"] = wp
            st.save()
    try:
        room._bg.source = wp if wp.startswith("/") else M.A + wp
    except Exception:
        pass


def room_theme(room):
    names = list(M.THEMES.keys())
    s = M.app().store
    cur = s["theme"] if s["theme"] in names else names[0]
    nxt = names[(names.index(cur) + 1) % len(names)]
    s["theme"] = nxt
    M.C.apply(nxt)
    room.build()
    M.toast("Theme: %s" % nxt, M.C.mint)


def onmic_list(room):
    ppl = [x for x in room.seats if x.user]
    mv, box = M.sheet("On mic (%d)" % len(ppl), 0.5)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    for st in ppl:
        row = M.Btn("Seat %d   -   %s   -   <3 %s" % (st.n, st.user, M.fmt(st.hearts)),
                    M.C.soft, M.C.text, 13, height=dp(44))
        row.bind(on_release=lambda *a, st=st: (mv.dismiss(), room.open_profile(st)
                                                 if st is not room.my_seat else None))
        lst.add_widget(row)
    if not ppl:
        lst.add_widget(M.Text("Nobody on mic yet", 13, M.C.sub, size_hint_y=None,
                              height=dp(40)))
    box.add_widget(M.scroll(lst))
    mv.open()


def toggle_speaker(room):
    room.speaker_off = not getattr(room, "speaker_off", False)
    if room.real_voice():
        try:
            room.voice.speaker(not room.speaker_off)
        except Exception:
            pass
    M.toast("Room sound off" if room.speaker_off else "Room sound on")


def owner_only(room):
    if not room.is_owner():
        M.toast("Only the room owner can do this", M.C.red)
        return False
    return True


def room_lock(room):
    if not owner_only(room):
        return
    s = M.app().store
    d = s.d.setdefault("room_lock", {})
    k = str(room.rid)
    d[k] = not d.get(k)
    s.save()
    room.say_sys("Room %s" % ("locked - new people can't join" if d[k] else "unlocked"))


def admins(room):
    """Room staff: up to 6 supervisors and up to 200 admins (owner only)."""
    if not owner_only(room):
        return
    s = M.app().store
    sup = s.d.setdefault("admins", {}).setdefault(str(room.rid), [])          # supervisors (max 6)
    adm = s.d.setdefault("room_admins", {}).setdefault(str(room.rid), [])     # admins (max 200)
    ppl = [x for x in room.seats if x.user and x is not room.my_seat]
    mv, box = M.sheet("Administrator", 0.7)
    box.add_widget(M.Text("Supervisors: %d / 6     Admins: %d / 200" % (len(sup), len(adm)), 13, M.C.sub,
                          size_hint_y=None, height=dp(26)))

    def flip(lst, nm, cap, label):
        if nm in lst:
            lst.remove(nm)
            room.say_sys("%s is no longer %s" % (nm, label))
        else:
            if len(lst) >= cap:
                M.toast("Only %d %ss allowed - remove one first" % (cap, label), M.C.red)
                return
            lst.append(nm)
            room.say_sys("%s is now %s" % (nm, label))
        s.save()
        mv.dismiss()
        admins(room)

    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    col.bind(minimum_height=col.setter("height"))
    add = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    ti = TextInput(hint_text="Name or ID to add as admin", multiline=False, font_size=dp(14),
                   background_color=(1, 1, 1, 0.08), foreground_color=(1, 1, 1, 1))
    ab = M.Btn("Add admin", M.C.main, M.C.white, 13, size_hint_x=None, width=dp(100), height=dp(44))
    ab.bind(on_release=lambda *a: ti.text.strip() and flip(adm, ti.text.strip(), 200, "admin"))
    add.add_widget(ti)
    add.add_widget(ab)
    col.add_widget(add)
    names = []
    for st in ppl:
        names.append(st.user)
    for nm in adm + sup:
        if nm not in names:
            names.append(nm)
    for nm in names:
        r = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        tag = ("[Sup] " if nm in sup else "") + ("[Admin] " if nm in adm else "")
        r.add_widget(M.Text(tag + nm, 14, M.C.text, wrap=False, shorten=True))
        b1 = M.Btn("Supervisor", M.C.main if nm in sup else M.C.soft, M.C.white if nm in sup else M.C.text, 12,
                   size_hint_x=None, width=dp(96), height=dp(40))
        b1.bind(on_release=lambda *a, nm=nm: flip(sup, nm, 6, "supervisor"))
        b2 = M.Btn("Admin", M.C.two if nm in adm else M.C.soft, M.C.white if nm in adm else M.C.text, 12,
                   size_hint_x=None, width=dp(76), height=dp(40))
        b2.bind(on_release=lambda *a, nm=nm: flip(adm, nm, 200, "admin"))
        r.add_widget(b1)
        r.add_widget(b2)
        col.add_widget(r)
    if not names:
        col.add_widget(M.Text("No one else on mic - add an admin by name or ID above", 13, M.C.sub,
                              size_hint_y=None, height=dp(40)))
    box.add_widget(M.scroll(col))
    mv.open()


def black(room):
    return M.app().store.d.setdefault("blacklist", {}).setdefault(str(room.rid), [])


def add_black(room, seat):
    if not owner_only(room):
        return
    nm = seat.user
    if nm not in black(room):
        black(room).append(nm)
    M.app().store.save()
    seat.set_user(None)
    room.say_sys("%s added to blacklist" % nm)


def blacklist(room):
    if not owner_only(room):
        return
    lst = black(room)
    mv, box = M.sheet("Blacklist (%d)" % len(lst), 0.5)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    col.bind(minimum_height=col.setter("height"))
    for nm in list(lst):
        b = M.Btn("%s   -   remove" % nm, M.C.soft, M.C.text, 14, height=dp(44))
        b.bind(on_release=lambda *a, nm=nm: (lst.remove(nm), M.app().store.save(),
                                             mv.dismiss(), M.toast("%s removed from blacklist" % nm)))
        col.add_widget(b)
    if not lst:
        col.add_widget(M.Text("Blacklist is empty. Add from someone's profile.", 13,
                              M.C.sub, size_hint_y=None, height=dp(40)))
    box.add_widget(M.scroll(col))
    mv.open()


def open_inbox(room, to_uid=""):
    """Messages: inbox + send. Without a follow only ONE message can be sent to a person."""
    if to_uid:                                   # a person was picked: open the real chat
        import chat_tab
        return chat_tab.open_thread(to_uid)
    s = M.app().store
    mv, box = M.sheet("Messages", 0.78)
    note = s.d.get("notice")
    if note:
        box.add_widget(M.Text("[b]Owner notice[/b]  %s" % note, 13, size_hint_y=None, height=dp(40)))
    box.add_widget(M.Text("Your ID: %s   |   Without follow only 1 message is allowed" % s["uid"], 12,
                          M.C.sub, size_hint_y=None, height=dp(30)))
    to = TextInput(hint_text="Which ID", text=str(to_uid), multiline=False, input_filter="int",
                   size_hint_y=None, height=dp(44), background_color=M.rgba(M.C.soft),
                   foreground_color=M.rgba(M.C.text))
    box.add_widget(to)
    msg = TextInput(hint_text="Write a message...", multiline=False, size_hint_y=None, height=dp(44),
                    background_color=M.rgba(M.C.soft), foreground_color=M.rgba(M.C.text))
    box.add_widget(msg)
    send = M.Btn("Send", M.C.main)
    box.add_widget(send)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    box.add_widget(M.scroll(lst))

    def load():
        def done(r, e):
            lst.clear_widgets()
            if e or r is None:
                lst.add_widget(M.Text("Inbox did not load", 12, M.C.sub, size_hint_y=None, height=dp(24)))
                return
            if not r:
                lst.add_widget(M.Text("No new messages.", 12, M.C.sub, size_hint_y=None,
                                      height=dp(24)))
            for m_ in (r if isinstance(r, list) else []):
                if not isinstance(m_, dict):
                    continue
                lst.add_widget(M.Text("[b]%s[/b] (ID %s): %s" % (m_.get("from_name") or "?",
                                                                m_.get("from"), m_.get("text")),
                                      13, size_hint_y=None))
        M._bg_call(s.dm_inbox, done)

    def do_send(*a):
        if not to.text.strip() or not msg.text.strip():
            return

        def done(r, e):
            if e or r is None:
                M.toast("Server not found", M.C.red)
            elif r.get("ok"):
                msg.text = ""
                M.toast("Message sent", M.C.mint)
            else:
                M.toast(r.get("error") or "Not sent", M.C.red)
        M._bg_call(lambda: s.dm_send(to.text.strip(), msg.text.strip()), done)
    send.bind(on_release=do_send)
    mv.open()
    load()


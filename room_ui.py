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

WALLPAPERS = ["room_moon.jpg", "bg_sunset.jpg", "bg_aurora.jpg", "bg_galaxy.jpg", "bg_city.jpg",
              "bg_forest.jpg", "room_bg.jpg", "bg_palace.jpg", "bg_jungle.jpg", "bg_dragon.jpg",
              "bg_stadium.jpg"]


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


def grid_item(pic, txt, fn, pic_size=dp(54)):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=pic_size + dp(36),
                    spacing=dp(2))
    row = BoxLayout(size_hint_y=None, height=pic_size)
    row.add_widget(Label())
    row.add_widget(icon(pic, pic_size, fn))
    row.add_widget(Label())
    box.add_widget(row)
    box.add_widget(_label(txt))
    return box


def section(title):
    return M.Text("[b]%s[/b]" % title, 13, M.C.sub, halign="center", size_hint_y=None,
                  height=dp(26))


def dark_sheet(title, h):
    mv, box = M.sheet(title, h)
    return mv, box


# --------------------------------------------------------------- bottom bar
def bottom_bar(room):
    """Chat row (hidden until the chat icon is pressed) + the round icon bar."""
    outer = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(62))
    inp_row = BoxLayout(size_hint_y=None, height=0, opacity=0, spacing=dp(6))
    room.inp = TextInput(hint_text="Kuch likhein...", multiline=False, font_size=dp(15),
                         background_color=M.rgba(M.C.soft), foreground_color=M.rgba(M.C.text),
                         padding=(dp(12), dp(12)), cursor_color=M.rgba(M.C.main))
    room.inp.bind(on_text_validate=lambda *a: room.send_text())
    inp_row.add_widget(room.inp)
    send = M.Btn("Bhejo", M.C.main, size=13, size_hint=(None, None), width=dp(70),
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
        M.toast("Pehle kisi seat (mic) par baithein")
        return
    room.muted = not getattr(room, "muted", False)
    if room.real_voice():
        try:
            room.voice.mute(room.muted)
        except Exception:
            pass
    refresh_mic(room)
    M.toast("Mic band" if room.muted else "Mic on", M.C.red if room.muted else M.C.mint)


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
        title = "Seat %d (aap)" % seat.n
        opts.append(("Mic chhoro", M.C.red, lambda: room.leave_mic()))
        opts.append(("Mic band karo" if not getattr(room, "muted", False) else "Mic kholo",
                     M.C.two, lambda: toggle_mute(room)))
        opts.append(("Emoji bhejo", M.C.main, lambda: open_emoji_panel(room)))
    else:
        title = "Seat %d" % seat.n
        is_locked = seat.n in locked(room)
        if is_locked and not owner:
            M.toast("Ye seat owner ne band ki hui hai", M.C.red)
            return
        if room.my_seat is None:
            opts.append(("Mic par baitho", M.C.mint, lambda: room.take_seat(seat)))
        else:
            opts.append(("Is seat par jao", M.C.mint, lambda: room.take_seat(seat)))
        if owner:
            opts.append(("Seat kholo" if is_locked else "Seat band karo (lock)", M.C.two,
                         lambda: toggle_lock(room, seat)))
        opts.append(("Kisi ko bulao (invite)", M.C.main, lambda: invite(room)))
    mv, box = M.sheet(title, 0.18 + 0.075 * len(opts))
    for txt, col, fn in opts:
        b = M.Btn(txt, col, size=15, height=dp(48))
        b.bind(on_release=lambda *a, f=fn: (mv.dismiss(), f()))
        box.add_widget(b)
    mv.open()


def toggle_lock(room, seat):
    lst = locked(room)
    if seat.n in lst:
        lst.remove(seat.n)
        M.toast("Seat %d khul gayi" % seat.n, M.C.mint)
    else:
        lst.append(seat.n)
        M.toast("Seat %d band" % seat.n)
    M.app().store.save()
    paint_locks(room)


def paint_locks(room):
    lst = locked(room)
    for st in getattr(room, "seats", []):
        if st.user is None:
            st.pic.source = M.A + ("ic_lock.png" if st.n in lst else "seat_gold.png")


def invite(room):
    try:
        Clipboard.copy("Meri room mein aao! Room ID: %s" % room.rid)
        M.toast("Room ID copy ho gayi - dosto ko bhej dein", M.C.mint)
    except Exception:
        M.toast("Room ID: %s" % room.rid)


# --------------------------------------------------------------- emoji panel
def open_emoji_panel(room):
    if room.my_seat is None:
        M.toast("Pehle kisi seat (mic) par baithein")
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
        room.say_sys("%s ne dice phenka: %d" % (name, n))
        done()

    def dice3():
        ns = [random.randint(1, 6) for _ in range(3)]
        room.my_seat.show_emoji(M.A + "dice_%d.png" % ns[0])
        room.say_sys("%s ne 3 dice phenke: %s  (kul %d)" % (name, " ".join(map(str, ns)), sum(ns)))
        done()

    def lucky_no():
        n = random.randint(0, 99)
        room.my_seat.show_emoji(M.A + "ball.png")
        room.say_sys("%s ka lucky number: %02d" % (name, n))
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
    mv, box = M.sheet("Menu", 0.78)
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
        ("bd_video", "Video", lambda: M.toast("Video room jald aa raha hai")),
        ("bd_player", "Super Player", lambda: M.games3.fruit_wheel()),
        ("ic_music", "Music", lambda: M.toast("Music player jald aa raha hai")),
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
    s = M.app().store
    price = 100
    if not s.spend(price):
        M.toast("Lucky Box ke liye 100 coins chahiye", M.C.red)
        return
    won = random.choice([0, 20, 50, 80, 100, 150, 200, 500])
    if won:
        s.add(won)
    room.say_sys("%s ne Lucky Box khola: %s" % (
        s["name"], ("%d coins jeete!" % won) if won else "khaali nikla"))
    M.toast(("+%d coins" % won) if won else "Is baar kuch nahi", M.C.mint if won else None)


def start_pk(room):
    ppl = [x for x in room.seats if x.user]
    if len(ppl) < 2:
        M.toast("PK ke liye kam se kam 2 log mic par hon")
        return
    a, b = random.sample(ppl, 2)
    room.say_sys("PK shuru: %s  vs  %s - 60 second, jis ko zyada gift milein woh jeete!" % (
        a.user, b.user))
    sa, sb = a.hearts, b.hearts

    def end(dt):
        da, db = a.hearts - sa, b.hearts - sb
        if da == db:
            room.say_sys("PK barabar raha (%d - %d)" % (da, db))
        else:
            w = a if da > db else b
            room.say_sys("PK jeeta: %s  (%d - %d)" % (w.user, max(da, db), min(da, db)))
    Clock.schedule_once(end, 60)


def next_wallpaper(room):
    s = M.app().store
    i = (WALLPAPERS.index(s.d.get("wallpaper", WALLPAPERS[0])) + 1) % len(WALLPAPERS) \
        if s.d.get("wallpaper") in WALLPAPERS else 1
    s.d["wallpaper"] = WALLPAPERS[i]
    s.save()
    apply_wallpaper(room)
    M.toast("Wallpaper badal gaya (%d/%d)" % (i + 1, len(WALLPAPERS)), M.C.mint)


def apply_wallpaper(room):
    wp = M.app().store.d.get("wallpaper", WALLPAPERS[0])
    try:
        room._bg.source = M.A + wp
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
    mv, box = M.sheet("Mic par (%d)" % len(ppl), 0.5)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    for st in ppl:
        row = M.Btn("Seat %d   -   %s   -   <3 %s" % (st.n, st.user, M.fmt(st.hearts)),
                    M.C.soft, M.C.text, 13, height=dp(44))
        row.bind(on_release=lambda *a, st=st: (mv.dismiss(), room.open_profile(st)
                                                 if st is not room.my_seat else None))
        lst.add_widget(row)
    if not ppl:
        lst.add_widget(M.Text("Abhi koi mic par nahi", 13, M.C.sub, size_hint_y=None,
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
    M.toast("Room ki awaaz band" if room.speaker_off else "Room ki awaaz on")


def owner_only(room):
    if not room.is_owner():
        M.toast("Ye sirf room ka owner kar sakta hai", M.C.red)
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
    room.say_sys("Room %s" % ("lock ho gaya - naye log nahi aa sakte" if d[k] else "khul gaya"))


def admins(room):
    if not owner_only(room):
        return
    s = M.app().store
    lst = s.d.setdefault("admins", {}).setdefault(str(room.rid), [])
    ppl = [x for x in room.seats if x.user and x is not room.my_seat]
    mv, box = M.sheet("Administrator", 0.55)
    box.add_widget(M.Text("Mic par kisi ko admin banayein / hatayein", 13, M.C.sub,
                          size_hint_y=None, height=dp(30)))
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    col.bind(minimum_height=col.setter("height"))
    for st in ppl:
        on = st.user in lst
        b = M.Btn(("[Admin]  " if on else "") + st.user, M.C.main if on else M.C.soft,
                  M.C.white if on else M.C.text, 14, height=dp(44))

        def flip(*a, nm=st.user):
            if nm in lst:
                lst.remove(nm)
                room.say_sys("%s ab admin nahi" % nm)
            else:
                lst.append(nm)
                room.say_sys("%s ko admin bana diya" % nm)
            s.save()
            mv.dismiss()
        b.bind(on_release=flip)
        col.add_widget(b)
    if not ppl:
        col.add_widget(M.Text("Mic par koi aur nahi", 13, M.C.sub, size_hint_y=None,
                              height=dp(40)))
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
    room.say_sys("%s ko blacklist kar diya" % nm)


def blacklist(room):
    if not owner_only(room):
        return
    lst = black(room)
    mv, box = M.sheet("Blacklist (%d)" % len(lst), 0.5)
    col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    col.bind(minimum_height=col.setter("height"))
    for nm in list(lst):
        b = M.Btn("%s   -   hatao" % nm, M.C.soft, M.C.text, 14, height=dp(44))
        b.bind(on_release=lambda *a, nm=nm: (lst.remove(nm), M.app().store.save(),
                                             mv.dismiss(), M.toast("%s blacklist se hata" % nm)))
        col.add_widget(b)
    if not lst:
        col.add_widget(M.Text("Blacklist khaali hai. Kisi ki profile se add karein.", 13,
                              M.C.sub, size_hint_y=None, height=dp(40)))
    box.add_widget(M.scroll(col))
    mv.open()


def open_inbox(room, to_uid=""):
    """Messages: inbox + send. Without a follow only ONE message can be sent to a person."""
    s = M.app().store
    mv, box = M.sheet("Messages", 0.78)
    note = s.d.get("notice")
    if note:
        box.add_widget(M.Text("[b]Owner notice[/b]  %s" % note, 13, size_hint_y=None, height=dp(40)))
    box.add_widget(M.Text("Aap ki ID: %s   |   Bina follow ke sirf 1 message jata hai" % s["uid"], 12,
                          M.C.sub, size_hint_y=None, height=dp(30)))
    to = TextInput(hint_text="Kis ID ko", text=str(to_uid), multiline=False, input_filter="int",
                   size_hint_y=None, height=dp(44), background_color=M.rgba(M.C.soft),
                   foreground_color=M.rgba(M.C.text))
    box.add_widget(to)
    msg = TextInput(hint_text="Message likhein...", multiline=False, size_hint_y=None, height=dp(44),
                    background_color=M.rgba(M.C.soft), foreground_color=M.rgba(M.C.text))
    box.add_widget(msg)
    send = M.Btn("Bhejo", M.C.main)
    box.add_widget(send)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    lst.bind(minimum_height=lst.setter("height"))
    box.add_widget(M.scroll(lst))

    def load():
        def done(r, e):
            lst.clear_widgets()
            if e or r is None:
                lst.add_widget(M.Text("Inbox load nahi hua", 12, M.C.sub, size_hint_y=None, height=dp(24)))
                return
            if not r:
                lst.add_widget(M.Text("Koi naya paigham nahi.", 12, M.C.sub, size_hint_y=None,
                                      height=dp(24)))
            for m_ in r:
                lst.add_widget(M.Text("[b]%s[/b] (ID %s): %s" % (m_.get("from_name") or "?",
                                                                m_.get("from"), m_.get("text")),
                                      13, size_hint_y=None))
        M._bg_call(s.dm_inbox, done)

    def do_send(*a):
        if not to.text.strip() or not msg.text.strip():
            return

        def done(r, e):
            if e or r is None:
                M.toast("Server nahi mila", M.C.red)
            elif r.get("ok"):
                msg.text = ""
                M.toast("Message bhej diya", M.C.mint)
            else:
                M.toast(r.get("error") or "Nahi gaya", M.C.red)
        M._bg_call(lambda: s.dm_send(to.text.strip(), msg.text.strip()), done)
    send.bind(on_release=do_send)
    mv.open()
    load()


import os
os.environ.setdefault("KIVY_METRICS_FONTSCALE", "0.85")  # smaller, normal app text (not big)
# Voice Chat App - first build (design + rooms + gifts + coins + SVIP + family + games).
# Real voice between phones comes later with a voice service (e.g. Agora).
import random
import sys
import traceback
import time

import games2
import games3
import room_ui
import music
import voice

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from data import (EMOJIS, FAMILY_REWARDS, FRAMES, GIF_FRAMES, GIF_GIFTS, GIF_SVIP, GIFTS,
                  LUCKY_GIFTS, PACKS, SVIP_NEED, SVIP_PERKS, TASKS, Store)
from ui import (THEMES, Bar, Btn, C, Card, Dot, SpinImage, Text, Tile, fmt, hexc,
                rgba, round_bg)

A = "assets/"
Window.softinput_mode = "below_target"      # keyboard never hides the text box
BOTS = [("Sara", 1), ("Ali", 3), ("Hina", 0), ("Bilal", 2)]


def app():
    return App.get_running_app()


def scroll(child):
    sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
    child.size_hint_y = None
    child.bind(minimum_height=child.setter("height"))
    sv.add_widget(child)
    return sv


def vbox(**kw):
    kw.setdefault("orientation", "vertical")
    kw.setdefault("spacing", dp(10))
    kw.setdefault("padding", dp(14))
    return BoxLayout(**kw)


def toast(msg, color=None):
    root = app().root
    lab = Text(msg, 14, C.white, bold=True, halign="center", wrap=False,
               size_hint=(None, None), padding=(dp(18), dp(10)))
    lab.texture_update()
    lab.size = (min(Window.width - dp(40), lab.texture_size[0] + dp(36)), dp(44))
    lab.pos = ((Window.width - lab.width) / 2, dp(110))
    round_bg(lab, rgba(color or C.text, 0.9), dp(22))
    root.add_widget(lab)
    Clock.schedule_once(lambda dt: Animation(opacity=0, d=0.4).start(lab), 1.8)
    Clock.schedule_once(lambda dt: root.remove_widget(lab), 2.3)


OWNER_FONT = "assets/Anton-Regular.ttf"


def owner_name_markup(size=None):
    """The owner's name: big, bold SHUT UP in the Anton font, gold."""
    sz = ("[size=%dsp]" % size) if size else ""
    return "[font=%s]%s[color=ffc93c]SHUT UP[/color]%s[/font]" % (OWNER_FONT, sz, "[/size]" if size else "")


# name colour that shows who someone is (app staff colour wins over room admin/supervisor)
ROLE_HEX = {"super admin": "33f0ff", "manager": "ffa033", "admin": "9dff5c", "official": "5c95ff", "cs": "ff6fb8"}


def role_name(name, role="", room=None):
    r = str(role or "").lower()
    col = ROLE_HEX.get(r)
    if not col and room is not None:
        try:
            st = app().store.d
            rid = str(getattr(room, "rid", ""))
            if name in st.get("admins", {}).get(rid, []):
                col = "c58cff"            # room supervisor: purple
            elif name in st.get("room_admins", {}).get(rid, []):
                col = "3cf0b0"            # room admin: mint
        except Exception:
            pass
    return "[color=%s]%s[/color]" % (col, name) if col else name


def name_markup(name, store):
    """Colored name for SVIP 1+."""
    if "".join(ch for ch in str(name).lower() if ch.isalpha()) == "shutup":
        return owner_name_markup()
    if store.has("Colored name"):
        return "[color=%s]%s[/color]" % (hexc(C.main), name)
    return name


def sheet(title, height=0.72):
    """A white panel that slides up from the bottom."""
    full = height >= 1
    mv = ModalView(size_hint=(1 if full else 0.97, height), background="",
                   background_color=(0.2, 0.15, 0.3, 0.25), auto_dismiss=not full)
    if full:                                   # games: whole screen
        mv.pos_hint = {"x": 0, "y": 0}
    box = vbox(spacing=dp(10), padding=(dp(14), dp(12)))
    round_bg(box, C.panel, 0 if full else dp(26))
    head = BoxLayout(size_hint_y=None, height=dp(36))
    head.add_widget(Text("[b]%s[/b]" % title, 18))
    close = Btn("x", C.soft, C.text, size=16, size_hint=(None, None), width=dp(36), height=dp(36))
    close.bind(on_release=lambda *a: mv.dismiss())
    head.add_widget(close)
    box.add_widget(head)
    mv.add_widget(box)
    return mv, box


# =====================================================================
#  ROOM
# =====================================================================
class _GlowProxy:
    """seat.ring._c.rgba = colour  ->  coloured glow behind the seat; green = speaking."""

    def __init__(self, seat, color):
        self.seat, self.c = seat, color

    @property
    def rgba(self):
        return self.c.rgba

    @rgba.setter
    def rgba(self, v):
        v = tuple(v)
        speaking = all(abs(v[i] - C.mint[i]) < 0.02 for i in range(3))   # mint = talking
        self.c.rgba = (v[0], v[1], v[2], 0.0 if self.seat.user is None else 0.55)
        self.seat.speak(speaking and self.seat.user is not None)


class Seat(BoxLayout):
    """One fixed mic seat: 3D disc with gold bevel, chair icon, number, heart pill.
    Everything is centred by layout (pos_hint), so seats never drift or overlap."""

    def __init__(self, room, n, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(116),
                         spacing=dp(1), **kw)
        self.room, self.n, self.user, self.hearts = room, n, None, 0
        self.speaking = False
        self.holder = FloatLayout(size_hint_y=None, height=dp(80))
        mid = {"center_x": 0.5, "center_y": 0.5}
        self.floor = Dot((0, 0, 0, 0), size_hint=(None, None), size=(dp(50), dp(9)),   # no dark oval under the seat
                         pos_hint={"center_x": 0.5, "center_y": 0.07})
        self.ring = Dot(C.soft, size_hint=(None, None), size=(dp(76), dp(76)), pos_hint=mid)
        self.ring._c = _GlowProxy(self, self.ring._c)
        self.ring._c.rgba = (1, 1, 1, 0)
        self.wave = Image(source=A + "ring_wave.png", size_hint=(None, None),
                          size=(dp(64), dp(64)), pos_hint=mid, opacity=0)
        self.disc = Image(source=self._skin(False), size_hint=(None, None),
                          size=(dp(54), dp(54)), pos_hint={"center_x": 0.5, "center_y": 0.55})
        from kivy.uix.image import AsyncImage as _AI
        self.pic = _AI(source=A + "seat_gold.png", size_hint=(None, None), fit_mode="cover",
                       size=(dp(32), dp(32)), pos_hint={"center_x": 0.5, "center_y": 0.5})
        try:                                   # DP is always a perfect circle
            from look4 import make_round
            make_round(self.pic)
        except Exception:
            pass
        self.emo = Image(source=A + "emo_smile.png", size_hint=(None, None),
                         size=(dp(42), dp(42)), opacity=0,
                         pos_hint={"center_x": 0.82, "center_y": 0.85})
        self.frame = Image(source=A + "frame_silver.png", size_hint=(None, None),
                           size=(dp(86), dp(86)), opacity=0, pos_hint=mid)
        self.fxov = Image(source=A + "fx_sparkle.zip", anim_delay=1 / 15.0, size_hint=(None, None),
                          size=(dp(96), dp(96)), opacity=0, pos_hint=mid, fit_mode="fill")
        self.halo = SpinImage(source=A + "halo.png", size_hint=(None, None),
                              size=(dp(80), dp(80)), opacity=0, pos_hint=mid)
        for w in (self.floor, self.ring, self.halo, self.wave, self.disc, self.pic,
                  self.frame, self.fxov, self.emo):
            self.holder.add_widget(w)
        self.add_widget(self.holder)
        self.name = Text(str(n), 11, C.white, halign="center", wrap=False,
                         size_hint_y=None, height=dp(15), shorten=True)
        self.add_widget(self.name)
        pill = FloatLayout(size_hint_y=None, height=dp(17))
        self.pill = BoxLayout(size_hint=(None, None), size=(dp(46), dp(16)), spacing=dp(2),
                              padding=(dp(5), 0), pos_hint={"center_x": 0.5, "center_y": 0.5})
        round_bg(self.pill, (0.08, 0.06, 0.16, 0.85), dp(8))
        self.pill.add_widget(Image(source=A + "heart_pink.png", size_hint=(None, 1),
                                   width=dp(11)))
        self.heart = Text("0", 10, C.white, halign="left", wrap=False)
        self.pill.add_widget(self.heart)
        pill.add_widget(self.pill)
        self.add_widget(pill)

    def _skin(self, on):
        sk = app().store.d.get("seat_skin", "armchair")
        if sk in ("gold", "glassmic", "armchair") and not on:
            sk = "glass"             # default empty seat: shiny glass mic ball (the old round gold chair looked fake)
        if not on and getattr(self, "n", 0) == 1:
            sk = "throne"            # seat NO.1 = the host's royal throne
        if sk == "glass" and on:
            sk = "armchair"
        return A + "seatskin_%s%s.png" % (sk, "_on" if on else "")

    def refresh_skin(self):
        self.disc.source = self._skin(self.user is not None)
        self.disc.opacity = 0 if self.user is not None else 1     # the round DP alone, no chair edges around it
        # the armchair / throne pictures already contain the chair: hide the extra chair icon
        sk = self.disc.source
        self.pic.opacity = 0 if (self.user is None and ("armchair" in sk or "throne" in sk or "glass" in sk)) else 1

    def _place(self, *a):          # kept for older callers; layout does the centring now
        pass

    def speak(self, on):
        """Glowing waves spread out from a seat while its owner talks."""
        if on == self.speaking:
            return
        self.speaking = on
        Animation.cancel_all(self.wave)
        if on:
            self.wave.size = (dp(62), dp(62))
            self.wave.opacity = 0.9
            a = Animation(size=(dp(96), dp(96)), opacity=0, d=0.9, t="out_quad") + \
                Animation(size=(dp(62), dp(62)), opacity=0.9, d=0.01)
            a.repeat = True
            a.start(self.wave)
        else:
            self.wave.opacity = 0

    # A seat changes only on a real tap that started AND ended on this seat
    # (scrolling the room or a touch that slides from elsewhere does nothing).
    def on_touch_down(self, t):
        if self.collide_point(*t.pos):
            t.ud["seat_down"] = (self, t.pos)
        return super().on_touch_down(t)

    def on_touch_up(self, t):
        start = t.ud.get("seat_down")
        if start and start[0] is self and self.collide_point(*t.pos) and \
                abs(t.pos[0] - start[1][0]) < dp(12) and abs(t.pos[1] - start[1][1]) < dp(12):
            t.ud["seat_down"] = None
            self.room.seat_tapped(self)
            return True
        return super().on_touch_up(t)

    def set_user(self, user, svip=0, me=False, role=""):
        self.user = user
        if user is None:
            self.pic.source = A + "seat_gold.png"
            self.pic.size = (dp(32), dp(32))
            self.ring._c.rgba = (1, 1, 1, 0)
            self.name.text = str(self.n)
            self.frame.opacity = 0
            self.fxov.opacity = 0
            self.halo.opacity = 0
            self.speak(False)
        else:
            self.halo.opacity = 0.9 if svip >= 1 else 0
            if me:
                try:
                    import social as _so
                    self.pic.source = _so.avatar_src(app().store)
                except Exception:
                    self.pic.source = A + "avatar.png"
            else:
                _u = getattr(self, "uid", "") or ""
                _inf = {}
                try:
                    _inf = self.room.voice.names.get(int(_u)) or {}
                except Exception:
                    pass
                try:
                    import social as _so
                    self.pic.source = _so.pic_url(_u, _inf.get("pv")) or (A + "avatar.png")
                except Exception:
                    self.pic.source = A + "avatar.png"
            self.pic.size = (dp(56), dp(56))
            self.ring._c.rgba = rgba(C.gold if svip >= 1 else (C.main if me else C.two))
            _rm = getattr(self, "room", None) or getattr(app(), "room", None)
            _nm = role_name(user, app().store.d.get("role", "") if me else role, _rm)
            self.name.text = ("[b]%s[/b]" % _nm) if me else _nm
            fr = app().store.d.get("frame", "") if me else ""
            if not fr and svip >= 1:
                fr = "pulse_svip%d" % min(8, int(svip))      # SVIP's own moving crown frame
            elif not fr and me:
                try:
                    import look5
                    _v = look5.vip_lv(app().store)
                    if _v > 0:
                        fr = "pulse_vipx%d" % min(8, _v)      # VIP's moving winged frame
                except Exception:
                    pass
            if fr:
                self.frame.source = A + ("frame_%s.zip" if str(fr).startswith("pulse_") else "frame_%s.png") % fr
                self.frame.anim_delay = 1 / 12.0
                self.frame.opacity = 1
                big = str(fr).startswith("pulse_svip") or str(fr).startswith("pulse_vipx")
                # frame sized to the seat so neighbouring frames never touch each other
                self.frame.size = (dp(84), dp(84)) if big else (dp(78), dp(78))
                self.pic.size = (dp(48), dp(48)) if big else (dp(50), dp(50))
                self.halo.opacity = 0 if big else self.halo.opacity
                self.fxov.size = self.frame.size
                self.fxov.opacity = 0 if big else 1
            else:
                self.frame.opacity = 0
                self.fxov.opacity = 0
        self.refresh_skin()

    def add_hearts(self, n):
        self.hearts += n
        self.heart.text = fmt(self.hearts)

    def show_emoji(self, e):
        if not e.endswith(".zip"):                    # every emoji has an animated twin (emo_*.zip)
            base = e[:-4] if e.endswith(".png") else (e if e.startswith(A) else A + (e if e.startswith("emo_") else "emo_" + e))
            if os.path.exists(base + ".zip"):
                e = base + ".zip"
        if e.endswith(".zip"):
            self.emo.anim_delay = 0.1            # animated sticker (bear pack)
            self.emo.source = e
        else:
            self.emo.source = e if e.endswith(".png") else A + "emo_%s.png" % e
        Animation.cancel_all(self.emo)
        self.emo.opacity = 1
        self.emo.size = (dp(10), dp(10))
        big = dp(58) if e.endswith(".zip") else dp(46)
        a = Animation(size=(big, big), d=0.35, t="out_back") + \
            Animation(d=3.0 if e.endswith(".zip") else 2.0) + Animation(opacity=0, d=0.4)
        a.start(self.emo)


class RoomScreen(Screen):
    def __init__(self, **kw):
        super().__init__(name="room", **kw)
        with self.canvas.before:
            from kivy.graphics import Color as _C, Rectangle as _R
            _C(1, 1, 1, 1)
            self._bg = _R(source=A + "room_moon.jpg")
        self.bind(pos=lambda *a: setattr(self._bg, "pos", self.pos),
                  size=lambda *a: setattr(self._bg, "size", self.size))
        self.fx = FloatLayout()
        self.body = vbox(spacing=dp(8), padding=(dp(10), dp(10)))
        self.fx.add_widget(self.body)
        self.add_widget(self.fx)
        self.my_seat = None

    def open_room(self, title, rid, seats):
        self.title, self.rid, self.nseats = title, rid, seats
        if getattr(self, "voice", None) is None:
            self.voice = voice.RoomVoice(app().store)
        self.voice.leave()
        self.build()
        if self.voice.available():
            voice.ask_mic(lambda ok: self._voice_go(ok))

    def _voice_go(self, ok):
        if not ok:
            self.say_sys("No mic permission - you can listen but not speak.")
        self.voice.enter(self.rid)
        self.say_sys("Turning on live voice...")

    def real_voice(self):
        return getattr(self, "voice", None) is not None and self.voice.available()

    def voice_tick(self, dt):
        if not self.real_voice() or not self.voice.channel:
            return
        ppl = self.voice.people()
        self.voice.fetch_names([p[0] for p in ppl])
        taken = {}
        for uid, seat_no, vol in ppl:
            if (self.voice.names.get(uid) or {}).get("hidden"):
                continue                      # hidden owner: his seat looks empty to everyone
            if 1 <= seat_no <= len(self.seats):
                taken[seat_no] = (uid, vol)
        for st in self.seats:
            if st is self.my_seat:
                lv = self.voice.my_volume()
                st.ring._c.rgba = rgba(C.mint if lv > 12 else C.main)
                st.halo.opacity = 1 if lv > 12 else (0.9 if app().store.svip() else 0)
                continue
            if st.n in taken:
                uid, vol = taken[st.n]
                info = self.voice.names.get(uid) or {}
                nm = info.get("name") or ("ID %s" % uid)
                sig = (nm, info.get("svip", 0), info.get("vip", 0), info.get("role", ""), info.get("pv", 0))
                if getattr(st, "real_uid", None) != uid or st.user != nm or getattr(st, "_sig", None) != sig:
                    st._sig = sig
                    st.uid = str(uid)
                    st.set_user(nm, info.get("svip", 0), role=info.get("role", ""))
                    st.real_uid = uid
                st.ring._c.rgba = rgba(C.mint if vol > 12 else (C.gold if info.get("svip") else C.two))
                st.halo.opacity = 1 if (vol > 12 or info.get("svip") or info.get("vip")) else 0
            elif getattr(st, "real_uid", None) is not None:
                st.set_user(None)
                st.real_uid = None
        try:
            if self.voice.ok:
                self.online_lbl.text = "ID: %s   |   online %d   |   awaaz ON" % (
                    self.rid, 1 + len(ppl))
            elif self.voice.status:
                self.online_lbl.text = "ID: %s   |   awaaz: %s" % (self.rid, self.voice.status[:30])
        except Exception:
            pass

    # ----- layout -----
    def build(self):
        s = app().store
        b = self.body
        b.clear_widgets()
        self.my_seat = None
        top = Card(size_hint_y=None, height=dp(64), padding=(dp(10), dp(8)))
        back = Btn("<", C.soft, C.text, 18, size_hint=(None, None), width=dp(42), height=dp(42))
        back.bind(on_release=lambda *a: app().go("home", "right"))
        top.add_widget(back)
        info = BoxLayout(orientation="vertical")
        title = self.title
        if s.has("Colored room name"):
            title = "[color=%s]%s[/color]" % (hexc(C.main), title)
        info.add_widget(Text("[b]%s[/b]" % title, 16, wrap=False, shorten=True))
        self.online_lbl = Text("ID: %s   |   online %d" % (
            self.rid, 1 if self.real_voice() else 1 + len(BOTS)), 11, C.sub, wrap=False)
        info.add_widget(self.online_lbl)
        top.add_widget(info)
        seats_btn = Btn("%d seats" % self.nseats, C.soft, C.text, 12,
                        size_hint=(None, None), width=dp(84), height=dp(38))
        seats_btn.bind(on_release=lambda *a: self.change_seats())
        top.add_widget(seats_btn)
        b.add_widget(top)

        rows = (self.nseats + 4) // 5
        grid = GridLayout(cols=5, spacing=(0, dp(2)), padding=(0, dp(4)),
                          size_hint_y=None, height=dp(118) * rows + dp(8))
        self.seats = []
        for i in range(self.nseats):
            st = Seat(self, i + 1)
            self.seats.append(st)
            grid.add_widget(st)
        if rows <= 3:                      # 15 seats: fixed in place, nothing moves
            b.add_widget(grid)
        else:                              # more seats: only up/down scrolling
            sv = ScrollView(do_scroll_x=False, bar_width=0, size_hint_y=None,
                            height=min(grid.height, Window.height * 0.42))
            sv.add_widget(grid)
            b.add_widget(sv)
        free = list(range(1, self.nseats))
        random.shuffle(free)
        if not self.real_voice():              # no real voice here: show demo people
            bl = room_ui.black(self)
            for (nm, lv), i in zip([x for x in BOTS if x[0] not in bl], free):
                self.seats[i].set_user(nm, lv)

        chat_card = BoxLayout(padding=dp(10))          # see-through: messages float on the room
        self.chat = BoxLayout(orientation="vertical", spacing=dp(4))
        self.chat_sv = scroll(self.chat)
        chat_card.add_widget(self.chat_sv)
        b.add_widget(chat_card)
        self.say_sys("Welcome to the room! Be kind and respect everyone.")
        if s.svip() >= 2 and not s.hidden():
            self.say_sys("SVIP%d %s joined the room!" % (s.svip(), s["name"]))

        b.add_widget(room_ui.bottom_bar(self))
        room_ui.apply_wallpaper(self)
        room_ui.paint_locks(self)
        Clock.unschedule(self.bot_tick)
        Clock.schedule_interval(self.bot_tick, 6)
        Clock.unschedule(self.voice_tick)
        Clock.schedule_interval(self.voice_tick, 0.5)
        Clock.unschedule(self.spin_halos)
        Clock.schedule_interval(self.spin_halos, 1 / 30.0)

    def open_room_games(self):
        games_free.open_room_games(self)

    def spin_halos(self, dt):
        for st in getattr(self, "seats", []):
            if st.halo.opacity > 0:
                st.halo.angle = (st.halo.angle - 2) % 360

    def on_leave(self, *a):
        if getattr(self, "minimized", False):
            return                       # minimized: stay on mic, voice keeps running
        Clock.unschedule(self.spin_halos)
        Clock.unschedule(self.bot_tick)
        Clock.unschedule(self.voice_tick)
        if getattr(self, "voice", None) is not None:
            self.voice.leave()

    def change_seats(self):
        if not self.is_owner():
            toast("Only the room owner can change seats")
            return
        opts = [15, 20, 30]
        n = opts[(opts.index(self.nseats) + 1) % 3] if self.nseats in opts else 15
        if n == 30 and not app().store.has("30-seat room"):
            toast("30 seats unlock at SVIP4")
            n = 15
        self.nseats = n
        app().store["seats"] = n
        if self.real_voice() and self.my_seat is not None:
            self.voice.sit(0)
        self.build()

    # ----- chat -----
    def add_line(self, markup, color=None):
        t = Text(markup, 14, color, size_hint_y=None)
        self.chat.add_widget(t)
        Clock.schedule_once(lambda dt: setattr(self.chat_sv, "scroll_y", 0), 0.05)

    def say_sys(self, msg):
        self.add_line("[color=%s][b]System:[/b] %s[/color]" % (hexc(C.two), msg))

    def send_text(self):
        msg = self.inp.text.strip()
        if not msg:
            return
        self.inp.text = ""
        s = app().store
        self.add_line("[b]%s:[/b] %s" % (name_markup(s["name"], s), msg))

    def bot_tick(self, dt):
        if self.real_voice():
            return
        if random.random() < 0.5:
            occupied = [x for x in self.seats if x.user and x is not self.my_seat]
            if occupied:
                st = random.choice(occupied)
                st.show_emoji(random.choice(EMOJIS))

    # ----- seats -----
    def seat_tapped(self, seat):
        room_ui.seat_menu(self, seat)

    def take_seat(self, seat):
        s = app().store
        if seat.user is not None:
            return
        was_on_mic = self.my_seat is not None
        if self.my_seat:
            self.my_seat.set_user(None)
        seat.set_user(s["name"], s.svip(), me=True)
        self.my_seat = seat
        # sitting down opens the mic; changing seat keeps your own mute.
        # Only you can unmute yourself - nobody else (owner, admin, supervisor) can.
        self.muted = bool(getattr(self, "muted", False)) if was_on_mic else False
        s.task("mic")
        if self.real_voice():
            self.voice.sit(seat.n)
        self.say_sys("%s took seat %d (mic)" % (s["name"], seat.n))
        room_ui.paint_locks(self)
        room_ui.refresh_mic(self)

    def leave_mic(self):
        if self.my_seat is None:
            return
        self.my_seat.set_user(None)
        self.my_seat = None
        if self.real_voice():
            self.voice.sit(0)
        self.say_sys("%s left the mic" % app().store["name"])
        room_ui.paint_locks(self)
        room_ui.refresh_mic(self)

    def open_profile(self, seat):
        mv, box = sheet(seat.user, 0.6)
        row = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        row.add_widget(Image(source=A + "avatar.png", size_hint_x=None, width=dp(70)))
        row.add_widget(Text("[b]%s[/b]\nSeat %d   |   <3 %s" % (seat.user, seat.n, fmt(seat.hearts)),
                            15))
        box.add_widget(row)
        g = Btn("Send gift", C.main)
        g.bind(on_release=lambda *a: (mv.dismiss(), self.open_gifts(seat)))
        box.add_widget(g)
        tid = str(getattr(seat, "uid", "") or "")
        if tid and tid != str(app().store["uid"]):
            fl = tid in app().store.d.get("following", [])
            fb = Btn("Unfollow" if fl else "Follow", C.two)

            def do_follow(*a):
                on = tid not in app().store.d.get("following", [])
                _bg_call(lambda: app().store.follow(tid, on),
                         lambda r, e: (toast("Followed" if on else "Unfollowed", C.mint)
                                       if r and r.get("ok") else toast("Server not found", C.red)))
                fb.text = "Unfollow" if on else "Follow"
            fb.bind(on_release=do_follow)
            box.add_widget(fb)
            mb = Btn("Send message", C.main)
            mb.bind(on_release=lambda *a: (mv.dismiss(), room_ui.open_inbox(self, tid)))
            box.add_widget(mb)
        if self.is_owner():
            k = Btn("Remove from mic (owner only)", C.two)
            k.bind(on_release=lambda *a: (mv.dismiss(), self.remove_from_mic(seat)))
            box.add_widget(k)
            bl = Btn("Blacklist (owner only)", C.red)
            bl.bind(on_release=lambda *a: (mv.dismiss(), room_ui.add_black(self, seat)))
            box.add_widget(bl)
        r = Btn("Complaint / Report", C.red)
        r.bind(on_release=lambda *a: (mv.dismiss(), self.report_user(seat)))
        box.add_widget(r)
        mv.open()

    # Only the room's owner can take someone else off the mic.
    def is_owner(self):
        return str(self.rid) == str(app().store["uid"])

    def is_supervisor(self):
        s = app().store
        return s["name"] in s.d.get("admins", {}).get(str(self.rid), [])

    def can_move_mics(self):
        """Owner and the 6 supervisors can change mics (remove / lock seats). Nobody can unmute anyone."""
        return self.is_owner() or self.is_supervisor()

    def protected(self, seat):
        """The room owner's and the app owner's (ID 143 / ShutUp) mic can't be touched by anyone."""
        nm = (seat.user or "")
        owner_name = self.title.split(" Room")[0] if getattr(self, "title", "") else ""
        return nm in ("ShutUp",) or (owner_name and nm == owner_name) or getattr(seat, "uid", "") in ("143",)

    def remove_from_mic(self, seat):
        if not self.can_move_mics():
            toast("Only the room owner or a supervisor can change mics", C.red)
            return
        if self.protected(seat):
            toast("Nobody can change the owner's mic", C.red)
            return
        name = seat.user
        seat.set_user(None)
        self.say_sys("%s removed %s from mic" % ("Owner" if self.is_owner() else "Supervisor", name))

    def report_user(self, seat):
        mv, box = sheet("Complaint: " + seat.user, 0.5)
        box.add_widget(Text("What's the problem? The owner can review and block the ID.", 13, C.sub,
                            size_hint_y=None))
        reasons = ["Gaali / badtameezi", "Bad picture / name", "Fraud / dhoka", "Harassment"]
        g = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(104))
        for rs in reasons:
            b = Btn(rs, C.soft, C.text, 12, height=dp(46))
            b.bind(on_release=lambda *a, rs=rs: send(rs))
            g.add_widget(b)
        box.add_widget(g)
        other = TextInput(hint_text="Or write your own...", size_hint_y=None, height=dp(70),
                          font_size=dp(14))
        box.add_widget(other)
        ok = Btn("Send", C.red)
        ok.bind(on_release=lambda *a: send(other.text.strip() or "Complaint"))
        box.add_widget(ok)

        def send(reason):
            import threading
            s = app().store
            uid = getattr(seat, "uid", "") or seat.user
            threading.Thread(target=lambda: s.report(uid, seat.user, reason), daemon=True).start()
            mv.dismiss()
            toast("Report sent. Thank you!", C.mint)
        mv.open()

    # ----- emojis -----
    def open_emojis(self):
        if not self.my_seat:
            toast("Take a seat (mic) first")
            return
        mv, box = sheet("Mic emoji", 0.42)
        g = GridLayout(cols=5, spacing=dp(8))
        for e in EMOJIS:
            im = Tile(A + "emo_%s.png" % e, "", img=dp(46), color=C.soft, padding=dp(4))
            im.label.height = 0
            im.bind(on_release=lambda *a, e=e: (self.my_seat.show_emoji(e),
                                                 app().store.task("emoji"), mv.dismiss()))
            g.add_widget(im)
        box.add_widget(g)
        mv.open()

    # ----- gifts -----
    def open_gifts(self, target=None):
        s = app().store
        people = [x for x in self.seats if x.user]
        if not people:
            toast("No one is seated in the room")
            return
        if target is None or target.user is None:
            target = next((x for x in people if x is not self.my_seat), people[0])
        state = {"to": target, "count": 1, "lucky": False}
        mv, box = sheet("Gifts", 0.66)

        to_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        to_row.add_widget(Text("Kisko:", 13, C.sub, size_hint_x=None, width=dp(48)))
        chips = []
        for p in people[:6]:
            c = Btn(p.user[:7], C.soft, C.text, 12, size_hint=(None, None), width=dp(70),
                    height=dp(34))
            chips.append((c, p))
            to_row.add_widget(c)
        box.add_widget(to_row)

        def pick(p):
            state["to"] = p
            for c, pp in chips:
                c.set_color(C.main if pp is p else C.soft)
                c.color = rgba(C.white if pp is p else C.text)
        for c, p in chips:
            c.bind(on_release=lambda *a, p=p: pick(p))
        pick(state["to"] if state["to"] in [p for _, p in chips] else chips[0][1])

        tabs = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        t1 = Btn("Gifts", C.main, size=14, height=dp(38))
        t2 = Btn("Lucky", C.soft, C.text, 14, height=dp(38))
        t3 = Btn("GIF (SVIP%d)" % GIF_SVIP, C.soft, C.text, 13, height=dp(38))
        tabs.add_widget(t1)
        tabs.add_widget(t2)
        tabs.add_widget(t3)
        box.add_widget(tabs)
        grid = GridLayout(cols=4, spacing=dp(8))
        box.add_widget(scroll(grid))

        def fill(lucky):
            if lucky == "gif":
                state["lucky"], state["gif"] = False, True
            else:
                state["lucky"], state["gif"] = lucky, False
            for b, on in ((t1, lucky is False), (t2, lucky is True), (t3, lucky == "gif")):
                b.set_color(C.main if on else C.soft)
                b.color = rgba(C.white if on else C.text)
            grid.clear_widgets()
            if lucky == "gif":
                if s.svip() < GIF_SVIP:
                    grid.add_widget(Text("These animated gifts can only be sent by SVIP%d and above"
                                         "" % GIF_SVIP, 13, C.sub,
                                         halign="center", size_hint_y=None, height=dp(60)))
                for gid, gname, price, pic in GIF_GIFTS:
                    tl = Tile(A + pic + ".png", gname, fmt(price) + " coins", img=dp(52),
                              size=12, size_hint_y=None, height=dp(112), color=C.bg)
                    if s.svip() < GIF_SVIP:
                        tl.image.opacity = 0.4
                    tl.bind(on_release=lambda *a, g=(gid, gname, price, pic): send(g))
                    grid.add_widget(tl)
                return
            for gid, gname, price, pic in (LUCKY_GIFTS if lucky else GIFTS):
                tl = Tile(A + pic + ".png", gname, fmt(price) + " coins", img=dp(52),
                          size=12, size_hint_y=None, height=dp(112), color=C.bg)
                tl.bind(on_release=lambda *a, g=(gid, gname, price, pic): send(g))
                grid.add_widget(tl)
        t1.bind(on_release=lambda *a: fill(False))
        t2.bind(on_release=lambda *a: fill(True))
        t3.bind(on_release=lambda *a: fill("gif"))

        foot = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.coin_lbl = Text("Coins: [b]%s[/b]" % fmt(s["coins"]), 14)
        foot.add_widget(Image(source=A + "coin.png", size_hint=(None, 1), width=dp(28)))
        foot.add_widget(self.coin_lbl)
        cnt_btns = []
        for n in (1, 10, 99):
            cb = Btn("x%d" % n, C.soft, C.text, 13, size_hint=(None, None), width=dp(52),
                     height=dp(38))
            cnt_btns.append((cb, n))
            foot.add_widget(cb)

        def set_count(n):
            state["count"] = n
            for cb, m in cnt_btns:
                cb.set_color(C.two if m == n else C.soft)
                cb.color = rgba(C.white if m == n else C.text)
        for cb, n in cnt_btns:
            cb.bind(on_release=lambda *a, n=n: set_count(n))
        set_count(1)
        box.add_widget(foot)

        def send(g):
            gid, gname, price, pic = g
            n = state["count"]
            if state.get("gif"):
                if s.svip() < GIF_SVIP:
                    toast("GIF gifts unlock at SVIP%d" % GIF_SVIP, C.red)
                    return
                n = 1
            total = price * n
            if not s.spend(total):
                toast("Not enough coins - get more in Wallet", C.red)
                return
            to = state["to"]
            to.add_hearts(total)
            s["sent"] = s["sent"] + total
            if s["family"]:
                s["family_exp"] = s["family_exp"] + total
            s.task("gift")
            line = "[b]%s[/b] sent [b]%s[/b] %s x%d" % (
                name_markup(s["name"], s), to.user, gname, n)
            self.add_line(line, C.text)
            won = 0
            if state["lucky"]:
                best = 0
                for _ in range(n):
                    w, m = s.lucky_return(price)
                    won += w
                    best = max(best, m)
                if won:
                    s.add(won)
                    self.say_sys("LUCKY! %s won %s coins (x%d)" % (s["name"], fmt(won), best))
            self.coin_lbl.text = "Coins: [b]%s[/b]" % fmt(s["coins"])
            app().refresh()
            mv.dismiss()
            if state.get("gif"):
                self.play_gif(gid)
            else:
                self.play_gift(pic, n, price, won)

        fill(False)
        mv.open()

    def play_gif(self, gid, loops=3):
        """Animated (GIF) gift: plays its pictures one after another, big in the middle."""
        import fx3d
        W, H = Window.size
        cy, top, bot, bh = fx3d.band(self)
        sz = min(W * 0.85, bh * 1.15)
        img = Image(source=A + "gif_%s_00.png" % gid, size_hint=(None, None), size=(sz, sz),
                    fit_mode="contain", opacity=0)
        img.center = (W / 2, cy)
        self.fx.add_widget(img)
        Animation(opacity=1, d=0.25).start(img)
        st = {"f": 0}
        total = GIF_FRAMES * loops

        def step(dt):
            st["f"] += 1
            if st["f"] >= total:
                a = Animation(opacity=0, d=0.4)
                a.bind(on_complete=lambda *x: self.fx.remove_widget(img))
                a.start(img)
                return False
            img.source = A + "gif_%s_%02d.png" % (gid, st["f"] % GIF_FRAMES)
        Clock.schedule_interval(step, 1 / 12.0)

    def play_gift(self, pic, n, price, won):
        """3D gift: pops up, turns around with real thickness, light rays, floor shadow,
        sparkles and (for big or lucky wins) a coin shower."""
        import fx3d
        W, H = Window.size
        big = price >= 999
        cy, top, bot, bh = fx3d.band(self)
        sz = min(dp(260) if big else dp(180), bh * 0.9)
        ctr = (W / 2, cy)
        fx3d.rays(self.fx, ctr, min(sz * 2.2, bh * 1.3))
        fx3d.floor_shadow(self.fx, ctr, sz)
        g = fx3d.gift3d(self.fx, A + pic + ".png", sz, ctr, thickness=7 if big else 5,
                        spins=2.0 if big else 1.0, big=big)
        fx3d.sparkle_burst(self.fx, ctr, sz, [C.main, C.two, C.gold, C.mint, (1, 1, 1)],
                           30 if big else 16)
        if won or big:
            fx3d.coin_shower(self.fx, W, top, 36 if won else 22)

        label = "x%d" % n if n > 1 else ""
        if won:
            label = "+%s coins!" % fmt(won)
        if label:
            t = Text("[b]%s[/b]" % label, 30, C.gold if won else C.main, halign="center",
                     wrap=False, size_hint=(None, None), width=W, height=dp(50), outline_width=2,
                     outline_color=(1, 1, 1, 1))
            t.pos = (0, max(dp(60), cy - sz * 0.75))
            self.fx.add_widget(t)
            (Animation(d=2.4) + Animation(opacity=0, d=0.4)).start(t)
            Clock.schedule_once(lambda dt: t.parent and self.fx.remove_widget(t), 3.2)
        Clock.schedule_once(lambda dt: g.parent and self.fx.remove_widget(g), 4.4)


# =====================================================================
#  HOME TABS
# =====================================================================
def banner_carousel():
    """Shiny banners that slide by themselves, with a soft breathing glow."""
    from kivy.uix.carousel import Carousel
    car = Carousel(direction="right", loop=True, size_hint_y=None, height=dp(140))
    for i in (1, 2, 3):
        im = SpinImage(source=A + "banner_%d.png" % i, fit_mode="contain")
        car.add_widget(im)
        a = (Animation(zoom=1.03, d=1.6, t="in_out_sine") +
             Animation(zoom=1.0, d=1.6, t="in_out_sine"))
        a.repeat = True
        a.start(im)
    ev = Clock.schedule_interval(lambda dt: car.load_next(), 3.5)
    car.bind(parent=lambda w, p: ev.cancel() if p is None else None)
    return car


class RoomsTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        s = app().store
        col = vbox(spacing=dp(12))
        col.add_widget(banner_carousel())
        mine = Btn("Create Your Room", C.two, height=dp(50))
        mine.bind(on_release=lambda *a: app().enter_room(s["room_name"], s["uid"], s["seats"]))
        col.add_widget(mine)
        col.add_widget(Text("[b]Popular rooms[/b]", 17, size_hint_y=None, height=dp(28)))
        rooms = [("Chill Vibes", "Chat and music", 15),
                 ("Shayari Night", "Share your poetry", 20),
                 ("Music Lounge", "Songs and karaoke", 15),
                 ("Dosti Corner", "Make new friends", 20),
                 ("Cricket Talk", "Match talk", 15)]
        for i, (nm, sub, n) in enumerate(rooms):
            card = Card(orientation="horizontal", size_hint_y=None, height=dp(78))
            card.add_widget(Image(source=A + ["gift_heart", "gift_star", "mic", "gift_rose",
                                                "gift_crown"][i] + ".png",
                                  size_hint_x=None, width=dp(54)))
            info = BoxLayout(orientation="vertical")
            info.add_widget(Text("[b]%s[/b]" % nm, 16))
            info.add_widget(Text("%s  |  %d online" % (sub, random.randint(5, 60)), 12, C.sub))
            card.add_widget(info)
            go = Btn("Join", C.main, size=13, size_hint=(None, None), width=dp(70), height=dp(40))
            go.bind(on_release=lambda *a, nm=nm, n=n, i=i: app().enter_room(nm, str(880100 + i), n))
            card.add_widget(go)
            col.add_widget(card)
        self.add_widget(scroll(col))


class GamesTab(BoxLayout):          # VIBE WORLD Game Center (free games only)
    def __new__(cls, **kw):
        return games_free.GameCenterTab(**kw)


class FamilyTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        s = app().store
        col = vbox(spacing=dp(12))
        if not s["family"]:
            c = Card(orientation="vertical", size_hint_y=None, height=dp(330))
            c.add_widget(Image(source=A + "family.png", size_hint_y=None, height=dp(110)))
            c.add_widget(Text("[b]Create Your Family[/b]", 19, halign="center",
                              size_hint_y=None, height=dp(30)))
            c.add_widget(Text("Sending gifts in the family raises its level and "
                              "everyone gets rewards.", 13, C.sub, halign="center",
                              size_hint_y=None))
            self.fam_in = TextInput(hint_text="Family name", multiline=False,
                                    size_hint_y=None, height=dp(46), font_size=dp(15),
                                    padding=(dp(12), dp(12)))
            c.add_widget(self.fam_in)
            mk = Btn("Create Family", C.main)
            mk.bind(on_release=lambda *a: self.create())
            c.add_widget(mk)
            col.add_widget(c)
        else:
            lv = s.fam_level()
            prog, nxt = s.fam_progress()
            top = Card(color=C.soft, orientation="horizontal", size_hint_y=None, height=dp(150))
            top.add_widget(Image(source=A + "family.png", size_hint_x=None, width=dp(110)))
            info = BoxLayout(orientation="vertical", spacing=dp(4))
            info.add_widget(Text("[b]%s[/b]" % s["family"], 20))
            info.add_widget(Text("Family Lv.%d" % lv, 15, C.main, bold=True))
            info.add_widget(Bar(fill=C.main, back=C.white, value=prog))
            info.add_widget(Text("%s / %s EXP" % (fmt(s["family_exp"]), fmt(nxt)), 12, C.sub))
            top.add_widget(info)
            col.add_widget(top)

            ck = Card(orientation="horizontal", size_hint_y=None, height=dp(70))
            ck.add_widget(Text("[b]Daily check-in[/b]\n500 coins + 100 EXP", 14))
            import time
            today = time.strftime("%Y-%m-%d")
            done = s["checkin"] == today
            cb = Btn("Done" if done else "Claim", C.soft if done else C.mint,
                     C.sub if done else C.white, 14, size_hint=(None, None), width=dp(90),
                     height=dp(42))
            if not done:
                cb.bind(on_release=lambda *a: self.checkin(today))
            ck.add_widget(cb)
            col.add_widget(ck)

            col.add_widget(Text("[b]Level rewards[/b]", 17, size_hint_y=None, height=dp(28)))
            for need, coins in FAMILY_REWARDS:
                r = Card(orientation="horizontal", size_hint_y=None, height=dp(62))
                r.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(34)))
                r.add_widget(Text("At Lv.%d [b]%s coins[/b]" % (need, fmt(coins)), 14))
                key = str(need)
                if key in s["family_claimed"]:
                    b = Btn("Received", C.soft, C.sub, 13, size_hint=(None, None),
                            width=dp(92), height=dp(40))
                elif lv >= need:
                    b = Btn("Claim", C.main, size=13, size_hint=(None, None), width=dp(92),
                            height=dp(40))
                    b.bind(on_release=lambda *a, k=key, c=coins: self.claim(k, c))
                else:
                    b = Btn("Lv.%d" % need, C.soft, C.sub, 13, size_hint=(None, None),
                            width=dp(92), height=dp(40))
                r.add_widget(b)
                col.add_widget(r)

            col.add_widget(Text("[b]Family stars[/b]", 17, size_hint_y=None, height=dp(28)))
            stars = [(s["name"] + " (you)", s["sent"])] + [
                (nm, random.randint(1000, 90000)) for nm, _ in BOTS]
            stars.sort(key=lambda x: -x[1])
            for i, (nm, sent) in enumerate(stars):
                r = Card(orientation="horizontal", size_hint_y=None, height=dp(56))
                r.add_widget(Text("[b]%d[/b]" % (i + 1), 16, C.main, size_hint_x=None,
                                  width=dp(30)))
                r.add_widget(Image(source=A + "avatar.png", size_hint_x=None, width=dp(40)))
                r.add_widget(Text(nm, 14))
                r.add_widget(Text("%s sent" % fmt(sent), 12, C.sub, halign="right"))
                col.add_widget(r)
        self.add_widget(scroll(col))

    def create(self):
        nm = self.fam_in.text.strip()
        if len(nm) < 2:
            toast("Enter family name")
            return
        app().store["family"] = nm[:20]
        toast("Family created!", C.mint)
        app().refresh()

    def checkin(self, today):
        s = app().store
        s["checkin"] = today
        s.add_free(500)
        s["family_exp"] = s["family_exp"] + 100
        toast("+500 coins, +100 EXP", C.mint)
        app().refresh()

    def claim(self, key, coins):
        s = app().store
        s["family_claimed"] = s["family_claimed"] + [key]
        s.add_free(coins)
        toast("+%s coins mile!" % fmt(coins), C.mint)
        app().refresh()


class MeTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        s = app().store
        lv = s.svip()
        col = vbox(spacing=dp(12))
        top = Card(orientation="horizontal", size_hint_y=None, height=dp(120))
        top.bind(on_touch_up=lambda w, t: w.collide_point(*t.pos) and not t.is_mouse_scrolling
                 and abs(t.dy) < dp(8) and look2.open_profile_page())
        av = FloatLayout(size_hint_x=None, width=dp(96))
        ring = Dot(C.gold if s.has("Avatar frame") else C.soft, size_hint=(None, None),
                   size=(dp(88), dp(88)))
        pic = Image(source=A + app().store.d.get("avatar", "avatar.png"), size_hint=(None, None), size=(dp(76), dp(76)))
        av.add_widget(ring)
        av.add_widget(pic)
        frm = None
        fr_id = s.d.get("frame") or (("pulse_svip%d" % min(lv, 8)) if lv else "")   # SVIP: moving crown frame
        if not fr_id:
            try:
                import look5
                if look5.vip_lv(s) > 0:
                    fr_id = "pulse_vipx%d" % min(8, look5.vip_lv(s))
            except Exception:
                pass
        if fr_id:
            pic.size = (dp(62), dp(62))
            frm = Image(source=A + ("frame_%s.zip" if str(fr_id).startswith("pulse_") else "frame_%s.png") % fr_id, size_hint=(None, None),
                        size=(dp(130), dp(130)) if str(fr_id).startswith("pulse_vipx") else ((dp(140), dp(140)) if str(fr_id).startswith("pulse_svip") else (dp(112), dp(112))), anim_delay=1 / 12.0)
            av.add_widget(frm)

        def place(*a):
            ring.center = av.center
            pic.center = av.center
            if frm is not None:
                frm.center = av.center
        av.bind(pos=place, size=place)
        top.add_widget(av)
        info = BoxLayout(orientation="vertical")
        info.add_widget(Text("[b]%s[/b]" % name_markup(s["name"], s), 20))
        idt = "ID: %s" % s["uid"]
        if s.has("Colored ID"):
            idt = "[color=%s][b]%s[/b][/color]" % (hexc(C.two), idt)
        info.add_widget(Text(idt, 13, C.sub))
        info.add_widget(Text("Family: %s" % (s["family"] or "-"), 13, C.sub))
        top.add_widget(info)
        if lv:
            top.add_widget(Image(source=A + "svip%d.png" % lv, size_hint_x=None, width=dp(64)))
        col.add_widget(top)

        cards = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(10))
        for title, val, tcol, scr, pic_ in (("Balance", fmt(s["coins"]), (0.16, 0.22, 0.36), "wallet",
                                            "coin"),
                                           ("SVIP", ("SVIP%d" % lv) if lv else "GO", (0.55, 0.1, 0.16),
                                            "svip", "svip%d" % max(1, lv))):
            cb = Tile(A + pic_ + ".png", "[b]%s[/b]" % title, val, img=dp(44), size=16,
                      color=tcol)
            cb.label.color = (1, 0.85, 0.45, 1)
            if hasattr(cb, "sub"):
                cb.sub.color = (1, 1, 1, 1)
            cb.bind(on_release=lambda *a, scr=scr: app().open_named(scr))
            cards.add_widget(cb)
        col.add_widget(cards)
        vip = Card(color=C.two, orientation="horizontal", size_hint_y=None, height=dp(96))
        t = BoxLayout(orientation="vertical")
        t.add_widget(Text("[b]%s[/b]" % ("SVIP%d" % lv if lv else "SVIP"), 24, C.white))
        t.add_widget(Text("See your SVIP benefits", 13, C.white))
        vip.add_widget(t)
        go = Btn("Enter", C.white, C.two, 14, size_hint=(None, None), width=dp(84),
                 height=dp(42))
        go.bind(on_release=lambda *a: app().go("svip"))
        vip.add_widget(go)
        col.add_widget(vip)

        g = GridLayout(cols=5, spacing=dp(6), size_hint_y=None, height=dp(104))
        for pic_, nm, scr in (("coin", "Wallet", "wallet"), ("svip1", "SVIP", "svip"),
                              ("frame_gold", "Frames", "frames"),
                              ("family", "Family", "family"), ("gift_star", "Tasks", "tasks")):
            tl = Tile(A + pic_ + ".png", nm, img=dp(46), size=12)
            tl.bind(on_release=lambda *a, scr=scr: app().open_named(scr))
            g.add_widget(tl)
        col.add_widget(g)

        stats = Card(orientation="horizontal", size_hint_y=None, height=dp(80))
        for v, k in ((s["coins"], "Coins"), (s["sent"], "Sent"), (s["recharged"], "Recharge")):
            b = BoxLayout(orientation="vertical")
            b.add_widget(Text("[b]%s[/b]" % fmt(v), 18, C.main, halign="center"))
            b.add_widget(Text(k, 12, C.sub, halign="center"))
            stats.add_widget(b)
        col.add_widget(stats)

        cb2 = Btn("Customize: background, seat, picture", C.two, size=14, height=dp(46))
        cb2.bind(on_release=lambda *a: app().open_named("custom"))
        col.add_widget(cb2)
        ob = Btn("Owner Panel (owner only)", (0.55, 0.12, 0.2), size=14, height=dp(46))
        ob.bind(on_release=lambda *a: app().open_named("owner"))
        col.add_widget(ob)
        col.add_widget(Text("[b]Settings[/b]", 17, size_hint_y=None, height=dp(28)))
        nm_row = Card(orientation="horizontal", size_hint_y=None, height=dp(66))
        self.name_in = TextInput(text=s["name"], multiline=False, font_size=dp(15),
                                 padding=(dp(10), dp(12)))
        nm_row.add_widget(self.name_in)
        sv = Btn("Save name", C.main, size=13, size_hint=(None, None), width=dp(100),
                 height=dp(42))
        sv.bind(on_release=lambda *a: self.save_name())
        nm_row.add_widget(sv)
        col.add_widget(nm_row)
        col.add_widget(Text("Choose theme", 14, C.sub, size_hint_y=None, height=dp(22)))
        th = GridLayout(cols=4, spacing=dp(8), size_hint_y=None, height=dp(100))
        for nm, t in THEMES.items():
            b = Btn(nm, t["main"], size=11, height=dp(44))
            b.bind(on_release=lambda *a, nm=nm: app().set_theme(nm))
            th.add_widget(b)
        col.add_widget(th)
        col.add_widget(Text("Version 1 - design and features. Live voice works "
                            "in rooms through the voice service.", 12, C.sub,
                            size_hint_y=None))
        self.add_widget(scroll(col))

    def save_name(self):
        nm = self.name_in.text.strip()[:16]
        if app().store.d.get("owner_ok"):
            toast("Owner name ShutUp is fixed")
            return
        from data import is_reserved_name
        if nm and is_reserved_name(nm) and not app().store.d.get("owner_ok"):
            toast("This name is reserved for the app owner", C.red)
            return
        if nm:
            app().store["name"] = nm
            toast("Name saved", C.mint)
            app().refresh()


# =====================================================================
#  OTHER SCREENS (SVIP, Wallet, Tasks)
# =====================================================================
def page(title, build):
    sc = Screen()
    body = vbox(spacing=dp(10))
    head = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    back = Btn("<", C.soft, C.text, 18, size_hint=(None, None), width=dp(44), height=dp(44))
    back.bind(on_release=lambda *a: app().go("home", "right"))
    head.add_widget(back)
    head.add_widget(Text("[b]%s[/b]" % title, 20))
    body.add_widget(head)
    inner = vbox(spacing=dp(12), padding=(0, dp(4)))
    build(inner)
    body.add_widget(scroll(inner))
    sc.add_widget(body)
    return sc


def build_svip(col):
    s = app().store
    lv = s.svip()
    card = Card(color=C.two, orientation="horizontal", size_hint_y=None, height=dp(160))
    left = BoxLayout(orientation="vertical", spacing=dp(4))
    left.add_widget(Text("[b]%s[/b]" % ("SVIP%d" % lv if lv else "No SVIP yet"), 28, C.white))
    nxt = SVIP_NEED[lv] if lv < 7 else SVIP_NEED[-1]
    left.add_widget(Text("Recharge: %s / %s" % (fmt(s["recharged"]), fmt(nxt)), 13, C.white))
    left.add_widget(Bar(fill=C.gold, back=(1, 1, 1, 0.35), value=s["recharged"] / float(nxt)))
    left.add_widget(Text("New benefits unlock at every level", 12, C.white))
    card.add_widget(left)
    card.add_widget(Image(source=A + "svip%d.png" % max(1, lv), size_hint_x=None, width=dp(110)))
    col.add_widget(card)

    row = GridLayout(cols=7, spacing=dp(4), size_hint_y=None, height=dp(78))
    for i in range(7):
        b = BoxLayout(orientation="vertical")
        im = Image(source=A + "svip%d.png" % (i + 1), opacity=1 if lv >= i + 1 else 0.35)
        b.add_widget(im)
        b.add_widget(Text("SVIP%d\n%s" % (i + 1, fmt(SVIP_NEED[i])), 9, C.sub,
                          halign="center", size_hint_y=None, height=dp(26)))
        row.add_widget(b)
    col.add_widget(row)
    col.add_widget(Text("[b]SVIP benefits (%d/%d)[/b]" % (sum(1 for l, _ in SVIP_PERKS if l <= lv),
                                                      len(SVIP_PERKS)), 17,
                        size_hint_y=None, height=dp(28)))
    g = GridLayout(cols=3, spacing=dp(8), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    for l, perk in SVIP_PERKS:
        on = lv >= l
        c = Card(color=C.card if on else C.soft, shadow=on, orientation="vertical",
                 size_hint_y=None, height=dp(96), padding=dp(6), spacing=dp(2))
        c.add_widget(Image(source=A + "svip%d.png" % l, opacity=1 if on else 0.4))
        c.add_widget(Text(perk, 11, C.text if on else C.sub, halign="center",
                          size_hint_y=None, height=dp(28)))
        c.add_widget(Text("Khula" if on else "SVIP%d" % l, 10, C.mint if on else C.sub,
                          halign="center", size_hint_y=None, height=dp(14)))
        g.add_widget(c)
    col.add_widget(g)


def build_custom(col):
    """Customize: room backgrounds, seat style and profile picture (saved on the phone)."""
    s = app().store
    import room_ui
    sections = []

    def section(title, key, items, cols, tile_h, fit):
        col.add_widget(Text("[b]%s[/b]" % title, 17, size_hint_y=None, height=dp(28)))
        rows = (len(items) + cols - 1) // cols
        g = GridLayout(cols=cols, spacing=dp(8), size_hint_y=None, height=rows * (tile_h + dp(8)))
        col.add_widget(g)
        sections.append((g, key, items, tile_h, fit))

    def draw(g, key, items, tile_h, fit):
        g.clear_widgets()
        cur = s.d.get(key)
        for val, label, src in items:
            t = Tile(src, label, img=tile_h - dp(26), size=11,
                     color=(C.main if cur == val else C.card), size_hint_y=None, height=tile_h)
            t.image.fit_mode = fit

            def pick(*a, val=val):
                if key == "seat_skin" and str(val).startswith("svip"):
                    need = int(str(val)[4:] or 1)
                    if s.svip() < need:
                        toast("This mic style unlocks at SVIP%d" % need, C.red)
                        return
                s.d[key] = val
                s.save()
                if key == "wallpaper":
                    room_ui.apply_wallpaper(app().room)
                if key == "seat_skin":
                    for st in getattr(app().room, "seats", []):
                        st.refresh_skin()
                toast("Saved", C.mint)
                for sec in sections:
                    draw(*sec)
            t.bind(on_release=pick)
            g.add_widget(t)

    walls = [(w, w.split(".")[0].replace("bg_", "").replace("room_", "").title(), A + w)
             for w in room_ui.WALLPAPERS]
    cw = Btn("[b]+ Custom background (from my gallery)[/b]", C.two, size=13)

    def custom_wall(*a):
        """Own background costs coins: 3 days or 8 days."""
        mv, box = sheet("Custom background", 0.5)
        box.add_widget(Text("Put your own picture as the room background.", 13, C.sub,
                            size_hint_y=None, height=dp(30)))
        r = GridLayout(cols=2, size_hint_y=None, height=dp(138), spacing=dp(10))
        for days, cost in ((3, 3000), (7, 6000), (8, 7000), (30, 20000)):
            b = Btn("[b]%d days[/b]\n%s coins" % (days, fmt(cost)), C.main, size=14, height=dp(64))
            b.bind(on_release=lambda *x, days=days, cost=cost: (mv.dismiss(), pay_pick(days, cost)))
            r.add_widget(b)
        box.add_widget(r)
        mv.open()

    def pay_pick(days, cost):
        if s.d["coins"] < cost:
            toast("Not enough coins - open Wallet", C.red)
            return

        def done(path):
            if not s.spend(cost):
                toast("Not enough coins", C.red)
                return
            s.d["wall_until"] = time.time() + days * 86400
            s.d["wallpaper"] = path
            s.save()
            try:
                room_ui.apply_wallpaper(app().room)
            except Exception:
                pass
            toast("Your background is set for %d days" % days, C.mint)
            app().open_named("custom")
        try:
            import social
            social.pick_from_gallery(done, wall=True)
        except Exception:
            toast("Gallery works on the phone only")
    cw.bind(on_release=custom_wall)
    col.add_widget(cw)
    cur_w = s.d.get("wallpaper", "")
    if cur_w.startswith("/"):
        left = max(0, int((s.d.get("wall_until", 0) - time.time()) // 86400) + 1)
        walls = [(cur_w, "Mine (%dd left)" % left, cur_w)] + walls
    section("Room background", "wallpaper", walls, 3, dp(150), "cover")
    skins = [(k, k.title(), A + "seatskin_%s.png" % k) for k in ("gold", "ice", "ruby", "emerald", "purple")]
    skins += [("svip%d" % n, "SVIP%d" % n, A + "seatskin_svip%d.png" % n) for n in range(1, 9)]
    section("Seat style", "seat_skin", skins, 5, dp(86), "contain")
    avs = [("avatar.png", "Default", A + "avatar.png")] + \
          [("av_%d.png" % i, "Pic %d" % i, A + "av_%d.png" % i) for i in range(1, 9)]
    section("Meri picture", "avatar", avs, 3, dp(100), "contain")
    fr = Btn("Frames (mic frame)", C.two)
    fr.bind(on_release=lambda *a: app().open_named("frames"))
    col.add_widget(fr)
    for sec in sections:
        draw(*sec)


def build_frames(col):
    s = app().store
    lv = s.svip()
    col.add_widget(Text("Buy and wear a frame. It shows around your photo on the mic.",
                        13, C.sub, size_hint_y=None))
    g = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    for fid, name, price, need in FRAMES:
        owned = fid in s.d.get("frames_owned", [])
        on = s.d.get("frame") == fid
        locked = lv < need
        if on:
            sub = "Equipped"
        elif owned:
            sub = "Lagayein"
        elif locked:
            sub = "Needs SVIP%d" % need
        else:
            sub = "%s coins" % fmt(price)
        tl = Tile(A + "frame_%s.png" % fid, name, sub, img=dp(96), size=14,
                  size_hint_y=None, height=dp(170), color=C.soft if on else C.card)
        if locked and not owned:
            tl.image.opacity = 0.45
        tl.bind(on_release=lambda *a, f=(fid, name, price, need): frame_tap(f))
        g.add_widget(tl)
    col.add_widget(g)

    def frame_tap(f):
        fid, name, price, need = f
        owned = list(s.d.get("frames_owned", []))
        if fid in owned:
            s["frame"] = "" if s.d.get("frame") == fid else fid
            toast("Frame removed" if not s["frame"] else "%s frame equipped!" % name, C.mint)
        elif s.svip() < need:
            toast("This frame unlocks at SVIP%d" % need, C.red)
            return
        elif not s.spend(price):
            toast("Not enough coins - get more in Wallet", C.red)
            return
        else:
            s["frames_owned"] = owned + [fid]
            s["frame"] = fid
            toast("%s frame bought and applied!" % name, C.mint)
        app().open_named("frames")


def _bg_call(fn, done):
    import threading

    def run():
        try:
            r = fn()
            Clock.schedule_once(lambda dt: done(r, None))
        except Exception as e:
            err = str(e)
            Clock.schedule_once(lambda dt: done(None, err))
    threading.Thread(target=run, daemon=True).start()


def claim_owner():
    """With the right admin password this ID becomes THE owner (only it may use the name ShutUp)."""
    s = app().store

    def done(r, err):
        if not err and r and r.get("ok"):
            s.d["owner_ok"] = True
            s.d["uid"] = "143"               # the owner's fixed ID
            s.d["name"] = "ShutUp"           # and fixed name
            s.save()
            toast("Owner confirmed: your ID is now 143", C.mint)
            try:
                app().refresh()
            except Exception:
                pass
        else:
            # an older server may not know "claim_owner": the password itself is still
            # checked by the server (settings call), so that is enough to be the owner
            def done2(r2, err2):
                if not err2 and isinstance(r2, dict):
                    done({"ok": True}, None)
                else:
                    toast("Owner ID not set: %s" % (err or (r or {}).get("error", "server said no")), C.red)
            _bg_call(lambda: s.admin_call("settings"), done2)

    def go():
        try:
            return s.admin_call("claim_owner", {"uid": "143", "old_uid": s["uid"]})
        except Exception:
            return {"ok": False}
    _bg_call(go, done)


def build_owner(col):
    """The owner controls everything from inside the app (same as the web panel)."""
    s = app().store
    try:                                   # moving gold crown "OWNER PANEL" banner (svga/owner_banner.svga)
        import svga_player
        col.add_widget(svga_player.SvgaView("owner_banner.svga", loops=0, size_hint_y=None, height=dp(150)))
    except Exception:
        pass
    if s.d.get("admin_pass") and not s.d.get("owner_ok"):
        claim_owner()
    if not s.d.get("admin_pass"):
        col.add_widget(Text("Enter admin password (same as ADMIN_PASS in Cloudflare).",
                            13, C.sub, size_hint_y=None))
        pw = TextInput(password=True, multiline=False, size_hint_y=None, height=dp(48),
                       font_size=dp(15), background_color=rgba(C.soft),
                       foreground_color=rgba(C.text))
        col.add_widget(pw)
        go = Btn("Open", C.main)
        col.add_widget(go)

        def check(*a):
            s.d["admin_pass"] = pw.text.strip()

            def done(r, err):
                if err:
                    s.d["admin_pass"] = ""
                    toast("Wrong password or server not found", C.red)
                else:
                    s.save()
                    claim_owner()
                    app().open_named("owner")
            _bg_call(lambda: s.admin_call("settings"), done)
        go.bind(on_release=check)
        return

    stats = Text("Loading...", 14, C.text, size_hint_y=None)
    col.add_widget(stats)

    # owner's invisible mode: visit rooms and profiles without being seen
    hb = Btn("Hide my ID: %s" % ("ON" if s.hidden() else "OFF"), C.main if s.hidden() else C.soft, size=14, height=dp(46))

    def _hide(*a):
        s.d["hidden"] = 0 if s.hidden() else 1
        s.save()
        hb.text = "Hide my ID: %s" % ("ON" if s.hidden() else "OFF")
        toast("Invisible mode ON - nobody sees you come in" if s.hidden() else "Invisible mode OFF", C.mint)
    hb.bind(on_release=_hide)
    col.add_widget(hb)

    # ---- one ID: coins / block ----
    card = Card(orientation="vertical", size_hint_y=None, height=dp(300), spacing=dp(6))
    card.add_widget(Text("[b]Actions by ID[/b]", 16, size_hint_y=None, height=dp(24)))
    uid = TextInput(hint_text="User ID", multiline=False, input_filter="int", size_hint_y=None,
                    height=dp(44), background_color=rgba(C.soft), foreground_color=rgba(C.text))
    card.add_widget(uid)
    info = Text("", 12, C.sub, size_hint_y=None, height=dp(20))
    card.add_widget(info)
    quick = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(44))
    for amt in (10000, 50000, 100000, 500000):
        b = Btn("+%s" % fmt(amt), C.gold, C.text if sum(C.text) < 1.5 else (0.1, 0.1, 0.1),
                size=12, height=dp(42))
        b.bind(on_release=lambda *a, amt=amt: send_coins(amt))
        quick.add_widget(b)
    card.add_widget(quick)
    amt_in = TextInput(hint_text="Coins (minus = take back, e.g. -5000)", multiline=False,
                       size_hint_y=None, height=dp(44), background_color=rgba(C.soft),
                       foreground_color=rgba(C.text))
    card.add_widget(amt_in)
    row = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(46))
    for label, col_, fn in (("Send coins", C.main, lambda: send_coins(amt_in.text)),
                            ("Block", C.red, lambda: block(True)),
                            ("Unblock", C.mint, lambda: block(False))):
        b = Btn(label, col_, size=13, height=dp(44))
        b.bind(on_release=lambda *a, fn=fn: fn())
        row.add_widget(b)
    card.add_widget(row)
    # roles: the tag shown with that ID everywhere (CS, Manager, Reseller ...)
    card.add_widget(Text("[b]Give a role to this ID[/b]", 13, size_hint_y=None, height=dp(22)))
    rg = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(144))
    for rl in ("Super Admin", "Manager", "Admin", "Reseller", "CS", "Agent", "Agency", "BD", "Host",
               "Official", "None"):
        rb = Btn(rl, (0.55, 0.15, 0.20) if rl != "None" else C.soft, size=12, height=dp(42))
        rb.bind(on_release=lambda *a, rl=rl: set_role("" if rl == "None" else rl))
        rg.add_widget(rb)
    card.add_widget(rg)
    # reseller stock: coins a Reseller can sell to users from their own Staff Panel
    stock_row = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(46))
    stock_in = TextInput(hint_text="Reseller stock coins", multiline=False, input_filter="int",
                         size_hint_y=None, height=dp(44), background_color=rgba(C.soft),
                         foreground_color=rgba(C.text))
    stock_row.add_widget(stock_in)
    stb = Btn("Add stock", (0.85, 0.45, 0.05), size=12, height=dp(44))
    stb.bind(on_release=lambda *a: add_stock(stock_in.text))
    stock_row.add_widget(stb)
    card.add_widget(stock_row)
    fz = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(46))
    for lab, on in (("Freeze (fraud)", True), ("Unfreeze", False)):
        fb = Btn(lab, C.red if on else C.mint, size=12, height=dp(44))
        fb.bind(on_release=lambda *a, on=on: freeze(on))
        fz.add_widget(fb)
    card.add_widget(fz)
    card.height = card.height + dp(280)
    col.add_widget(card)

    def freeze(on):
        if not uid.text.strip():
            return toast("Enter ID", C.red)
        _bg_call(lambda: s.admin_call("freeze", {"uid": uid.text.strip(), "on": on}),
                 lambda r, e: toast(e or ("ID %s %s" % (uid.text, "frozen - can't sell or use staff powers" if on else "unfrozen")),
                                    C.red if e else C.mint))

    # ---- everything staff / resellers did (who sold how many coins to whom) ----
    act_txt = Text("", 12, C.text, size_hint_y=None)
    act_txt.bind(texture_size=lambda w, ts: setattr(w, "height", ts[1] + dp(8)))
    ab = Btn("Staff + reseller activity log", C.soft, size=13, height=dp(42))

    def show_act(r, e):
        if e:
            act_txt.text = str(e)
            return
        act_txt.text = "\n".join("%s  %s (%s) %s  ID %s%s" % (
            time.strftime("%d %b %H:%M", time.localtime((x.get("time", 0) or 0) / 1000)),
            x.get("by", ""), x.get("by_role", ""), x.get("act", ""), x.get("target", ""),
            ("  %s coins" % fmt(x.get("coins", 0))) if x.get("coins") else "")
            for x in (r or [])[:150]) or "Nothing yet"
    ab.bind(on_release=lambda *a: _bg_call(lambda: s.admin_call("stafflog"), show_act))
    col.add_widget(ab)
    col.add_widget(act_txt)

    # ---- salaries ----
    salc = Card(orientation="vertical", size_hint_y=None, height=dp(200), spacing=dp(6))
    salc.add_widget(Text("[b]Salaries (hosts / staff)[/b]", 16, size_hint_y=None, height=dp(24)))
    srow = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(46))
    s_id = TextInput(hint_text="ID", multiline=False, input_filter="int", size_hint_y=None, height=dp(44),
                     background_color=rgba(C.soft), foreground_color=rgba(C.text))
    s_usd = TextInput(hint_text="US $", multiline=False, size_hint_y=None, height=dp(44),
                      background_color=rgba(C.soft), foreground_color=rgba(C.text))
    s_note = TextInput(hint_text="For what", multiline=False, size_hint_y=None, height=dp(44),
                       background_color=rgba(C.soft), foreground_color=rgba(C.text))
    for w in (s_id, s_usd, s_note):
        srow.add_widget(w)
    salc.add_widget(srow)
    sal_txt = Text("", 12, C.text, size_hint_y=None)
    sal_txt.bind(texture_size=lambda w, ts: setattr(w, "height", ts[1] + dp(8)))
    sbtn = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(46))
    add_s = Btn("Add salary", C.main, size=12, height=dp(44))
    list_s = Btn("Show / refresh", C.soft, size=12, height=dp(44))
    sbtn.add_widget(add_s)
    sbtn.add_widget(list_s)
    salc.add_widget(sbtn)
    col.add_widget(salc)
    col.add_widget(sal_txt)

    def show_sal(r, e):
        if e:
            sal_txt.text = str(e)
            return
        lst = (r or {}).get("list", [])
        due = sum(float(x.get("usd", 0) or 0) for x in lst if not x.get("paid"))
        sal_txt.text = "Not paid yet: US $%.2f\n" % due + "\n".join("%s  ID %s  $%s  %s" % (
            "PAID" if x.get("paid") else "due", x.get("uid", ""), x.get("usd", 0), x.get("note", ""))
            for x in lst[:100])

    def add_sal(*a):
        if not s_id.text.strip():
            return toast("Enter ID", C.red)
        try:
            usd = float(s_usd.text.strip() or 0)
        except Exception:
            usd = 0
        _bg_call(lambda: s.admin_call("salary", {"uid": s_id.text.strip(), "usd": usd, "note": s_note.text.strip()}), show_sal)
    add_s.bind(on_release=add_sal)
    list_s.bind(on_release=lambda *a: _bg_call(lambda: s.admin_call("salary", {}), show_sal))

    # ---- official WhatsApp numbers (first = main number), shown in Me > Feedback & Help ----
    wc = Card(orientation="vertical", size_hint_y=None, height=dp(230), spacing=dp(6))
    wc.add_widget(Text("[b]Official WhatsApp numbers[/b]  one per line:  Name | number   (first = main)", 13,
                       size_hint_y=None, height=dp(40)))
    wa_in = TextInput(text="\n".join(s.admin.get("contacts") or []), size_hint_y=None, height=dp(120),
                      background_color=rgba(C.soft), foreground_color=rgba(C.text))
    wc.add_widget(wa_in)
    wsave = Btn("Save numbers", C.main, height=dp(44))
    wsave.bind(on_release=lambda *a: _bg_call(
        lambda: s.admin_call("settings", {"contacts": [x.strip() for x in wa_in.text.split("\n") if "|" in x]}),
        lambda r, e: toast(e or "Numbers saved", C.red if e else C.mint)))
    wc.add_widget(wsave)
    col.add_widget(wc)

    # ---- games + gifts on / off for the whole app ----
    gc = Card(orientation="vertical", size_hint_y=None, spacing=dp(4))
    gc.add_widget(Text("[b]Games & gifts on/off[/b]  (tap to switch, then Save)", 14, size_hint_y=None, height=dp(24)))
    off_sets = {"games_off": set(s.admin.get("games_off") or []), "gifts_off": set(s.admin.get("gifts_off") or [])}
    try:
        import games_free as _gf
        game_names = [g[1] for g in _gf.GAMES]
    except Exception:
        game_names = []
    try:
        import fx_real as _fr
        gift_names = [g[1] for g in _fr.NEW_GIFTS]
    except Exception:
        gift_names = []
    tg = GridLayout(cols=2, spacing=dp(4), size_hint_y=None)
    tg.bind(minimum_height=tg.setter("height"))

    def mk(kind, name):
        b = Btn("", C.soft, size=11, height=dp(36))

        def paint():
            on = name not in off_sets[kind]
            b.text = ("ON  " if on else "OFF ") + name
            b.set_color(C.mint if on else C.red)

        def flip(*a):
            off_sets[kind].symmetric_difference_update({name})
            paint()
        b.bind(on_release=flip)
        paint()
        return b
    for nm in game_names:
        tg.add_widget(mk("games_off", nm))
    for nm in gift_names:
        tg.add_widget(mk("gifts_off", nm))
    gc.add_widget(tg)
    gsave = Btn("Save games & gifts", C.main, height=dp(44))
    gsave.bind(on_release=lambda *a: _bg_call(
        lambda: s.admin_call("settings", {"games_off": sorted(off_sets["games_off"]), "gifts_off": sorted(off_sets["gifts_off"])}),
        lambda r, e: toast(e or "Saved - every phone gets it on the next check", C.red if e else C.mint)))
    gc.add_widget(gsave)
    gc.height = dp(80) + dp(40) * ((len(game_names) + len(gift_names) + 1) // 2)
    col.add_widget(gc)

    staff_txt = Text("", 12, C.text, size_hint_y=None)
    staff_txt.bind(texture_size=lambda w, ts: setattr(w, "height", ts[1] + dp(8)))
    sb = Btn("Staff list + Staff Keys", C.soft, size=13, height=dp(42))

    def show_staff(r, e):
        if e:
            staff_txt.text = str(e)
            return
        staff_txt.text = "\n".join("%s  ID %s  %s  key: %s%s" % (
            x.get("role", ""), x.get("uid", ""), x.get("name", ""), x.get("staff_key", "-"),
            ("  stock: %s" % fmt(x.get("stock", 0))) if x.get("role") == "Reseller" else "")
            for x in (r or [])) or "No staff yet"
    sb.bind(on_release=lambda *a: _bg_call(lambda: s.admin_call("staff"), show_staff))
    col.add_widget(sb)
    col.add_widget(staff_txt)

    def add_stock(n):
        try:
            n = int(str(n).replace(",", ""))
        except Exception:
            return toast("Enter coins", C.red)
        if not uid.text.strip():
            return toast("Enter ID", C.red)
        _bg_call(lambda: s.admin_call("reseller_stock", {"uid": uid.text.strip(), "coins": n}),
                 lambda r, e: toast(e or ("ID %s stock: %s coins" % (uid.text, fmt((r or {}).get("stock", 0)))),
                                    C.red if e else C.mint))

    def set_role(rl):
        if not uid.text.strip():
            return toast("Enter ID", C.red)
        _bg_call(lambda: s.admin_call("set_role", {"uid": uid.text.strip(), "role": rl}),
                 lambda r, e: toast(e or ("ID %s is now %s%s" % (
                     uid.text, rl or "a normal user",
                     ("  -  Staff Key: %s (give it to them)" % r["staff_key"]) if (r or {}).get("staff_key") else "")),
                     C.red if e else C.mint))

    def send_coins(n):
        try:
            n = int(str(n).replace(",", ""))
        except Exception:
            return toast("Enter coins", C.red)
        if not uid.text.strip():
            return toast("Enter ID", C.red)
        _bg_call(lambda: s.admin_call("coins", {"uid": uid.text.strip(), "coins": n}),
                 lambda r, e: toast(e or ("%s coins sent to ID %s" % (fmt(n), uid.text)),
                                    C.red if e else C.mint))

    def block(on):
        if not uid.text.strip():
            return toast("Enter ID", C.red)
        what = "block" if on else "unblock"
        _bg_call(lambda: s.admin_call(what, {"uid": uid.text.strip(), "reason": "Owner"}),
                 lambda r, e: (toast(e or ("ID %s %s" % (uid.text, what)),
                                     C.red if e else C.mint), load()))

    # ---- settings ----
    from kivy.uix.slider import Slider
    sc = Card(orientation="vertical", size_hint_y=None, height=dp(330), spacing=dp(4))
    sc.add_widget(Text("[b]Settings[/b]", 16, size_hint_y=None, height=dp(24)))
    win_l = Text("", 13, size_hint_y=None, height=dp(20))
    win = Slider(min=0, max=100, step=1, size_hint_y=None, height=dp(36))
    luck_l = Text("", 13, size_hint_y=None, height=dp(20))
    luck = Slider(min=0, max=100, step=1, size_hint_y=None, height=dp(36))
    win.bind(value=lambda w, v: setattr(win_l, "text", "Game win chance: %d%%" % v))
    luck.bind(value=lambda w, v: setattr(luck_l, "text", "Lucky gift backup: %d%%" % v))
    notice = TextInput(hint_text="Notice to all", size_hint_y=None, height=dp(60),
                       background_color=rgba(C.soft), foreground_color=rgba(C.text))
    off_btn = Btn("", C.soft, C.text, 13, height=dp(42))
    state = {"off": False}

    def paint_off():
        off_btn.text = "App: OFF (for everyone)" if state["off"] else "App: RUNNING"
        off_btn.set_color(C.red if state["off"] else C.mint)
    off_btn.bind(on_release=lambda *a: (state.update(off=not state["off"]), paint_off()))
    save = Btn("Save settings", C.main, height=dp(44))
    for w in (win_l, win, luck_l, luck, notice, off_btn, save):
        sc.add_widget(w)
    col.add_widget(sc)

    def do_save(*a):
        payload = {"win_rate": win.value / 100.0, "lucky_backup": luck.value / 100.0,
                   "notice": notice.text, "app_off": state["off"]}
        _bg_call(lambda: s.admin_call("settings", payload),
                 lambda r, e: toast(e or "Settings saved", C.red if e else C.mint))
    save.bind(on_release=do_save)

    # ---- complaints + users ----
    rep_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    rep_box.bind(minimum_height=rep_box.setter("height"))
    col.add_widget(Text("[b]Complaints[/b]", 16, size_hint_y=None, height=dp(26)))
    col.add_widget(rep_box)
    users_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
    users_box.bind(minimum_height=users_box.setter("height"))
    col.add_widget(Text("[b]Users (newest first)[/b]", 16, size_hint_y=None, height=dp(26)))
    col.add_widget(users_box)
    out = Btn("Log out of owner panel", C.soft, C.text, 12, height=dp(40))
    out.bind(on_release=lambda *a: (s.d.update(admin_pass=""), s.save(), app().go("home")))
    col.add_widget(out)

    def load(*a):
        def got_settings(r, e):
            if r:
                win.value = round(float(r.get("win_rate", 0.45)) * 100)
                luck.value = round(float(r.get("lucky_backup", 0.6)) * 100)
                notice.text = r.get("notice") or ""
                state["off"] = bool(r.get("app_off"))
                paint_off()
        _bg_call(lambda: s.admin_call("settings"), got_settings)

        def got_users(us, e):
            users_box.clear_widgets()
            if e:
                stats.text = "Server: " + e[:60]
                return
            import time as _t
            online = sum(1 for u in us if u.get("last") and _t.time() * 1000 - u["last"] < 30000)
            blocked = sum(1 for u in us if u.get("blocked"))
            stats.text = "[b]Users: %d   |   Online: %d   |   Blocked: %d[/b]" % (
                len(us), online, blocked)
            for u in us[:60]:
                r = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
                r.add_widget(Text("%s  [color=999999]ID %s  SVIP%s  coins %s[/color]%s" % (
                    u.get("name") or "-", u.get("uid"), u.get("svip", 0), fmt(u.get("coins") or 0),
                    "  [color=ff5566]blocked[/color]" if u.get("blocked") else ""), 12))
                pick = Btn("Chuno", C.soft, C.text, 11, size_hint=(None, None), width=dp(64),
                           height=dp(34))
                pick.bind(on_release=lambda *a, i=u.get("uid"): (setattr(uid, "text", str(i)),
                                                                 setattr(info, "text", "ID %s chuna" % i)))
                r.add_widget(pick)
                users_box.add_widget(r)
        _bg_call(lambda: s.admin_call("users"), got_users)

        def got_reports(rs, e):
            rep_box.clear_widgets()
            for rp in (rs or [])[:30]:
                r = Card(orientation="vertical", size_hint_y=None, height=dp(96), padding=dp(8))
                r.add_widget(Text("[b]%s[/b] (ID %s) reported: %s" % (
                    rp.get("against_name", ""), rp.get("against", ""), rp.get("reason", "")), 12))
                bb = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
                b1 = Btn("Block", C.red, size=12, height=dp(34))
                b2 = Btn("OK", C.soft, C.text, 12, height=dp(34))
                b1.bind(on_release=lambda *a, rp=rp: _bg_call(
                    lambda: (s.admin_call("block", {"uid": rp.get("against"), "reason": "Complaint"}),
                             s.admin_call("report_done", {"key": rp.get("key")})),
                    lambda r_, e_: load()))
                b2.bind(on_release=lambda *a, rp=rp: _bg_call(
                    lambda: s.admin_call("report_done", {"key": rp.get("key")}),
                    lambda r_, e_: load()))
                bb.add_widget(b1)
                bb.add_widget(b2)
                r.add_widget(bb)
                rep_box.add_widget(r)
            if not rs:
                rep_box.add_widget(Text("No reports", 12, C.sub, size_hint_y=None,
                                        height=dp(22)))
        _bg_call(lambda: s.admin_call("reports"), got_reports)
    load()


def build_wallet(col):
    s = app().store
    top = Card(color=C.main, orientation="horizontal", size_hint_y=None, height=dp(110))
    top.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(70)))
    t = BoxLayout(orientation="vertical")
    t.add_widget(Text("Mere coins", 14, C.white))
    t.add_widget(Text("[b]%s[/b]" % "{:,}".format(s["coins"]), 28, C.white))
    top.add_widget(t)
    col.add_widget(top)
    col.add_widget(Text("[b]Get Coins[/b]", 17, size_hint_y=None, height=dp(28)))
    col.add_widget(Text("Demo mode: tap to get coins. Real payment "
                        "(JazzCash / Easypaisa / Google Play) will be added later.", 12, C.red,
                        size_hint_y=None))
    g = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
    g.bind(minimum_height=g.setter("height"))
    for rs, coins in PACKS:
        tl = Tile(A + "coin.png", "%s coins" % "{:,}".format(coins), "US $%s" % "{:,}".format(rs),
                  img=dp(44), size=14, size_hint_y=None, height=dp(116))
        tl.bind(on_release=lambda *a, c=coins: buy(c))
        g.add_widget(tl)
    col.add_widget(g)


def buy(coins):
    s = app().store
    if not s.d.get("owner_ok"):
        toast("Contact an official reseller or the owner (ID 143) to buy gold", C.gold)
        return
    before = s.svip()
    s.add(coins)
    s["recharged"] = s["recharged"] + coins
    after = s.svip()
    if after > before:
        toast("Congrats! You are now SVIP%d" % after, C.two)
    else:
        toast("+%s coins" % fmt(coins), C.mint)
    app().open_named("wallet")


def build_tasks(col):
    s = app().store
    s._new_day()
    col.add_widget(Text("Do daily tasks and earn coins", 14, C.sub, size_hint_y=None))
    for key, nm, coins in TASKS:
        r = Card(orientation="horizontal", size_hint_y=None, height=dp(68))
        r.add_widget(Image(source=A + "gift_star.png", size_hint_x=None, width=dp(36)))
        r.add_widget(Text("[b]%s[/b]\n+%s coins" % (nm, fmt(coins)), 14))
        if key in s["tasks_claimed"]:
            b = Btn("Received", C.soft, C.sub, 13, size_hint=(None, None), width=dp(92),
                    height=dp(40))
        elif key in s["tasks_done"]:
            b = Btn("Claim", C.mint, size=13, size_hint=(None, None), width=dp(92), height=dp(40))

            def claim(*a, k=key, c=coins):
                s["tasks_claimed"] = s["tasks_claimed"] + [k]
                s.add_free(c)
                toast("+%s coins" % fmt(c), C.mint)
                app().open_named("tasks")
            b.bind(on_release=claim)
        else:
            b = Btn("Baaki", C.soft, C.sub, 13, size_hint=(None, None), width=dp(92),
                    height=dp(40))
        r.add_widget(b)
        col.add_widget(r)


# =====================================================================
#  GAMES  (winning chance is set by the owner: admin "win_rate")
# =====================================================================
def bet_row(box, state):
    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    row.add_widget(Text("Bet:", 14, size_hint_x=None, width=dp(40)))
    btns = []
    for n in (100, 500, 1000, 5000):
        b = Btn(fmt(n), C.soft, C.text, 13, height=dp(40))
        btns.append((b, n))
        row.add_widget(b)

    def pick(n):
        state["bet"] = n
        for b, m in btns:
            b.set_color(C.two if m == n else C.soft)
            b.color = rgba(C.white if m == n else C.text)
    for b, n in btns:
        b.bind(on_release=lambda *a, n=n: pick(n))
    pick(100)
    box.add_widget(row)
    coins = Text("Coins: [b]%s[/b]" % fmt(app().store["coins"]), 14, size_hint_y=None,
                 height=dp(24))
    box.add_widget(coins)
    state["coins_lbl"] = coins


def pay(state, mult):
    s = app().store
    s.task("game")
    if mult > 0:
        s.add(state["bet"] * mult)
    state["coins_lbl"].text = "Coins: [b]%s[/b]" % fmt(s["coins"])
    app().refresh()


def wheel_game():
    mv, box = sheet("Lucky Wheel", 1.0)
    st = {"bet": 100, "busy": False}
    segs = [0, 2, 0, 1.5, 0, 3, 0, 5]          # 8 slices
    holder = FloatLayout()
    wheel = SpinImage(source=A + "wheel.png", size_hint=(None, None), size=(dp(250), dp(250)))
    pointer = Image(source=A + "gift_heart.png", size_hint=(None, None), size=(dp(36), dp(36)))
    holder.add_widget(wheel)
    holder.add_widget(pointer)

    def place(*a):
        wheel.center = holder.center
        pointer.center = (holder.center_x, holder.center[1] + dp(135))
    holder.bind(pos=place, size=place)
    box.add_widget(holder)
    labels = GridLayout(cols=4, size_hint_y=None, height=dp(48))
    for m in ("x5", "x3", "x2", "x1.5"):
        labels.add_widget(Text("[b]%s[/b]" % m, 15, C.main, halign="center"))
    box.add_widget(labels)
    res = Text("", 16, C.text, halign="center", size_hint_y=None, height=dp(28))
    box.add_widget(res)
    bet_row(box, st)
    go = Btn("SPIN", C.main, height=dp(50))
    box.add_widget(go)

    def spin(*a):
        if st["busy"]:
            return
        if not app().store.spend(st["bet"]):
            toast("Not enough coins", C.red)
            return
        st["busy"] = True
        s = app().store
        if s.win():
            weights = [5, 3, 2, 1]               # x1.5 most often, x5 rarely
            order = [3, 1, 5, 7]
            i = random.choices(order, weights=weights)[0]
        else:
            i = random.choice([i for i, m in enumerate(segs) if not m])
        # slice i (counted clockwise from the top) must stop under the pointer
        target = wheel.angle - (wheel.angle % 360) + 360 * 5 + (i * 45 + 22.5 + 90)
        a = Animation(angle=target, d=3.2, t="out_cubic")

        def done(*x):
            m = segs[i]
            pay(st, m)
            res.text = ("[b]You won! x%s = +%s[/b]" % (m, fmt(st["bet"] * m))) if m else \
                "Not this time... try again"
            st["busy"] = False
        a.bind(on_complete=done)
        a.start(wheel)
        res.text = "..."
    go.bind(on_release=spin)
    mv.open()


def football_game():
    mv, box = sheet("Penalty Kick", 1.0)
    st = {"bet": 100, "busy": False}
    field = FloatLayout()
    round_bg(field, (0.80, 0.94, 0.85), dp(20))
    goal = Widget(size_hint=(None, None))
    round_bg(goal, (1, 1, 1), dp(8), line=C.sub)
    keeper = Dot(C.two, size_hint=(None, None), size=(dp(54), dp(54)))
    ball = Image(source=A + "game_football.png", size_hint=(None, None), size=(dp(56), dp(56)))
    for w in (goal, keeper, ball):
        field.add_widget(w)

    def place(*a):
        goal.size = (field.width * 0.8, dp(120))
        goal.center = (field.center_x, field.top - dp(80))
        keeper.center = (field.center_x, field.top - dp(90))
        ball.center = (field.center_x, field.y + dp(60))
    field.bind(pos=place, size=place)
    box.add_widget(field)
    res = Text("Which side to shoot?", 16, halign="center", size_hint_y=None, height=dp(28))
    box.add_widget(res)
    bet_row(box, st)
    row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
    box.add_widget(row)

    def shoot(side):
        if st["busy"]:
            return
        if not app().store.spend(st["bet"]):
            toast("Not enough coins", C.red)
            return
        st["busy"] = True
        place()
        goal_in = app().store.win()
        sides = {"Left": -1, "Center": 0, "Right": 1}
        k = side if not goal_in else random.choice([x for x in sides if x != side])
        gx = field.center_x + sides[side] * field.width * 0.28
        kx = field.center_x + sides[k] * field.width * 0.28
        Animation(center_x=kx, d=0.45, t="out_quad").start(keeper)
        a = Animation(center_x=gx, center_y=field.top - dp(90), d=0.5, t="out_quad")

        def done(*x):
            pay(st, 2 if goal_in else 0)
            res.text = "[b]GOAL! +%s[/b]" % fmt(st["bet"] * 2) if goal_in else "The keeper saved it!"
            Clock.schedule_once(lambda dt: (place(), st.update(busy=False)), 1.2)
        a.bind(on_complete=done)
        a.start(ball)
    for sd in ("Left", "Center", "Right"):
        b = Btn(sd, C.main, height=dp(48))
        b.bind(on_release=lambda *a, sd=sd: shoot(sd))
        row.add_widget(b)
    mv.open()


def race_game():
    mv, box = sheet("Speed Race", 1.0)
    st = {"bet": 100, "busy": False, "pick": 0}
    track = BoxLayout(orientation="vertical", spacing=dp(6))
    round_bg(track, (0.93, 0.92, 0.98), dp(18))
    cars, lanes = [], []
    cols = [C.main, C.two, C.mint, C.gold]
    for i in range(4):
        lane = FloatLayout()
        car = Image(source=A + "gift_car.png", size_hint=(None, None), size=(dp(64), dp(44)),
                    color=(1, 1, 1, 1))
        tag = Dot(cols[i], size_hint=(None, None), size=(dp(14), dp(14)))
        lane.add_widget(car)
        lane.add_widget(tag)
        cars.append((car, tag))
        lanes.append(lane)
        track.add_widget(lane)

    def place(*a):
        for (car, tag), lane in zip(cars, lanes):
            car.pos = (lane.x + dp(6), lane.center_y - dp(22))
            tag.center = (car.x + dp(8), car.top)
    track.bind(pos=place, size=place)
    box.add_widget(track)
    res = Text("Pick your car", 16, halign="center", size_hint_y=None, height=dp(28))
    box.add_widget(res)
    bet_row(box, st)
    row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
    box.add_widget(row)

    def race(pick):
        if st["busy"]:
            return
        if not app().store.spend(st["bet"]):
            toast("Not enough coins", C.red)
            return
        st["busy"] = True
        place()
        winner = pick if app().store.win(0.66) else random.choice([i for i in range(4) if i != pick])
        times = [random.uniform(2.4, 3.2) for _ in range(4)]
        times[winner] = 2.0
        end = track.right - dp(76)
        for i, (car, tag) in enumerate(cars):
            a = Animation(x=end, d=times[i], t="in_out_quad")
            a.bind(on_progress=lambda *x, car=car, tag=tag: setattr(
                tag, "center", (car.x + dp(8), car.top)))
            a.start(car)

        def done(dt):
            pay(st, 3 if winner == pick else 0)
            res.text = ("[b]You won! +%s[/b]" % fmt(st["bet"] * 3)) if winner == pick \
                else "Car %d won" % (winner + 1)
            Clock.schedule_once(lambda dt: (place(), st.update(busy=False)), 1.5)
        Clock.schedule_once(done, 3.3)
    for i in range(4):
        b = Btn("Car %d" % (i + 1), cols[i], size=13, height=dp(48))
        b.bind(on_release=lambda *a, i=i: race(i))
        row.add_widget(b)
    mv.open()


def fruit_game():
    mv, box = sheet("Fruit Pick", 1.0)
    st = {"bet": 100, "busy": False}
    res = Text("Pick 1 of 3 - find the star to win!", 15, halign="center",
               size_hint_y=None, height=dp(44))
    box.add_widget(res)
    g = GridLayout(cols=3, spacing=dp(10))
    tiles = []
    for i in range(3):
        t = Tile(A + "game_fruit.png", "?", img=dp(90), size=18)
        tiles.append(t)
        g.add_widget(t)
    box.add_widget(g)
    bet_row(box, st)

    def reset(*a):
        for t in tiles:
            t.image.source = A + "game_fruit.png"
            t.label.text = "?"
        st["busy"] = False

    def pick(i):
        if st["busy"]:
            return
        if not app().store.spend(st["bet"]):
            toast("Not enough coins", C.red)
            return
        st["busy"] = True
        star = i if app().store.win(0.75) else random.choice([j for j in range(3) if j != i])
        for j, t in enumerate(tiles):
            t.image.source = A + ("gift_star.png" if j == star else "emo_oops.png")
            t.label.text = "Win" if j == star else ""
        win = star == i
        pay(st, 2.5 if win else 0)
        res.text = "[b]Found the star! +%s[/b]" % fmt(st["bet"] * 2.5) if win else \
            "The star was somewhere else"
        Clock.schedule_once(reset, 1.6)
    for i, t in enumerate(tiles):
        t.bind(on_release=lambda *a, i=i: pick(i))
    mv.open()


# =====================================================================
#  APP
# =====================================================================
class Home(Screen):
    TABS = [("Rooms", "mic"), ("Games", "game_wheel"), ("Chat", "ic_msg"), ("Family", "family"),
            ("Me", "avatar")]

    def __init__(self, **kw):
        super().__init__(name="home", **kw)
        with self.canvas.before:                    # starry dark background
            from kivy.graphics import Color as _C, Rectangle as _R
            _C(1, 1, 1, 1)
            self._bg = _R(source=A + "vibe_bg.jpg")
        self.bind(pos=lambda *a: setattr(self._bg, "pos", self.pos),
                  size=lambda *a: setattr(self._bg, "size", self.size))
        self.tab = "Rooms"
        self.box = BoxLayout(orientation="vertical")
        self.add_widget(self.box)
        self.draw()

    def draw(self):
        self.box.clear_widgets()
        top = BoxLayout(size_hint_y=None, height=dp(56), padding=(dp(16), dp(8)), spacing=dp(6))
        top.add_widget(Text("[b]Voice Chat[/b]", 22, C.main))
        coin = BoxLayout(size_hint_x=None, width=dp(120), spacing=dp(4), padding=(dp(8), dp(4)))
        round_bg(coin, C.soft, dp(18))
        coin.add_widget(Image(source=A + "coin.png", size_hint_x=None, width=dp(24)))
        coin.add_widget(Text("[b]%s[/b]" % fmt(app().store["coins"]), 14, wrap=False))
        top.add_widget(coin)
        self.box.add_widget(top)
        import chat_tab
        body = {"Rooms": RoomsTab, "Games": GamesTab, "Chat": chat_tab.ChatTab, "Family": FamilyTab,
                "Me": MeTab}[self.tab]
        self.box.add_widget(body())
        nav = BoxLayout(size_hint_y=None, height=dp(70), padding=(dp(8), dp(6)), spacing=dp(4))
        round_bg(nav, C.card, dp(24), shadow=True)
        for nm, pic in self.TABS:
            on = nm == self.tab
            t = Tile(A + pic + ".png", nm, img=dp(28), size=11, padding=dp(2),
                     color=C.soft if on else C.card)
            t.label.color = rgba(C.main if on else C.sub)
            t.bind(on_release=lambda *a, nm=nm: self.show(nm))
            nav.add_widget(t)
        self.box.add_widget(nav)

    def show(self, nm):
        self.tab = nm
        self.draw()


class VoiceChatApp(App):
    title = "VIBE WORLD"

    def build(self):
        try:
            return self._build()
        except Exception:
            return TextInput(text="App start error - send a screenshot:\n\n" +
                             traceback.format_exc(), readonly=True, font_size=dp(13))

    def _build(self):
        self.store = Store(self.user_data_dir)
        if self.store["theme"] not in THEMES or not self.store.d.get("vibe_v1"):
            self.store["theme"] = "Vibe Purple"    # VIBE WORLD purple glass look is the default
            self.store["vibe_v1"] = True
        C.apply(self.store["theme"])
        Window.clearcolor = rgba(C.bg)
        self.root_box = FloatLayout()
        self.make_ui()
        return self.root_box

    def on_start(self):
        Clock.schedule_once(lambda dt: self.ping(), 2)
        # owner who already logged in once: make sure the fixed ID 143 + tags are on
        try:
            if self.store.d.get("admin_pass") and not self.store.d.get("owner_ok"):
                Clock.schedule_once(lambda dt: claim_owner(), 3)
        except Exception:
            pass
        Clock.schedule_interval(lambda dt: self.ping(), 8)

    def ping(self):
        import threading

        def run():
            r = self.store.ping()
            if r:
                Clock.schedule_once(lambda dt: self.after_ping(r))
        threading.Thread(target=run, daemon=True).start()

    def after_ping(self, r):
        try:                                  # worldwide gifts: colourful glass banner at the top for everyone
            import worldgift
            worldgift.on_ping(r)
        except Exception:
            pass
        add = int(r.get("add_coins") or 0)
        if add > 0:
            self.store.add(add)
            self.store["recharged"] = self.store["recharged"] + add   # counts for SVIP
            try:
                import room_rewards
                if not self.store.d.get("owner_ok"):
                    room_rewards.add_bought(self.store, add)     # weekly / monthly rewards + VIP by buying
            except Exception:
                pass
            toast("+%s coins added to your ID!" % fmt(add), C.mint)
            self.refresh()
        take = int(r.get("take_coins") or 0)
        if take > 0:
            self.store["coins"] = max(0, self.store["coins"] - take)
            toast("-%s coins taken back by admin" % fmt(take), C.red)
            self.refresh()
        if r.get("name_denied") and r.get("name") and self.store.d.get("owner_ok"):
            claim_owner()                     # the owner is always ShutUp: tell the server again, keep the name
            self.store["name"] = "ShutUp"
        elif r.get("name_denied") and r.get("name"):
            self.store["name"] = r["name"]
            toast("The name ShutUp is reserved for the owner - your name was changed", C.red)
            self.refresh()
        if r.get("blocked"):
            self.lock("Your ID is blocked.\n" + (r.get("reason") or ""))
        elif r.get("app_off"):
            self.lock(r.get("notice") or "App is closed right now, please come back later.")
        else:
            self.unlock()
            note = r.get("notice") or ""
            if note and note != getattr(self, "_last_notice", ""):
                self._last_notice = note
                toast(note[:80], C.two)

    def lock(self, msg):
        if getattr(self, "_lock", None) is not None:
            self._lock_text.text = msg
            return
        lk = vbox(spacing=dp(14), padding=dp(30))
        round_bg(lk, C.bg, 0)
        lk.add_widget(Widget())
        lk.add_widget(Image(source=A + "emo_sad.png", size_hint_y=None, height=dp(110)))
        self._lock_text = Text(msg, 17, halign="center", size_hint_y=None)
        lk.add_widget(self._lock_text)
        lk.add_widget(Text("ID: %s" % self.store["uid"], 13, C.sub, halign="center",
                           size_hint_y=None))
        lk.add_widget(Widget())
        self._lock = lk
        self.root_box.add_widget(lk)

    def unlock(self):
        if getattr(self, "_lock", None) is not None:
            self.root_box.remove_widget(self._lock)
            self._lock = None

    def make_ui(self):
        self.root_box.clear_widgets()
        self.sm = ScreenManager(transition=SlideTransition(duration=0.22))
        self.home = Home()
        self.room = RoomScreen()
        self.sm.add_widget(self.home)
        self.sm.add_widget(self.room)
        self.root_box.add_widget(self.sm)

    def go(self, name, direction="left"):
        self.sm.transition.direction = direction
        if name == "home":
            self.home.draw()
        self.sm.current = name

    def open_named(self, which):
        if which == "family":
            self.home.show("Family")
            self.go("home")
            return
        builders = {"svip": ("SVIP", build_svip), "wallet": ("Wallet", build_wallet),
                    "tasks": ("Daily Tasks", build_tasks), "frames": ("Frames", build_frames),
                    "custom": ("Customize", build_custom),
                    "owner": ("Owner Panel", build_owner),
                    "staff": ("Staff Panel", __import__("staff").build_staff)}
        title, fn = builders[which]
        if self.sm.has_screen(which):
            self.sm.remove_widget(self.sm.get_screen(which))
        sc = page(title, fn)
        sc.name = which
        self.sm.add_widget(sc)
        self.sm.transition.direction = "left"
        if self.sm.current == which:
            self.sm.transition = NoTransition()
            self.sm.current = "home"
            self.sm.current = which
            self.sm.transition = SlideTransition(duration=0.22)
        else:
            self.sm.current = which

    def go_svip(self):
        self.open_named("svip")

    def enter_room(self, title, rid, seats):
        self.room.open_room(title, rid, seats)
        self.go("room")

    def refresh(self):
        if self.sm.current == "home":
            self.home.draw()

    def set_theme(self, nm):
        self.store["theme"] = nm
        C.apply(nm)
        Window.clearcolor = rgba(C.bg)
        tab = self.home.tab
        self.make_ui()
        self.home.show(tab)
        toast("Theme: " + nm)


# "svip" in go() means the SVIP page
_orig_go = VoiceChatApp.go


def _go(self, name, direction="left"):
    if name == "svip":
        return self.open_named("svip")
    return _orig_go(self, name, direction)


VoiceChatApp.go = _go


from kivy.base import ExceptionHandler, ExceptionManager


class ShowErrors(ExceptionHandler):
    def handle_exception(self, inst):
        try:
            toast("Error: " + " ".join(str(inst).split())[:140], C.red)
        except Exception:
            pass
        return ExceptionManager.PASS


ExceptionManager.add_handler(ShowErrors())
games2.M = sys.modules[__name__]
import games_free  # noqa: E402
games_free.M = sys.modules[__name__]
games3.M = sys.modules[__name__]
room_ui.M = sys.modules[__name__]
music.M = sys.modules[__name__]
import chat_tab  # noqa: E402
chat_tab.M = sys.modules[__name__]
import look2  # noqa: E402  (room, gifts, CP, profile, room info, SVIP like the reference)
look2.install(sys.modules[__name__])
try:
    import look3  # noqa: E402  (SVIP entry show + chat bubbles)
    look3.install(sys.modules[__name__])
except Exception:
    traceback.print_exc()
VIBE_ERR = ""
try:
    import vibe  # noqa: E402  (VIBE WORLD look: splash, particles, new bottom bar, games...)
    vibe.install(sys.modules[__name__])
except Exception:
    VIBE_ERR = traceback.format_exc()
    traceback.print_exc()
try:
    import look4  # noqa: E402  (one-part emoji panel, emoji over photo, round photos, flying kiss, header)
    look4.install(sys.modules[__name__])
except Exception:
    import traceback as _tb4
    print(_tb4.format_exc())

try:
    import store5  # noqa: E402  (Wallet Gold/Diamond, Store, Bag, Levels, Settings)
    store5.install(sys.modules[__name__])
except Exception:
    import traceback as _tb5
    print(_tb5.format_exc())

try:
    import look5  # noqa: E402  (clean Me tab, user card, my profile + equipped, visitors, room themes, owner tags)
    look5.install(sys.modules[__name__])
except Exception:
    import traceback as _tb6
    print(_tb6.format_exc())

try:
    import fx_real  # noqa: E402  (real SVGA/MP4 effects: luxury gifts, moving cars, chariots, pulse frames)
    fx_real.install(sys.modules[__name__])
except Exception:
    import traceback as _tb7
    print(_tb7.format_exc())

try:
    import login  # noqa: E402  (Google / phone login, same ID on every phone)
    login.install(sys.modules[__name__])
except Exception:
    import traceback as _tb10
    print(_tb10.format_exc())

try:
    import room_rewards  # noqa: E402  (spinning coin -> Room Rewards)
    room_rewards.install(sys.modules[__name__])
except Exception:
    import traceback as _tb9
    print(_tb9.format_exc())

try:
    import cp_link  # noqa: E402  (heart-line between CP partners on the mic)
    cp_link.install(sys.modules[__name__])
except Exception:
    import traceback as _tb8
    print(_tb8.format_exc())

if __name__ == "__main__":
    try:
        VoiceChatApp().run()
    except Exception:
        try:
            import os
            with open(os.path.join(App.get_running_app().user_data_dir, "crash.txt"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        raise

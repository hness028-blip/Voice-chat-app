# Headless click-through test (runs on GitHub, not in the app).
# Opens every tab, game, room panel and page, presses buttons, waits for game
# rounds, and prints every error with its full traceback.
import os
import sys
import time
import traceback

sys.path.insert(0, os.getcwd())
os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_METRICS_DENSITY", "1.375")   # same dp size as a 1080px phone
from kivy.config import Config
Config.set("graphics", "width", "540")
Config.set("graphics", "height", "1170")
os.makedirs("shots", exist_ok=True)

from kivy.base import ExceptionHandler, ExceptionManager
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView

ERRS = []


class Log(ExceptionHandler):
    def handle_exception(self, inst):
        tb = traceback.format_exc()
        ERRS.append(("clock/event", tb))
        print("!!! ERROR (clock/event)\n" + tb, flush=True)
        return ExceptionManager.PASS


ExceptionManager.handlers.insert(0, Log()) if hasattr(ExceptionManager, "handlers") else None
import main  # noqa: E402


STEPS = []


def step(name, wait=1.0):
    def deco(fn):
        STEPS.append((name, fn, wait))
        return fn
    return deco


def modals():
    return [w for w in Window.children if isinstance(w, ModalView)]


def close_modals():
    for m in modals():
        try:
            m.dismiss(animation=False)
        except Exception:
            ERRS.append(("dismiss", traceback.format_exc()))


def buttons(w):
    out = []
    for c in w.walk(restrict=True):
        if isinstance(c, ButtonBehavior) and c is not w:
            out.append(c)
    return out


def press_all(w, skip=("<", "x")):
    for b in buttons(w):
        if getattr(b, "text", None) in skip:
            continue
        try:
            b.dispatch("on_press")
            b.dispatch("on_release")
        except Exception:
            tb = traceback.format_exc()
            ERRS.append(("press %s" % type(b).__name__, tb))
            print("!!! ERROR pressing button\n" + tb, flush=True)


def shot(name):
    try:
        from kivy.graphics.opengl import GL_RGBA, GL_UNSIGNED_BYTE, glReadPixels
        from PIL import Image as PI
        w, h = Window.size
        data = glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE)
        PI.frombytes("RGBA", (w, h), data).transpose(PI.FLIP_TOP_BOTTOM).convert("RGB").save(
            "shots/" + name.replace(" ", "_") + ".jpg", quality=80)
    except Exception:
        print("screenshot failed " + traceback.format_exc(), flush=True)


def check_on_screen(label):
    for m in modals():
        x, y = m.pos
        w, h = m.size
        if y < -2 or x < -2 or y + h > Window.height + 2 or x + w > Window.width + 2:
            msg = "%s: panel off screen pos=%s size=%s window=%s" % (label, m.pos, m.size, Window.size)
            ERRS.append(("layout", msg))
            print("!!! " + msg, flush=True)
        print("  panel %s pos=%s size=%s (window %s)" % (label, [int(v) for v in m.pos],
              [int(v) for v in m.size], Window.size), flush=True)


app = None
GAMES = [("tic_tac_toe", lambda: main.games_free.tic_tac_toe()),
         ("quiz", lambda: main.games_free.quiz()),
         ("word", lambda: main.games_free.word_game()),
         ("spin", lambda: main.games_free.spin_wheel()),
         ("room_games", lambda: main.games_free.open_room_games())]


def run_all(dt):
    if getattr(main, "VIBE_ERR", ""):
        ERRS.append(("vibe install", main.VIBE_ERR))
        print("!!! VIBE INSTALL ERROR\n" + main.VIBE_ERR, flush=True)
    a = main.App.get_running_app()
    a.store["coins"] = 10000000
    seq = []
    for tab in ("Rooms", "Games", "Chat", "Family", "Me", "Rooms"):
        seq.append(("tab " + tab, lambda t=tab: a.home.show(t), 0.8))
        seq.append(("shot tab " + tab, lambda t=tab: shot("tab_" + t), 0.2))
    for nm, fn in (("edit profile", lambda: main.social.edit_profile()),
                   ("search user", lambda: main.social.search_user("123456")),
                   ("user profile", lambda: main.social.user_profile("123456", "Test")),
                   ("my people", lambda: main.social.my_profile_lists("friends")),
                   ("rewards daily", lambda: main.rewards.open_page("daily")),
                   ("rewards missions", lambda: main.rewards.open_page("missions")),
                   ("rewards badges", lambda: main.rewards.open_page("badges")),
                   ("leaderboard", lambda: main.rewards.open_page("leaderboard", "XP")),
                   ("reward history", lambda: main.rewards.open_page("history")),
                   ("events", lambda: __import__("home_vibe").open_events()),
                   ("notifications", lambda: __import__("vibe").open_notifications())):
        seq.append((nm, fn, 1.0))
        seq.append(("shot " + nm, lambda nm=nm: shot(nm.replace(" ", "_")), 0.2))
        seq.append(("press " + nm, lambda: [press_all(m, skip=("Choose from gallery",)) for m in modals()], 1.5))
        seq.append(("close " + nm, close_modals, 0.5))
    seq.append(("chat thread", lambda: main.chat_tab.open_thread("123456", "Test"), 0.8))
    seq.append(("shot chat thread", lambda: shot("chat_thread"), 0.2))
    seq.append(("close chat", close_modals, 0.5))
    for nm, fn in GAMES:
        seq.append(("open game " + nm, fn, 1.0))
        seq.append(("layout " + nm, lambda nm=nm: check_on_screen(nm), 0.1))
        seq.append(("shot " + nm, lambda nm=nm: shot("game_" + nm), 0.3))
        seq.append(("bet " + nm, lambda: [press_all(m) for m in modals()], 15.0))
        seq.append(("shot2 " + nm, lambda nm=nm: shot("game_" + nm + "_after"), 0.3))
        seq.append(("bet again " + nm, lambda: [press_all(m) for m in modals()], 15.0))
        seq.append(("close " + nm, close_modals, 0.5))
    for pg in ("svip", "wallet", "tasks", "frames", "custom", "owner", "staff", "store", "bag", "levels", "settings"):
        seq.append(("page " + pg, lambda p=pg: a.open_named(p), 0.8))
        seq.append(("shot page " + pg, lambda p=pg: shot("page_" + p), 0.2))
        seq.append(("press page " + pg, lambda: press_all(a.sm.current_screen, skip=("<", "x", "Buy", "Recharge", "Delete", "Clean")), 1.0))
        seq.append(("close page " + pg, close_modals, 0.3))
    seq.append(("back home", lambda: a.go("home", "right"), 0.5))
    seq.append(("enter room", lambda: a.enter_room("Test Room", "123", 15), 1.5))
    seq.append(("take seat", lambda: a.room.take_seat(a.room.seats[3]), 1.0))
    seq.append(("shot room", lambda: shot("room"), 0.2))
    seq.append(("close", close_modals, 0.3))
    for i, nm in enumerate(["chat", "emoji", "mic", "gift", "game", "menu", "msg"]):
        def opener(i=i):
            bar = a.room.mic_btn.parent.parent
            cells = list(reversed(bar.children))
            btn = cells[i].children[1]
            btn.dispatch("on_press")
            btn.dispatch("on_release")
        seq.append(("room icon " + nm, opener, 1.0))
        seq.append(("shot icon " + nm, lambda nm=nm: shot("room_" + nm), 0.2))
        seq.append(("press inside " + nm, lambda: [press_all(m) for m in modals()[:1]], 6.0))
        seq.append(("close " + nm, close_modals, 0.6))
    import look2
    for nm, fn in (("profile_me", lambda: look2.open_profile_page()),
                   ("profile_other", lambda: a.room.open_profile(next(x for x in a.room.seats if x.user and x is not a.room.my_seat))),
                   ("room_info", lambda: look2.open_room_info(a.room)),
                   ("make_cp", lambda: look2.make_cp(a.room, next(x for x in a.room.seats if x.user and x is not a.room.my_seat))),
                   ("svip", lambda: look2.open_svip_page()),
                   ("svip8", lambda: look2.open_svip_page(8)),
                   ("win_banner", lambda: look2.win_banner("Bounty Football", 45000)),
                   ("my_profile", lambda: __import__("look5").my_profile_page()),
                   ("visitors", lambda: __import__("look5").visitors_page()),
                   ("room_themes", lambda: __import__("look5").themes_picker(a.room)),
                   ("user_card_owner", lambda: __import__("look5").user_card("ShutUp", "143", 8)),
                   ("as_owner", lambda: (a.store.d.update({"owner_ok": True, "uid": "143", "name": "ShutUp", "frame": "svip4",
                                                           "family": "Kings", "car": "xcar_dragon"}), a.store.svip)),
                   ("my_profile_owner", lambda: __import__("look5").my_profile_page()),
                   ("my_card_owner", lambda: __import__("look5").user_card("ShutUp", "143", 8)),
                   ("profile_me_owner", lambda: look2.open_profile_page()),
                   ("svip_owner", lambda: look2.open_svip_page(4)),
                   ("own_user_profile", lambda: main.social.user_profile("143", "ShutUp")),
                   ("fx_dragon", lambda: __import__("fx_real").play(a.room, "fx_car_dragon", label="test")),
                   ("svga_real_dragon", lambda: a.room.fx.add_widget(__import__("svga_player").SvgaView("dragon_car_entry", loops=1, size_hint=(None, None), size=(400, 225)))),
                   ("svga_real_badge", lambda: a.room.fx.add_widget(__import__("svga_player").SvgaView("badge_flame", loops=1, size_hint=(None, None), size=(150, 150)))),
                   ("art_owner", lambda: a.room.fx.add_widget(__import__("art").Art("bd_owner", size_hint=(None, None), size=(120, 120)))),
                   ("art_np", lambda: a.room.fx.add_widget(__import__("art").Art("np_dragon_ruby", size_hint=(None, None), size=(200, 75)))),
                   ("art_win", lambda: __import__("art").show_win("You win!")),
                   ("bear_sticker", lambda: a.room.my_seat and a.room.my_seat.show_emoji("assets/emo_bear_arab.zip")),
                   ("seat_preview", lambda: __import__("store5").play_preview("seatskin_throne", "seat", svga="seat_throne")),
                   ("fx_bluedragon_svga", lambda: __import__("fx_real").play(a.room, "fx_car_bluedragon", label="svga")),
                   ("frame_vip4", lambda: (a.store.d.update({"frame": "pulse_vip4"}), __import__("look5").my_profile_page())),
                   ("fx_crown", lambda: a.room.play_gift("fx_crown_icon", 1, 99999, 0)),
                   ("gift_fx", lambda: a.room.play_gift("gift_rose", 3, 2000, 500)),
                   ("fx_lion", lambda: a.room.play_gift("fx_lion_icon", 1, 59999, 0)),
                   ("fx_chariot", lambda: __import__("fx_real").play(a.room, "fx_chariot_gold", label="test")),
                   ("fx_car_ruby", lambda: __import__("fx_real").play(a.room, "fx_car_ruby")),
                   ("fx_chest", lambda: a.room.play_gift("fx_chest_icon", 1, 29999, 0)),
                   ("fx_hearts", lambda: a.room.play_gift("fx_hearts_icon", 1, 9999, 0)),
                   ("fx_entry", lambda: __import__("look3").entry_show(a.room)),
                   ("emoji_panel", lambda: __import__("look4").open_emojis(a.room)),
                   ("emoji_on_photo", lambda: (a.room.my_seat or a.room.seats[3]).show_emoji("emo_vw_love")),
                   ("fly_kiss", lambda: __import__("look4").fly(a.room, a.room.my_seat or a.room.seats[3], "emo_vw_kiss", "emo_vw_heart"))):
        seq.append(("open " + nm, fn, 1.2))
        seq.append(("shot " + nm, lambda nm=nm: shot(nm), 0.2))
        seq.append(("press " + nm, lambda: [press_all(m, skip=("<", "x", "[b]<[/b]")) for m in modals()[:1]], 1.0))
        seq.append(("close " + nm, close_modals, 0.6))
    seq.append(("leave room", lambda: a.go("home", "right"), 1.0))
    run_seq(seq, 0)


def run_seq(seq, i):
    if i >= len(seq):
        return finish()
    name, fn, wait = seq[i]
    print("-> " + name, flush=True)
    try:
        fn()
    except Exception:
        tb = traceback.format_exc()
        ERRS.append((name, tb))
        print("!!! ERROR in step %s\n%s" % (name, tb), flush=True)
    Clock.schedule_once(lambda dt: run_seq(seq, i + 1), wait)


def finish():
    print("\n================ SMOKE RESULT: %d problem(s) ================" % len(ERRS), flush=True)
    seen = set()
    for where, tb in ERRS:
        key = tb.strip().splitlines()[-1] if tb.strip() else tb
        if (where, key) in seen:
            continue
        seen.add((where, key))
        print("### " + where + "\n" + tb, flush=True)
    main.App.get_running_app().stop()
    os._exit(1 if ERRS else 0)


class T(main.VoiceChatApp):
    def on_start(self):
        Clock.schedule_once(run_all, 2)


if __name__ == "__main__":
    T().run()

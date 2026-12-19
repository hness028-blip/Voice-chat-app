# Room Music + Video player (was "coming soon").
# Songs: picked from the phone or a link; they play through the room voice, so people
# in the room hear them while you are on the mic. Videos: full-screen player.
import traceback

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.utils import platform

M = None  # main module, set by main.py
ANDROID = platform == "android"
_PICK_SONG = 7741
_PICK_VIDEO = 7742


def _java():
    from jnius import autoclass
    return autoclass("org.shutup.vc.VcMusic"), autoclass("org.kivy.android.PythonActivity").mActivity


def _pick(kind, done):
    if not ANDROID:
        return M.toast("Works on the phone only")
    try:
        from jnius import autoclass
        from android import activity
    except Exception:
        return M.toast("Works on the phone only")
    Intent = autoclass("android.content.Intent")
    req = _PICK_SONG if kind == "audio" else _PICK_VIDEO

    def on_result(r, res, data):
        if r != req:
            return
        try:
            activity.unbind(on_activity_result=on_result)
        except Exception:
            pass
        if res != -1 or data is None:
            return
        try:
            Mus, act = _java()
            uri = data.getData().toString()
            name = uri.rsplit("/", 1)[-1][-40:] or kind
            path = Mus.copy(act, uri, name + (".mp3" if kind == "audio" else ".mp4"))
            if not path:
                return Clock.schedule_once(lambda dt: M.toast("Could not open that file", M.C.red), 0)
            Clock.schedule_once(lambda dt: done(path, name), 0)
        except Exception:
            print(traceback.format_exc())
    activity.bind(on_activity_result=on_result)
    i = Intent(Intent.ACTION_GET_CONTENT)
    i.setType("audio/*" if kind == "audio" else "video/*")
    autoclass("org.kivy.android.PythonActivity").mActivity.startActivityForResult(i, req)


def play_song(room, src, title):
    if not ANDROID:
        return M.toast("Works on the phone only")
    Mus, act = _java()
    r = str(Mus.play(act, src, title))
    if r == "room":
        M.toast("Playing in the room: %s" % title, M.C.mint)
        try:
            room.say_sys("%s is playing music: %s" % (M.app().store.d.get("name", "Someone"), title))
        except Exception:
            pass
    elif r == "phone":
        M.toast("Playing on your phone (take a mic so the room hears it)", M.C.mint)
    else:
        M.toast("Can't play: %s" % r, M.C.red)


def play_video(src):
    if not ANDROID:
        return M.toast("Works on the phone only")
    Mus, act = _java()
    Mus.video(act, src)


def open_music(room):
    import look2
    mv, box = look2.panel(0.6)
    box.add_widget(M.Text("[b]Music & Video[/b]", 17, M.C.white, size_hint_y=None, height=dp(28)))
    now = ""
    if ANDROID:
        try:
            Mus, _ = _java()
            now = str(Mus.nowPlaying() or "")
        except Exception:
            pass
    box.add_widget(M.Text(("Now playing: [b]%s[/b]" % now) if now else "Nothing playing", 13, M.C.sub,
                          size_hint_y=None, height=dp(22)))
    col = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
    col.bind(minimum_height=col.setter("height"))

    def btn(t, fn, color=None):
        b = M.Btn(t, color or M.C.main, None, 14, height=dp(42))
        b.bind(on_release=lambda *a: fn())
        col.add_widget(b)

    def song():
        mv.dismiss()
        _pick("audio", lambda p, n: play_song(room, p, n))

    def video():
        mv.dismiss()
        _pick("video", lambda p, n: play_video(p))

    link = TextInput(hint_text="Paste a song or video link (https://...)", multiline=False,
                     size_hint_y=None, height=dp(40), font_size=dp(13))
    col.add_widget(link)

    def play_link(as_video):
        u = link.text.strip()
        if not u.startswith("http"):
            return M.toast("Paste a link that starts with http", M.C.red)
        mv.dismiss()
        if as_video:
            play_video(u)
        else:
            play_song(room, u, u.rsplit("/", 1)[-1][:30] or "link")

    row = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(42))
    for t, v in (("Play song link", False), ("Play video link", True)):
        b = M.Btn(t, M.C.soft, M.C.text, 13, height=dp(42))
        b.bind(on_release=lambda *a, v=v: play_link(v))
        row.add_widget(b)
    col.add_widget(row)
    btn("Pick a song from phone", song)
    btn("Pick a video from phone", video)

    def pause():
        if ANDROID:
            Mus, _ = _java()
            Mus.pause(not Mus.isPaused())
            M.toast("Resumed" if not Mus.isPaused() else "Paused")
        mv.dismiss()

    def stop():
        if ANDROID:
            Mus, _ = _java()
            Mus.stop()
        M.toast("Music stopped")
        mv.dismiss()

    if now:
        btn("Pause / Resume", pause, M.C.soft)
        btn("Stop music", stop, M.C.red)
    box.add_widget(col)
    mv.open()

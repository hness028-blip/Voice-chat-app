"""Login for VIBE WORLD with Google or a phone number (same Firebase as Second).
The app opens the login page in the browser with a one-time code, then checks the server
every 2 seconds until the login is done, and keeps the same VIBE ID on every phone."""
import json
import random
import string
import threading
import traceback

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.modalview import ModalView
from kivy.uix.behaviors import ButtonBehavior

from ui import Text, round_bg

BASE = "https://shutup.hness028.workers.dev"
M = None


class _Tap(ButtonBehavior, BoxLayout):
    pass


def _get(url):
    import ssl
    import urllib.request
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = None
    req = urllib.request.Request(url, headers={"User-Agent": "vibeworld"})
    with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
        return json.loads(r.read().decode())


def _open(url):
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
    except Exception:
        import webbrowser
        webbrowser.open(url)


def logged_in(s):
    return bool(s.d.get("acct"))


def start_login(on_done=None):
    from kivy.app import App
    s = App.get_running_app().store
    code = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(20))
    _open("%s/vibe/login?c=%s&u=%s" % (BASE, code, s["uid"]))
    st = {"n": 0}

    def poll(dt):
        st["n"] += 1
        if st["n"] > 90:                       # 3 minutes: not done, ask again
            Clock.schedule_once(lambda d: login_sheet(), 0.2)
            return False

        def run():
            try:
                r = _get("%s/vibe/login/get?c=%s" % (BASE, code))
            except Exception:
                return
            if r.get("ok"):
                Clock.schedule_once(lambda d: _apply(s, r, on_done))
        threading.Thread(target=run, daemon=True).start()
        return not st.get("done")
    st_ev = Clock.schedule_interval(poll, 2)
    st["ev"] = st_ev

    def _stop(*a):
        st["done"] = True
        st_ev.cancel()
    st["stop"] = _stop
    _pending.append(st)


_pending = []


def _apply(s, r, on_done):
    for st in _pending:
        st["stop"]()
    _pending.clear()
    try:
        s.d["acct"] = r.get("acct", "")
        s.d["login_how"] = r.get("how", "")
        uid = str(r.get("uid") or "")
        if uid and uid != str(s["uid"]) and not s.d.get("owner_ok"):
            s["uid"] = uid                     # same ID as on the other phone
        if r.get("name") and s["name"] in ("", "Guest", "User"):
            s["name"] = r["name"]
        s.save()
        M.toast("Logged in with %s - your ID %s" % ("phone" if r.get("how") == "phone" else "Google", s["uid"]))
        try:
            M.app().refresh()
        except Exception:
            pass
        if on_done:
            on_done()
    except Exception:
        traceback.print_exc()


def login_sheet(force=False):
    from kivy.app import App
    s = App.get_running_app().store
    if logged_in(s) and not force:
        return
    # no ID without Google / phone login: the sheet can't be closed or skipped
    mv = ModalView(size_hint=(0.9, None), height=dp(300), auto_dismiss=False,
                   background="", background_color=(0, 0, 0, 0.55))
    box = BoxLayout(orientation="vertical", padding=(dp(18), dp(16)), spacing=dp(12))
    round_bg(box, (1.0, 0.96, 0.92, 1), dp(26))
    box.add_widget(Text("[b]Welcome to VIBE WORLD[/b]", 21, (0.55, 0.20, 0.05), halign="center", size_hint_y=None, height=dp(34)))
    box.add_widget(Text("Login so your ID, coins and level stay yours on every phone.", 14, (0.35, 0.25, 0.2),
                        halign="center", size_hint_y=None, height=dp(40)))

    def btn(t, col, tc, fn):
        b = _Tap(size_hint_y=None, height=dp(52))
        round_bg(b, col, dp(26))
        b.add_widget(Text("[b]%s[/b]" % t, 17, tc, halign="center"))
        b.bind(on_release=lambda *a: fn())
        box.add_widget(b)
    def go():
        mv.dismiss()
        start_login()
    btn("Continue with Google", (1, 1, 1, 1), (0.2, 0.2, 0.2), go)
    btn("Continue with phone number", (0.95, 0.45, 0.10, 1), (1, 1, 1), go)
    mv.add_widget(box)
    mv.open()


def install(main):
    global M
    M = main
    App = main.VibeApp if hasattr(main, "VibeApp") else None
    try:
        from kivy.app import App as _A
        cls = type(_A.get_running_app()) if _A.get_running_app() else None
    except Exception:
        cls = None
    target = App or cls
    if target is None:
        # find the App subclass in main
        from kivy.app import App as _A
        for v in vars(main).values():
            if isinstance(v, type) and issubclass(v, _A) and v is not _A:
                target = v
                break
    if target is None:
        return
    old = target.on_start

    def on_start(self, *a, **kw):
        r = old(self, *a, **kw)
        try:
            if not self.store.d.get("owner_ok") and not logged_in(self.store):
                Clock.schedule_once(lambda dt: login_sheet(), 2.5)
        except Exception:
            traceback.print_exc()
        return r
    target.on_start = on_start


def logout():
    """Leave the account on this phone: Google/number link and owner login end, coins stay."""
    from kivy.app import App
    s = App.get_running_app().store
    mv = ModalView(size_hint=(0.86, None), height=dp(220), background="", background_color=(0, 0, 0, 0.55))
    box = BoxLayout(orientation="vertical", padding=(dp(18), dp(16)), spacing=dp(12))
    round_bg(box, (1.0, 0.96, 0.92, 1), dp(24))
    box.add_widget(Text("[b]Log out?[/b]", 20, (0.55, 0.2, 0.05), halign="center", size_hint_y=None, height=dp(30)))
    box.add_widget(Text("You leave this account on this phone. Log in again any time.", 14, (0.35, 0.25, 0.2),
                        halign="center", size_hint_y=None, height=dp(40)))
    row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))

    def go(*a):
        for k in ("acct", "login_how", "owner_ok", "admin_pass"):
            s.d.pop(k, None)
        s.save()
        mv.dismiss()
        M.toast("Logged out")
        Clock.schedule_once(lambda dt: login_sheet(force=True), 0.5)
    for t, col, tc, fn in (("Cancel", (0.9, 0.86, 0.82, 1), (0.4, 0.35, 0.3), lambda *a: mv.dismiss()),
                           ("Log out", (0.95, 0.35, 0.15, 1), (1, 1, 1), go)):
        b = _Tap()
        round_bg(b, col, dp(24))
        b.add_widget(Text("[b]%s[/b]" % t, 16, tc, halign="center"))
        b.bind(on_release=fn)
        row.add_widget(b)
    box.add_widget(row)
    mv.add_widget(box)
    mv.open()

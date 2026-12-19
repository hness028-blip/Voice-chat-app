# In-app "Update available": checks the GitHub Releases page for a newer build,
# then downloads the APK in the phone's browser/downloader; the user taps Install.
import json
import threading

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView

REPO = "hness028-blip/Voice-chat-app"
API = "https://api.github.com/repos/%s/releases/latest" % REPO


def my_build():
    try:
        return int(json.load(open("build_no.json"))["build"])
    except Exception:
        return 0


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


def _show(new, url):
    mv = ModalView(size_hint=(0.86, None), height=dp(220), auto_dismiss=True,
                   background_color=(0, 0, 0, 0.6))
    box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
    box.add_widget(Label(text="[b]Update available[/b]", markup=True, font_size=dp(20)))
    box.add_widget(Label(text="New VIBE WORLD build %d is ready.\nTap Update, then Install." % new,
                         halign="center", font_size=dp(14)))
    row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
    later = Button(text="Later", background_color=(0.35, 0.3, 0.45, 1))
    go = Button(text="Update", bold=True, background_color=(0.55, 0.25, 0.95, 1))
    later.bind(on_release=lambda *a: mv.dismiss())

    def upd(*a):
        mv.dismiss()
        _open(url)
    go.bind(on_release=upd)
    row.add_widget(later)
    row.add_widget(go)
    box.add_widget(row)
    mv.add_widget(box)
    mv.open()


def check(silent=True):
    mine = my_build()
    if not mine:
        return

    def run():
        try:
            import ssl
            import urllib.request
            try:
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ctx = None
            req = urllib.request.Request(API, headers={"User-Agent": "vibeworld"})
            with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
                d = json.loads(r.read().decode())
            new = int(str(d.get("tag_name", "build-0")).split("-")[-1])
            url = None
            for a in d.get("assets", []):
                if a.get("name", "").endswith(".apk"):
                    url = a.get("browser_download_url")
            if new > mine and url and new != _shown["n"]:
                _shown["n"] = new
                Clock.schedule_once(lambda dt: _show(new, "https://shutup.hness028.workers.dev/vibe"))
        except Exception as e:
            print("update check failed", e)
    threading.Thread(target=run, daemon=True).start()


_shown = {"n": 0}


def install(main):
    Clock.schedule_once(lambda dt: check(), 10)
    Clock.schedule_interval(lambda dt: check(), 30 * 60)     # keeps checking while the app is open

# Real voice in rooms (Agora). The app stays usable without it (on a computer,
# or if the voice service can't start) - then rooms just have no real sound.
import json
import threading

from kivy.clock import Clock
from kivy.utils import platform

ANDROID = platform == "android"
Voice = None
if ANDROID:
    try:
        from jnius import autoclass
        Voice = autoclass("org.shutup.vc.VcVoice")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
    except Exception:
        Voice = None


def ask_mic(after):
    if not ANDROID:
        return after(False)
    try:
        from android.permissions import Permission, check_permission, request_permissions
        if check_permission(Permission.RECORD_AUDIO):
            return after(True)
        request_permissions([Permission.RECORD_AUDIO],
                            lambda p, g: Clock.schedule_once(lambda dt: after(all(g))))
    except Exception:
        after(True)


class RoomVoice:
    """One room's voice connection."""

    def __init__(self, store):
        self.store = store
        self.channel = None
        self.seat = 0
        self.ok = False
        self.muted = False
        self.status = ""
        self.names = {}

    @property
    def my_id(self):
        try:
            return int(self.store["uid"])
        except Exception:
            return 0

    def available(self):
        return Voice is not None

    def _token(self, agora_uid):
        r = self.store._post("/vc/token", {"uid": self.store["uid"], "channel": self.channel,
                                          "agora_uid": agora_uid})
        if not r or not r.get("token"):
            raise Exception((r or {}).get("error", "no token"))
        return r

    def _join(self, seat):
        agora_uid = self.my_id * 100 + seat
        try:
            r = self._token(agora_uid)
            if not Voice.init(PythonActivity.mActivity, r["app_id"]):
                raise Exception(str(Voice.lastError()))
            Voice.leave()
            try:
                Voice.setKeep(str(self.store.admin.get("server", "")), str(self.store["uid"]),
                              bool(getattr(self, "muted", False)))
            except Exception:
                pass
            code = Voice.join(r["token"], self.channel, agora_uid, seat > 0)
            if code != 0:
                raise Exception("join %s" % code)
            self.ok, self.status = True, ""
        except Exception as e:
            self.ok, self.status = False, str(e)

    def enter(self, rid):
        if not self.available():
            return
        self.channel = "room_%s" % rid
        self.seat = 0
        threading.Thread(target=self._join, args=(0,), daemon=True).start()

    def sit(self, seat):
        """seat 0 = off the mic (only listen)."""
        if not self.available() or not self.channel:
            return
        self.seat = seat
        threading.Thread(target=self._join, args=(seat,), daemon=True).start()

    def leave(self):
        if self.available():
            try:
                Voice.leave()
            except Exception:
                pass
        self.channel = None
        self.ok = False

    def people(self):
        """[(app_id, seat, volume)] of others in the room who are on a seat."""
        if not self.available() or not self.channel:
            return []
        out = []
        try:
            raw = str(Voice.users() or "")
        except Exception:
            return []
        for part in raw.split(","):
            if ":" not in part:
                continue
            u, v = part.split(":")
            u = int(u)
            if u // 100 == self.my_id:
                continue
            out.append((u // 100, u % 100, int(v)))
        return out

    def mute(self, m):
        self.muted = bool(m)
        if self.available():
            try:
                Voice.mute(bool(m))
            except Exception:
                pass

    def speaker(self, on):
        if self.available():
            try:
                Voice.speaker(bool(on))
            except Exception:
                pass

    def my_volume(self):
        try:
            return int(Voice.myVolume())
        except Exception:
            return 0

    def fetch_names(self, ids):
        import time as _tm
        # names / VIP / SVIP / levels are fetched again every minute so new badges show up
        if _tm.time() - getattr(self, "_names_at", 0) > 60:
            self._names_at = _tm.time()
            need = list(ids)
        else:
            need = [i for i in ids if i not in self.names]
        if not need:
            return

        def run():
            try:
                r = self.store._post("/vc/names", {"uids": need}) or {}
                for k, v in r.items():
                    self.names[int(k)] = v
            except Exception:
                pass
        threading.Thread(target=run, daemon=True).start()

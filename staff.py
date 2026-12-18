# VIBE WORLD - Staff Panel for Super Admin / Manager / Admin / CS / Reseller.
# The owner (ID 143) gives a role from the Owner Panel; the server makes a 6-digit
# staff key for that ID. The staff person opens Me > Staff Panel, enters the key once,
# and gets only the buttons their role allows:
#   Super Admin: block/unblock, give Admin/Reseller/CS/Host/Agency/BD/Agent roles, complaints
#   Manager / Admin: block/unblock, complaints      CS: complaints
#   Reseller: sell coins from their own stock (the owner adds stock) to any ID
import json

from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput

from ui import Btn, C, Card, Text, fmt, rgba

STAFF_ROLES = ("Super Admin", "Manager", "Admin", "CS", "Reseller")


def _M():
    import sys
    for n in ("main", "__main__"):
        m = sys.modules.get(n)
        if m is not None and callable(getattr(m, "app", None)) and hasattr(m, "_bg_call"):
            return m
    return __import__("main")


def staff_call(s, what, payload):
    """POST /vc/staff/<what>; returns (result, error-text)."""
    import ssl
    import urllib.error
    import urllib.request
    url = (s.admin.get("server") or "").rstrip("/")
    if not url:
        return None, "Server set nahi hai"
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = None
    body = dict(payload or {})
    body["uid"] = s["uid"]
    body["key"] = s.d.get("staff_key", "")
    req = urllib.request.Request(url + "/vc/staff/" + what, data=json.dumps(body).encode(),
                                 headers={"User-Agent": "VoiceChatApp",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            return json.loads(r.read().decode()), None
    except urllib.error.HTTPError as e:
        try:
            return None, json.loads(e.read().decode()).get("error", "HTTP %s" % e.code)
        except Exception:
            return None, "HTTP %s" % e.code
    except Exception as e:
        return None, "Server tak nahi pohncha: %s" % e


def is_staff(s):
    return s.d.get("role", "") in STAFF_ROLES


def build_staff(col):
    M = _M()
    s = M.app().store
    toast = M.toast

    def call(what, payload, ok_msg, after=None):
        def run():
            return staff_call(s, what, payload)

        def done(r, err):
            res, e = r if r else (None, err)
            if e:
                toast(e, C.red)
            else:
                toast(ok_msg(res) if callable(ok_msg) else ok_msg, C.mint)
                if after:
                    after(res)
        M._bg_call(run, done)

    def field(hint, numeric=False):
        t = TextInput(hint_text=hint, multiline=False, size_hint_y=None, height=dp(44),
                      input_filter="int" if numeric else None,
                      background_color=rgba(C.soft), foreground_color=rgba(C.text))
        return t

    role = s.d.get("role", "")
    col.add_widget(Text("[b]%s[/b]  -  ID %s" % (role or "No role", s["uid"]), 16,
                        size_hint_y=None, height=dp(28)))
    if not s.d.get("staff_key"):
        col.add_widget(Text("Owner se mila hua 6-digit Staff Key likhein.", 13, C.sub,
                            size_hint_y=None, height=dp(24)))
        k = field("Staff Key", True)
        col.add_widget(k)
        b = Btn("Open", C.main)
        col.add_widget(b)

        def check(*a):
            s.d["staff_key"] = k.text.strip()

            def ok(res):
                s.d["role"] = res.get("role", role)
                s.save()
                M.app().open_named("staff")

            def run():
                return staff_call(s, "me", {})

            def done(r, err):
                res, e = r if r else (None, err)
                if e:
                    s.d["staff_key"] = ""
                    toast(e, C.red)
                else:
                    ok(res)
            M._bg_call(run, done)
        b.bind(on_release=check)
        return

    info = Text("Loading...", 13, C.sub, size_hint_y=None, height=dp(24))
    col.add_widget(info)

    def show_me(r, err):
        res, e = r if r else (None, err)
        if e:
            info.text = e
            return
        powers = res.get("powers", [])
        info.text = "Powers: " + (", ".join(powers) or "-")
        if "sell" in powers:
            info.text += "   |   Stock: %s coins" % fmt(res.get("stock", 0))
    M._bg_call(lambda: staff_call(s, "me", {}), show_me)

    card = Card(orientation="vertical", size_hint_y=None, height=dp(120), spacing=dp(6))
    tid = field("User ID", True)
    card.add_widget(tid)
    who = Text("", 12, C.sub, size_hint_y=None, height=dp(20))
    card.add_widget(who)

    def lookup(*a):
        if not tid.text.strip():
            return
        call("lookup", {"target": tid.text.strip()},
             lambda r: "Mil gaya" if r.get("found") else "Ye ID nahi mili",
             lambda r: setattr(who, "text", ("%s  %s  %s" % (r.get("name", ""), r.get("role", ""),
                                                            "BLOCKED" if r.get("blocked") else ""))
                               if r.get("found") else "Ye ID nahi mili"))
    lb = Btn("Check ID", C.soft, size=12, height=dp(36))
    lb.bind(on_release=lookup)
    card.add_widget(lb)

    def need_id():
        if not tid.text.strip():
            toast("ID likhein", C.red)
            return False
        return True

    extra = 0
    if role in ("Super Admin", "Manager", "Admin"):
        row = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(44))
        for lbl, colr, what in (("Block", C.red, "block"), ("Unblock", C.mint, "unblock")):
            bb = Btn(lbl, colr, size=13, height=dp(42))
            bb.bind(on_release=lambda *a, w=what: need_id() and call(
                w, {"target": tid.text.strip()}, "ID %s: %s" % (tid.text, w)))
            row.add_widget(bb)
        card.add_widget(row)
        extra += 50
    if role == "Super Admin":
        card.add_widget(Text("[b]Role dein[/b]", 13, size_hint_y=None, height=dp(22)))
        rg = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, height=dp(92))
        for rl in ("Admin", "Reseller", "CS", "Host", "Agency", "BD", "Agent", "None"):
            rb = Btn(rl, (0.45, 0.20, 0.70) if rl != "None" else C.soft, size=12, height=dp(42))
            rb.bind(on_release=lambda *a, rl=rl: need_id() and call(
                "set_role", {"target": tid.text.strip(), "role": "" if rl == "None" else rl},
                lambda r, rl=rl: "ID %s ab %s%s" % (tid.text, rl, (" - Staff Key: " + r["staff_key"])
                                                  if r.get("staff_key") else "")))
            rg.add_widget(rb)
        card.add_widget(rg)
        extra += 120
    if role == "Reseller":
        amt = field("Coins", True)
        card.add_widget(amt)
        sb = Btn("Coins bhejein", C.main, size=13, height=dp(44))

        def sell(*a):
            if not need_id() or not amt.text.strip():
                return toast("ID aur coins likhein", C.red)
            n = int(amt.text)
            call("sell", {"target": tid.text.strip(), "coins": n},
                 lambda r: "%s coins ID %s ko gaye. Baqi stock: %s" % (fmt(n), tid.text, fmt(r.get("stock", 0))))
        sb.bind(on_release=sell)
        card.add_widget(sb)
        extra += 100
    card.height = dp(120 + extra)
    col.add_widget(card)

    if role in ("Super Admin", "Manager", "Admin", "CS"):
        rep = Text("", 12, C.text, size_hint_y=None)
        rep.bind(texture_size=lambda w, ts: setattr(w, "height", ts[1] + dp(8)))
        rb = Btn("Complaints dekhein", C.soft, size=13, height=dp(42))

        def show(r, err):
            res, e = r if r else (None, err)
            if e:
                rep.text = e
                return
            rep.text = "\n".join("- %s (%s) ne %s (%s) ki shikayat: %s" % (
                x.get("from_name", ""), x.get("from", ""), x.get("against_name", ""),
                x.get("against", ""), x.get("reason", "")) for x in res) or "Koi complaint nahi"
        rb.bind(on_release=lambda *a: M._bg_call(lambda: staff_call(s, "reports", {}), show))
        col.add_widget(rb)
        col.add_widget(rep)

    out = Btn("Staff key hatayein (logout)", C.soft, size=11, height=dp(34))

    def logout(*a):
        s.d["staff_key"] = ""
        s.save()
        M.app().open_named("staff")
    out.bind(on_release=logout)
    col.add_widget(out)

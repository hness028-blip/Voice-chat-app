# Chat tab: private messages like the big apps.
#   - list of conversations (newest first) with picture, name, last message, time
#   - tap one -> full-screen chat with bubbles (mine on the right, theirs on the left)
#   - "New chat" with a user ID
#   - messages come from the owner's server (/vc/dm/...) and are kept on the phone
#   - the server keeps the rule: without a follow only ONE message can be sent
import time

from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

M = None            # main module, set by main.py


def _chats(s):
    return s.d.setdefault("chats", {})


def _add(s, uid, name, text, mine, t=None):
    c = _chats(s).setdefault(str(uid), {"name": name or str(uid), "msgs": [], "unread": 0})
    if name and not mine:
        c["name"] = name
    c["msgs"].append([1 if mine else 0, text, t or time.time()])
    c["msgs"] = c["msgs"][-200:]
    if not mine:
        c["unread"] = c.get("unread", 0) + 1


def _when(t):
    try:
        d = time.time() - float(t)
    except Exception:
        return ""
    if d < 60:
        return "now"
    if d < 3600:
        return "%dm" % (d // 60)
    if d < 86400:
        return time.strftime("%H:%M", time.localtime(float(t)))
    return time.strftime("%d/%m", time.localtime(float(t)))


def pull(on_done=None):
    """Fetch new messages from the server and keep them on the phone."""
    s = M.app().store

    def done(r, e):
        n = 0
        if not e and isinstance(r, list):
            seen = s.d.setdefault("dm_seen", [])
            seen_set = set(seen)
            for m in reversed(r):                # server sends newest first, and sends
                key = "%s:%s" % (m.get("from"), m.get("time") or m.get("t"))   # old ones again
                if key in seen_set:
                    continue
                seen.append(key)
                seen_set.add(key)
                try:
                    _add(s, m.get("from"), m.get("from_name"), m.get("text", ""), False,
                         (m.get("t") or m.get("time") or 0) / (1000.0 if (m.get("time") or 0) > 1e11 else 1))
                    n += 1
                except Exception:
                    pass
            del seen[:-600]
            if n:
                s.save()
        if on_done:
            on_done(n, e)
    try:
        M._bg_call(s.dm_inbox, done)
    except Exception as ex:
        if on_done:
            on_done(0, ex)


def _bubble(text, mine, t):
    row = BoxLayout(size_hint_y=None, padding=(dp(8), dp(2)))
    lbl = Label(text=text, markup=False, font_size=dp(14), color=(1, 1, 1, 1),
                size_hint=(None, None), halign="left", valign="middle",
                padding=(dp(12), dp(8)))
    lbl.text_size = (dp(240), None)
    lbl.texture_update()
    lbl.size = (min(dp(264), lbl.texture_size[0] + dp(4)), lbl.texture_size[1])
    col = (0.55, 0.25, 0.85, 0.95) if mine else (0.20, 0.18, 0.30, 0.95)
    with lbl.canvas.before:
        Color(*col)
        rr = RoundedRectangle(radius=[dp(14)])
    lbl.bind(pos=lambda w, *a: setattr(rr, "pos", w.pos), size=lambda w, *a: setattr(rr, "size", w.size))
    rr.pos, rr.size = lbl.pos, lbl.size
    tm = Label(text=_when(t), font_size=dp(10), color=(0.7, 0.7, 0.8, 1), size_hint=(None, None),
               size=(dp(40), dp(16)))
    if mine:
        row.add_widget(Widget())
        row.add_widget(tm)
        row.add_widget(lbl)
    else:
        row.add_widget(lbl)
        row.add_widget(tm)
        row.add_widget(Widget())
    row.height = lbl.height + dp(6)
    return row


def open_thread(uid, name=None, on_close=None):
    s = M.app().store
    uid = str(uid)
    c = _chats(s).setdefault(uid, {"name": name or uid, "msgs": [], "unread": 0})
    c["unread"] = 0
    s.save()
    mv = ModalView(size_hint=(1, 1), background="", background_color=M.rgba(M.C.bg),
                   auto_dismiss=False)
    root = BoxLayout(orientation="vertical")
    head = BoxLayout(size_hint_y=None, height=dp(58), padding=(dp(8), dp(8)), spacing=dp(8))
    M.round_bg(head, M.C.card, 0)
    back = M.Btn("<", (0.55, 0.25, 0.85), size=18, size_hint=(None, None), width=dp(42),
                 height=dp(40))
    head.add_widget(back)
    head.add_widget(Image(source=M.A + "avatar.png", size_hint=(None, None), size=(dp(40), dp(40))))
    nm = BoxLayout(orientation="vertical")
    nm.add_widget(M.Text("[b]%s[/b]" % c.get("name", uid), 16, wrap=False, shorten=True))
    following = uid in s.d.get("following", [])
    nm.add_widget(M.Text("ID %s%s" % (uid, "" if following else "  |  not following: 1 message only"),
                         11, M.C.sub, wrap=False, shorten=True))
    head.add_widget(nm)
    if not following:
        fb = M.Btn("Follow", M.C.main, size=12, size_hint=(None, None), width=dp(72), height=dp(34))

        def do_follow(*a):
            def done(r, e):
                if not e and r and r.get("ok"):
                    M.toast("Following", M.C.mint)
                    fb.disabled = True
                else:
                    M.toast("Not done", M.C.red)
            M._bg_call(lambda: s.follow(uid, True), done)
        fb.bind(on_release=do_follow)
        head.add_widget(fb)
    root.add_widget(head)
    lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4), padding=(0, dp(8)))
    lst.bind(minimum_height=lst.setter("height"))
    sv = M.scroll(lst)
    root.add_widget(sv)
    bar = BoxLayout(size_hint_y=None, height=dp(58), padding=(dp(8), dp(8)), spacing=dp(6))
    M.round_bg(bar, M.C.card, 0)
    inp = TextInput(hint_text="Message...", multiline=False, background_color=M.rgba(M.C.soft),
                    foreground_color=M.rgba(M.C.text), cursor_color=M.rgba(M.C.main),
                    padding=(dp(12), dp(10)))
    bar.add_widget(inp)
    send = M.Btn("Send", M.C.main, size=14, size_hint=(None, None), width=dp(76), height=dp(42))
    bar.add_widget(send)
    root.add_widget(bar)
    mv.add_widget(root)
    shown = {"n": 0}

    def draw(*a):
        msgs = c.get("msgs", [])
        if shown["n"] == len(msgs) and shown["n"]:
            return
        lst.clear_widgets()
        if not msgs:
            lst.add_widget(M.Text("Say hello!", 13, M.C.sub, halign="center", size_hint_y=None,
                                  height=dp(30)))
        for mine, text, t in msgs:
            lst.add_widget(_bubble(text, bool(mine), t))
        shown["n"] = len(msgs)
        Clock.schedule_once(lambda dt: setattr(sv, "scroll_y", 0), 0.05)

    def do_send(*a):
        txt = inp.text.strip()
        if not txt:
            return
        send.disabled = True

        def done(r, e):
            send.disabled = False
            if e or r is None:
                M.toast("Server not found", M.C.red)
            elif r.get("ok"):
                inp.text = ""
                _add(s, uid, None, txt, True)
                s.save()
                draw()
            else:
                M.toast(r.get("error") or "Not sent", M.C.red)
        M._bg_call(lambda: s.dm_send(uid, txt), done)
    send.bind(on_release=do_send)
    inp.bind(on_text_validate=do_send)

    def tick(dt):
        pull(lambda n, e: (c.__setitem__("unread", 0), draw()) if n else None)
    ev = Clock.schedule_interval(tick, 5)

    def close(*a):
        ev.cancel()
        c["unread"] = 0
        s.save()
        mv.dismiss()
        if on_close:
            on_close()
    back.bind(on_release=close)
    draw()
    mv.open()


class ChatTab(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=(dp(12), dp(4)), spacing=dp(8), **kw)
        s = M.app().store
        self.s = s
        head = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        head.add_widget(M.Text("[b]Messages[/b]", 22))
        newb = M.Btn("+ New chat", M.C.main, size=13, size_hint=(None, None), width=dp(118),
                     height=dp(36))
        newb.bind(on_release=lambda *a: self.new_chat())
        head.add_widget(newb)
        self.add_widget(head)
        note = s.d.get("notice")
        if note:
            nb = BoxLayout(size_hint_y=None, height=dp(44), padding=(dp(10), dp(4)))
            M.round_bg(nb, (0.55, 0.40, 0.05), dp(12))
            nb.add_widget(M.Text("[b]Notice:[/b] %s" % note, 12, wrap=True))
            self.add_widget(nb)
        self.lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.lst.bind(minimum_height=self.lst.setter("height"))
        self.add_widget(M.scroll(self.lst))
        self.draw()
        pull(lambda n, e: self.draw())
        self.ev = Clock.schedule_interval(lambda dt: pull(lambda n, e: n and self.draw()), 8)
        self.bind(parent=lambda w, p: self.ev.cancel() if p is None else None)

    def draw(self, *a):
        self.lst.clear_widgets()
        chats = _chats(self.s)
        items = sorted(chats.items(), key=lambda kv: (kv[1].get("msgs") or [[0, "", 0]])[-1][2],
                       reverse=True)
        if not items:
            self.lst.add_widget(M.Text("No messages yet.\nTap '+ New chat' and type a user ID.",
                                       13, M.C.sub, halign="center", size_hint_y=None,
                                       height=dp(60)))
        for uid, c in items:
            last = (c.get("msgs") or [[0, "", 0]])[-1]
            from look2 import Tap
            row = Tap(size_hint_y=None, height=dp(68), padding=(dp(10), dp(8)), spacing=dp(10))
            M.round_bg(row, M.C.card, dp(16))
            row.add_widget(Image(source=M.A + "avatar.png", size_hint=(None, None),
                                 size=(dp(48), dp(48))))
            mid = BoxLayout(orientation="vertical")
            mid.add_widget(M.Text("[b]%s[/b]" % c.get("name", uid), 15, wrap=False, shorten=True))
            mid.add_widget(M.Text(("You: " if last[0] else "") + str(last[1]), 12, M.C.sub,
                                  wrap=False, shorten=True))
            row.add_widget(mid)
            right = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(48))
            right.add_widget(M.Text(_when(last[2]), 11, M.C.sub, halign="right", wrap=False))
            un = c.get("unread", 0)
            if un:
                right.add_widget(M.Text("[b]%d[/b]" % un, 12, (1, 0.3, 0.4), halign="right"))
            else:
                right.add_widget(Widget())
            row.add_widget(right)
            row.bind(on_release=lambda *a, uid=uid, n=c.get("name"): open_thread(uid, n, self.draw))
            self.lst.add_widget(row)

    def new_chat(self):
        mv, box = M.sheet("New chat", 0.35)
        to = TextInput(hint_text="User ID", multiline=False, input_filter="int", size_hint_y=None,
                       height=dp(46), background_color=M.rgba(M.C.soft),
                       foreground_color=M.rgba(M.C.text))
        box.add_widget(to)
        go = M.Btn("Open chat", M.C.main)

        def start(*a):
            if to.text.strip():
                mv.dismiss()
                open_thread(to.text.strip(), None, self.draw)
        go.bind(on_release=start)
        to.bind(on_text_validate=start)
        box.add_widget(go)
        mv.open()

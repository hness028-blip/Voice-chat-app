"""CP partners on the mic get a glowing heart-line between their seats (like the big apps):
a heartbeat wave runs from one to the other, with a beating heart in the middle that carries
the CP type's sign (friends = green handshake, brother/sister, cousin, relative, love)."""
import math
import traceback

from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle
from kivy.core.text import Label as CoreLabel
from kivy.metrics import dp

# CP type -> (main colour, light colour, sign inside the heart)
LOOK = {
    "couple": ((1.0, 0.31, 0.55), (1.0, 0.75, 0.82), ""),
    "brother": ((0.24, 0.55, 1.0), (0.62, 0.80, 1.0), "BRO"),
    "sister": ((0.80, 0.30, 0.90), (0.95, 0.72, 1.0), "SIS"),
    "bestie": ((0.18, 0.76, 0.29), (0.72, 0.96, 0.66), "BFF"),
    "cousin": ((1.0, 0.69, 0.24), (1.0, 0.88, 0.65), "COZ"),
    "relative": ((0.61, 0.42, 1.0), (0.85, 0.78, 1.0), "FAM"),
}
_tex = {}


def _sign(txt):
    if txt not in _tex:
        lb = CoreLabel(text=txt, font_size=dp(9), bold=True)
        lb.refresh()
        _tex[txt] = lb.texture
    return _tex[txt]


def _heart_pts(cx, cy, s):
    pts = []
    for i in range(40):
        t = i / 40.0 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts += [cx + x * s / 16.0, cy + y * s / 16.0]
    return pts


def install(main):
    RS = main.RoomScreen
    old_build = RS.build

    def build(self, *a, **kw):
        r = old_build(self, *a, **kw)
        try:
            self._cp_t = 0.0
            self._cp_grp = None
            Clock.schedule_interval(lambda dt: _tick(self, dt), 1 / 30.0)
        except Exception:
            traceback.print_exc()
        return r
    RS.build = build


def _tick(room, dt):
    try:
        seats = getattr(room, "seats", None) or []
        if not seats or seats[0].parent is None:
            return
        grid = seats[0].parent
        if room._cp_grp is not None:
            grid.canvas.after.remove(room._cp_grp)
            room._cp_grp = None
        me = getattr(room, "my_seat", None)
        if me is None or not me.user:
            return
        from look2 import my_cps
        cps = my_cps(main_store())
        pairs = [(st, cps[st.user]) for st in seats if st is not me and st.user and st.user in cps]
        if not pairs:
            return
        room._cp_t = (room._cp_t + dt / 1.6) % 1.0
        t = room._cp_t
        g = InstructionGroup()
        used = []
        for st, kind in pairs[:3]:
            c1, c2, sign = LOOK.get(kind, LOOK["couple"])
            ax, ay = me.center_x, me.y + me.height * 0.6
            bx, by = st.center_x, st.y + st.height * 0.6
            dx, dy = bx - ax, by - ay
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln, dx / ln
            pts = []
            for i in range(61):
                f = i / 60.0
                d = abs(f - t)
                beat = math.sin(d / 0.08 * math.pi * 2) * dp(10) * (1 - d / 0.08) if d < 0.08 else \
                    math.sin(f * math.pi * 6 + t * 2 * math.pi) * dp(1.5)
                pts += [ax + dx * f + nx * beat, ay + dy * f + ny * beat]
            g.add(Color(*c1, 0.35))
            g.add(Line(points=pts, width=dp(3.5)))
            g.add(Color(*c2, 1))
            g.add(Line(points=pts, width=dp(1.2)))
            mx, my = ax + dx / 2, ay + dy / 2
            if kind in ("couple", "love", "Love", "Couple"):
                # Love CP: heartbeat line + two glossy red hearts that glow like crystal
                _heart_img(room, grid, len(used), mx, my, t)
                used.append(1)
                continue
            s = dp(12) + dp(3) * abs(math.sin(t * 4 * math.pi))
            g.add(Color(*c1, 0.35))
            g.add(Ellipse(pos=(mx - s * 1.5, my - s * 1.5), size=(s * 3, s * 3)))
            g.add(Color(*c1, 1))
            from kivy.graphics.tesselator import Tesselator
            tess = Tesselator()
            tess.add_contour(_heart_pts(mx, my, s))
            if tess.tesselate():
                from kivy.graphics import Mesh
                for vertices, indices in tess.meshes:
                    g.add(Mesh(vertices=vertices, indices=indices, mode="triangle_fan"))
            g.add(Color(1, 1, 1, 0.9))
            g.add(Line(points=_heart_pts(mx, my, s), width=dp(1), close=True))
            for k in range(4):
                ang = t * 2 * math.pi + k * math.pi / 2
                rr = s + dp(6)
                g.add(Ellipse(pos=(mx + math.cos(ang) * rr - dp(1.5), my + math.sin(ang) * rr - dp(1.5)), size=(dp(3), dp(3))))
            if sign:
                tx = _sign(sign)
                g.add(Color(1, 1, 1, 1))
                g.add(Rectangle(texture=tx, pos=(mx - tx.width / 2, my - tx.height / 2), size=tx.size))
        grid.canvas.after.add(g)
        room._cp_grp = g
        for im in (getattr(room, "_cp_imgs", None) or [])[len(used):]:
            im.opacity = 0
    except Exception:
        pass


def _heart_img(room, grid, i, mx, my, t):
    from kivy.uix.image import Image
    imgs = getattr(room, "_cp_imgs", None)
    if imgs is None:
        imgs = room._cp_imgs = []
    layer = getattr(room, "fx", None)
    if layer is None:
        return
    while len(imgs) <= i:
        im = Image(source="assets/cp_love_beat.zip", anim_delay=1 / 10.0, size_hint=(None, None),
                   size=(dp(84), dp(63)), fit_mode="contain")
        layer.add_widget(im)
        imgs.append(im)
    im = imgs[i]
    im.opacity = 1
    w = dp(84)                                 # his heartbeat CP: glossy red hearts, crystal glow
    im.size = (w, w * 0.75)
    wx, wy = grid.to_window(mx, my)
    im.center = layer.to_widget(wx, wy)


def main_store():
    from kivy.app import App
    return App.get_running_app().store

# Animated art (badges, nameplates) that plays as SVGA from our svga/ server folder.
# Shows the still picture at once, then swaps to the moving SVGA when it is ready.
import os

from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image

A = "assets/art/"

# nameplate by VIP / SVIP level (Claude-made colour variants + his originals)
NP_VIP = {1: "np_bronze", 2: "np_bronze_silver", 3: "np_bronze_emerald", 4: "np_bronze_sapphire",
          5: "np_eagle_silver", 6: "np_eagle_rose", 7: "np_eagle", 8: "np_eagle"}
NP_SVIP = {5: "np_dragon_emerald", 6: "np_dragon_blue", 7: "np_dragon_ruby", 8: "np_dragon"}
ALL = (list(NP_VIP.values()) + list(NP_SVIP.values()) +
       ["bd_owner", "bd_family", "bd_family_emerald", "bd_family_amethyst",
        "bd_family_elite", "bd_family_elite_sapphire", "bd_family_elite_amethyst"] +
       ["badge_vip%d" % k for k in range(1, 9)] + ["badge_svip%d" % k for k in range(1, 9)] +
       ["win_banner", "win_banner_purple"])


def nameplate_for(vip, svip, owner=False):
    if owner:
        return "np_dragon"
    if svip >= 5:
        return NP_SVIP.get(min(8, svip), "np_dragon")
    return NP_VIP.get(max(1, min(8, vip)), "np_bronze")


def still(name):
    p = A + name + ".png"
    if os.path.exists(p):
        return p
    if name.startswith("seat_") and os.path.exists("assets/seatskin_%s.png" % name[5:]):
        return "assets/seatskin_%s.png" % name[5:]
    return "assets/badges/" + name.replace("badge_", "") + ".png"


class Art(FloatLayout):
    def __init__(self, name, **kw):
        super().__init__(**kw)
        self.name_ = name
        self.img = Image(source=still(name), fit_mode="contain", pos_hint={"x": 0, "y": 0}, size_hint=(1, 1))
        self.add_widget(self.img)
        try:
            import svga_player
            svga_player.get(name, self._ready)
        except Exception:
            pass

    def _ready(self, mv):
        if mv is None:
            return
        import svga_player
        v = svga_player.SvgaView(self.name_, loops=0, pos_hint={"x": 0, "y": 0}, size_hint=(1, 1))
        self.add_widget(v)
        self.img.opacity = 0


def prefetch_all():
    try:
        import svga_player
        svga_player.prefetch(ALL)
    except Exception:
        pass


def show_win(text, purple=False):
    """Big moving WIN banner over the screen (games, lucky box, spin)."""
    try:
        from kivy.clock import Clock
        from kivy.core.window import Window
        from kivy.metrics import dp
        from kivy.uix.label import Label
        from kivy.uix.modalview import ModalView
        mv = ModalView(size_hint=(1, 1), background="", background_color=(0, 0, 0, 0.45))
        fl = FloatLayout()
        W = Window.width
        h = W * 0.95 * 262 / 700.0
        fl.add_widget(Art("win_banner_purple" if purple else "win_banner", size_hint=(None, None),
                          size=(W * 0.95, h), pos_hint={"center_x": 0.5, "center_y": 0.55}))
        fl.add_widget(Label(text="[b]%s[/b]" % text, markup=True, font_size=dp(17), color=(1, 0.93, 0.7, 1),
                            outline_width=2, outline_color=(0, 0, 0, 1), halign="center",
                            size_hint=(None, None), size=(W * 0.34, h * 0.5),
                            pos_hint={"center_x": 0.56, "center_y": 0.55}, text_size=(W * 0.34, None)))
        mv.add_widget(fl)
        mv.bind(on_touch_down=lambda *a: mv.dismiss())
        mv.open()
        Clock.schedule_once(lambda dt: mv.dismiss(), 3.2)
    except Exception:
        import traceback
        traceback.print_exc()

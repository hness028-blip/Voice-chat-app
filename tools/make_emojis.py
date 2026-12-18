# Draws the app's own glossy "ball" emojis (same style as the emo_vx_ set):
# coloured shiny ball, soft shadow, white gloss on top, simple dark-brown face.
# Hearts are glossy 3D hearts; hand signs are cream hands on a glossy ball.
#   python3 tools/make_emojis.py OUT_DIR [size]
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter

S = 1024                      # drawing size (downsampled at the end = smooth edges)
INK = (74, 34, 22, 255)
MOUTH = (120, 30, 40, 255)
TONGUE = (235, 90, 110, 255)
WHITE = (255, 255, 255, 255)
CREAM = (255, 214, 160, 255)
CREAM_D = (205, 140, 85, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def ball(col, dark):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # shadow
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((190, 830, 834, 930), fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
    # body: radial gradient light top-left -> dark rim
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    cx, cy, r = 512, 480, 400
    light = lerp(col, (255, 255, 255, 255), 0.25)
    for k in range(r, 0, -4):
        t = k / float(r)
        c = lerp(light, col, min(1, t * 1.25)) if t < 0.8 else lerp(col, dark, (t - 0.8) / 0.2)
        off = (1 - t) * 60
        d.ellipse((cx - k - off * 0.3, cy - k - off, cx + k - off * 0.3, cy + k - off), fill=c)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    body.putalpha(mask)
    im.alpha_composite(body)
    # gloss
    gl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((330, 120, 694, 290), fill=(255, 255, 255, 170))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)))
    return im


def rrect_rot(layer, cx, cy, w, h, ang, fill, outline=None, ow=0):
    t = Image.new("RGBA", (int(w + 40), int(h + 40)), (0, 0, 0, 0))
    ImageDraw.Draw(t).rounded_rectangle((20, 20, 20 + w, 20 + h), radius=w / 2, fill=fill,
                                        outline=outline, width=ow)
    t = t.rotate(ang, resample=Image.BICUBIC, expand=True)
    layer.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))


def heart_path(cx, cy, w):
    pts = []
    for i in range(361):
        a = math.radians(i)
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((cx + x * w / 34.0, cy - y * w / 34.0))
    return pts


def heart(d, cx, cy, w, col=(235, 40, 70, 255)):
    d.polygon(heart_path(cx, cy, w), fill=col)


def star(d, cx, cy, r, col=(255, 210, 40, 255)):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    d.polygon(pts, fill=col)


# ------------------------------------------------------------------ face parts
def eyes(d, kind, y=430):
    L, R = 380, 644
    if kind == "dot":
        for x in (L, R):
            d.ellipse((x - 34, y - 46, x + 34, y + 46), fill=INK)
            d.ellipse((x - 12, y - 30, x + 8, y - 10), fill=WHITE)
    elif kind == "happy":
        for x in (L, R):
            d.arc((x - 60, y - 40, x + 60, y + 60), 200, 340, fill=INK, width=26)
    elif kind == "closed":
        for x in (L, R):
            d.arc((x - 60, y - 70, x + 60, y + 30), 20, 160, fill=INK, width=26)
    elif kind == "heart":
        for x in (L, R):
            heart(d, x, y, 150)
    elif kind == "star":
        for x in (L, R):
            star(d, x, y, 85)
    elif kind == "wink":
        d.ellipse((L - 34, y - 46, L + 34, y + 46), fill=INK)
        d.ellipse((L - 12, y - 30, L + 8, y - 10), fill=WHITE)
        d.arc((R - 60, y - 40, R + 60, y + 60), 200, 340, fill=INK, width=26)
    elif kind == "angry":
        for x, s in ((L, 1), (R, -1)):
            d.ellipse((x - 30, y - 20, x + 30, y + 50), fill=INK)
            d.line((x - 80 * s, y - 90, x + 50 * s, y - 40), fill=INK, width=30)
    elif kind == "sad":
        for x, s in ((L, 1), (R, -1)):
            d.ellipse((x - 30, y - 30, x + 30, y + 40), fill=INK)
            d.line((x - 60 * s, y - 60, x + 40 * s, y - 95), fill=INK, width=24)
    elif kind == "think":
        d.ellipse((L - 30, y - 40, L + 30, y + 40), fill=INK)
        d.ellipse((R - 30, y - 40, R + 30, y + 40), fill=INK)
        d.line((R - 60, y - 110, R + 60, y - 80), fill=INK, width=24)
        d.line((L - 60, y - 75, L + 50, y - 75), fill=INK, width=24)


def mouth(d, kind, y=610):
    if kind == "smile":
        d.arc((380, y - 120, 644, y + 60), 20, 160, fill=INK, width=28)
    elif kind == "grin":
        d.chord((350, y - 120, 674, y + 110), 0, 180, fill=MOUTH)
        d.chord((420, y + 20, 604, y + 110), 180, 360, fill=TONGUE)
    elif kind == "laugh":
        d.chord((330, y - 150, 694, y + 130), 0, 180, fill=MOUTH)
        d.rectangle((370, y - 20, 654, y + 10), fill=WHITE)
        d.chord((430, y + 40, 594, y + 128), 180, 360, fill=TONGUE)
    elif kind == "o":
        d.ellipse((462, y - 40, 562, y + 80), fill=MOUTH)
    elif kind == "kiss":
        d.arc((470, y - 50, 560, y + 10), 270, 90, fill=INK, width=24)
        d.arc((470, y + 10, 560, y + 70), 270, 90, fill=INK, width=24)
    elif kind == "tongue":
        d.arc((380, y - 120, 644, y + 40), 20, 160, fill=INK, width=28)
        d.rounded_rectangle((500, y + 10, 600, y + 140), radius=50, fill=TONGUE)
        d.line((550, y + 30, 550, y + 100), fill=(200, 60, 80, 255), width=10)
    elif kind == "frown":
        d.arc((390, y + 10, 634, y + 170), 200, 340, fill=INK, width=28)
    elif kind == "cry":
        d.chord((390, y - 20, 634, y + 160), 180, 360, fill=MOUTH)
    elif kind == "flat":
        d.line((440, y + 20, 600, y), fill=INK, width=26)


def tears(d, both=True, stream=False):
    blue = (90, 180, 255, 255)
    for x in ((330, 694) if both else (694,)):
        if stream:
            d.rounded_rectangle((x - 28, 460, x + 28, 800), radius=28, fill=blue)
        else:
            d.ellipse((x - 40, 470, x + 40, 580), fill=blue)
            d.polygon([(x - 36, 500), (x, 420), (x + 36, 500)], fill=blue)


def blush(d):
    for x in (300, 724):
        d.ellipse((x - 60, 520, x + 60, 580), fill=(255, 110, 140, 150))


def face(col, dark, e, m, extra=None):
    im = ball(col, dark)
    d = ImageDraw.Draw(im)
    eyes(d, e)
    mouth(d, m)
    if extra:
        extra(im, d)
    return im


# ------------------------------------------------------------------ hearts
def glossy_heart(col, dark, broken=False):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((220, 850, 804, 940), fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    for k in range(40):
        t = k / 39.0
        c = lerp(dark, lerp(col, (255, 255, 255, 255), 0.18), t)
        heart(d, 512 - t * 30, 470 - t * 40, 860 - t * 330, c)
    im.alpha_composite(body)
    gl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((250, 250, 440, 360), fill=(255, 255, 255, 170))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)).rotate(25, center=(345, 305)))
    if broken:
        cut = Image.new("L", (S, S), 255)
        cd = ImageDraw.Draw(cut)
        z = [(512, 230), (470, 360), (560, 470), (470, 590), (540, 700), (512, 860)]
        cd.line(z, fill=0, width=34)
        a = im.split()[3]
        im.putalpha(Image.fromarray(__import__("numpy").minimum(__import__("numpy").array(a),
                                                               __import__("numpy").array(cut))))
    return im


# ------------------------------------------------------------------ hands
def palm(layer, cx, cy, w, h, ang=0):
    rrect_rot(layer, cx, cy, w, h, ang, CREAM, CREAM_D, 14)


def hand_icon(kind):
    L = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    f = lambda cx, cy, ln, ang, wd=78: rrect_rot(L, cx, cy, wd, ln, ang, CREAM, CREAM_D, 12)
    if kind == "thumb":
        f(470, 330, 260, -10, 110)
        palm(L, 540, 560, 300, 260)
        for i in range(4):
            rrect_rot(L, 690, 470 + i * 62, 140, 70, 90, CREAM, CREAM_D, 12)
    elif kind == "peace":
        f(440, 330, 330, 14)
        f(590, 330, 330, -14)
        palm(L, 512, 600, 300, 250)
    elif kind == "rock":
        f(400, 340, 300, 6)
        f(630, 340, 300, -6)
        palm(L, 512, 600, 320, 250)
        f(380, 590, 180, 70, 80)
    elif kind == "point":
        f(700, 470, 340, 90)
        palm(L, 420, 520, 280, 260)
        f(420, 360, 160, 30, 80)
    elif kind == "hand":
        for i, (x, ln) in enumerate(((380, 240), (470, 300), (560, 300), (650, 250))):
            f(x, 360 - (ln - 240) / 2, ln, (i - 1.5) * -6)
        f(300, 580, 200, 50, 84)
        palm(L, 520, 600, 360, 300)
    elif kind == "ok":
        f(560, 330, 260, -8)
        f(650, 350, 240, -14)
        f(740, 390, 210, -20)
        palm(L, 560, 600, 320, 260)
        d = ImageDraw.Draw(L)
        d.ellipse((260, 420, 470, 630), outline=CREAM_D, width=90)
        d.ellipse((270, 430, 460, 620), outline=CREAM, width=70)
    elif kind == "clap":
        palm(L, 420, 520, 230, 420, 18)
        palm(L, 610, 520, 230, 420, -18)
        d = ImageDraw.Draw(L)
        for a in (-40, 0, 40):
            x = 515 + 330 * math.sin(math.radians(a))
            y = 520 - 330 * math.cos(math.radians(a))
            d.line((515 + 250 * math.sin(math.radians(a)), 520 - 250 * math.cos(math.radians(a)), x, y),
                   fill=(255, 240, 120, 255), width=26)
    return L


def hand_emoji(col, dark, kind):
    im = ball(col, dark)
    h = hand_icon(kind)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh.putalpha(h.split()[3].point(lambda v: v * 0.35))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (10, 18))
    im.alpha_composite(h)
    return im


# ------------------------------------------------------------------ the set
YEL, YEL_D = (255, 200, 40, 255), (220, 120, 10, 255)
RED, RED_D = (240, 70, 60, 255), (160, 20, 25, 255)
PINK, PINK_D = (255, 130, 180, 255), (200, 50, 110, 255)
BLUE, BLUE_D = (90, 160, 255, 255), (30, 80, 200, 255)
PURP, PURP_D = (165, 110, 255, 255), (95, 45, 200, 255)
TEAL, TEAL_D = (60, 210, 180, 255), (10, 130, 110, 255)
GRN, GRN_D = (110, 220, 90, 255), (40, 150, 40, 255)
ORG, ORG_D = (255, 150, 60, 255), (215, 80, 20, 255)


def sunglasses(im, d):
    d.rounded_rectangle((270, 370, 490, 500), radius=40, fill=(25, 25, 35, 255))
    d.rounded_rectangle((534, 370, 754, 500), radius=40, fill=(25, 25, 35, 255))
    d.rectangle((480, 395, 544, 420), fill=(25, 25, 35, 255))
    d.line((300, 400, 380, 400), fill=(120, 200, 255, 255), width=14)
    d.line((564, 400, 644, 400), fill=(120, 200, 255, 255), width=14)


def kiss_heart(im, d):
    heart(d, 700, 640, 150)


def shh_finger(im, d):
    rrect_rot(im, 512, 640, 80, 260, 0, CREAM, CREAM_D, 12)


def chin_hand(im, d):
    rrect_rot(im, 640, 720, 90, 220, 60, CREAM, CREAM_D, 12)
    rrect_rot(im, 560, 760, 200, 160, 0, CREAM, CREAM_D, 12)


def heart_center(im, d):
    heart(d, 512, 560, 260, (255, 40, 90, 255))


SET = {
    "love": lambda: face(ORG, ORG_D, "heart", "grin", lambda i, d: blush(d)),
    "kiss": lambda: face(PINK, PINK_D, "wink", "kiss", kiss_heart),
    "cool": lambda: face(YEL, YEL_D, "dot", "grin", sunglasses),
    "tongue": lambda: face(GRN, GRN_D, "wink", "tongue"),
    "lol": lambda: face(YEL, YEL_D, "happy", "laugh", lambda i, d: tears(d)),
    "star": lambda: face(PURP, PURP_D, "star", "grin"),
    "cry": lambda: face(BLUE, BLUE_D, "closed", "cry", lambda i, d: tears(d, stream=True)),
    "angry": lambda: face(RED, RED_D, "angry", "frown"),
    "shh": lambda: face(PURP, PURP_D, "dot", "flat", shh_finger),
    "think": lambda: face(TEAL, TEAL_D, "think", "flat", chin_hand),
    "heart": lambda: glossy_heart((240, 40, 60, 255), (150, 0, 20, 255)),
    "pinkheart": lambda: glossy_heart((255, 90, 180, 255), (170, 20, 110, 255)),
    "broken": lambda: glossy_heart((230, 40, 60, 255), (140, 0, 20, 255), broken=True),
    "hearthands": lambda: face(PINK, PINK_D, "happy", "smile", heart_center),
    "clap": lambda: hand_emoji(YEL, YEL_D, "clap"),
    "thumb": lambda: hand_emoji(GRN, GRN_D, "thumb"),
    "ok": lambda: hand_emoji(TEAL, TEAL_D, "ok"),
    "peace": lambda: hand_emoji(PURP, PURP_D, "peace"),
    "rock": lambda: hand_emoji(RED, RED_D, "rock"),
    "point": lambda: hand_emoji(BLUE, BLUE_D, "point"),
    "hand": lambda: hand_emoji(ORG, ORG_D, "hand"),
    # extra faces for the second app's own set
    "smile": lambda: face(YEL, YEL_D, "dot", "smile", lambda i, d: blush(d)),
    "grin": lambda: face(ORG, ORG_D, "happy", "grin"),
    "wow": lambda: face(YEL, YEL_D, "dot", "o"),
    "sad": lambda: face(BLUE, BLUE_D, "sad", "frown"),
    "shy": lambda: face(PINK, PINK_D, "happy", "smile", lambda i, d: blush(d)),
    "fire": lambda: face(ORG, ORG_D, "dot", "grin", lambda i, d: [star(d, 512, 110, 70, (255, 120, 30, 255))]),
    "party": lambda: face(PURP, PURP_D, "happy", "laugh", lambda i, d: [star(d, 760, 170, 60), star(d, 260, 190, 45, (120, 230, 255, 255))]),
    "rose": lambda: glossy_heart((255, 60, 100, 255), (170, 10, 50, 255)),
}

if __name__ == "__main__":
    out = sys.argv[1]
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 256
    os.makedirs(out, exist_ok=True)
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else list(SET)
    for k in only:
        SET[k]().resize((size, size), Image.LANCZOS).save(os.path.join(out, k + ".png"))
    print(len(only), "emojis")

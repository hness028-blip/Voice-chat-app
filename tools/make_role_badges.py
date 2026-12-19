# Shiny role / title badges (Seller, BD, Agency, OWNER ...): gold frame, glossy colour
# body, gem on the left, embossed gold-white text, gloss on top. Drawn big, saved small.
#   python3 tools/make_role_badges.py OUT_DIR
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
H = 120                       # drawing height (saved at 44 px high)

ROLES = {
    "OWNER": ((200, 20, 30), (90, 0, 10)), "CEO": ((230, 150, 10), (120, 60, 0)),
    "Official": ((30, 110, 220), (10, 40, 120)), "Super Admin": ((210, 150, 20), (110, 60, 0)),
    "Supervisor": ((130, 60, 210), (60, 20, 110)), "Manager": ((120, 70, 190), (55, 25, 100)),
    "Admin": ((70, 90, 220), (25, 35, 120)), "CS": ((30, 160, 130), (5, 80, 60)),
    "Host": ((230, 80, 150), (120, 20, 70)), "Agent": ((50, 130, 210), (15, 60, 120)),
    "Agency": ((170, 25, 70), (80, 5, 30)), "BD": ((200, 50, 40), (100, 15, 10)),
    "Reseller": ((230, 120, 30), (130, 55, 5)), "Seller": ((230, 120, 30), (130, 55, 5)),
    "Family": ((40, 120, 210), (15, 50, 120)),
}


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def badge(text, top, bot):
    font = ImageFont.truetype(FONT, int(H * 0.46))
    tw = font.getbbox(text)[2]
    W = int(tw + H * 1.55)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # gold frame
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fr)
    for i in range(H):
        c = lerp((255, 236, 150), (170, 105, 20), i / H)
        d.line((0, i, W, i), fill=c + (255,))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((2, 4, W - 3, H - 5), radius=H // 2 - 4, fill=255)
    im.paste(fr, (0, 0), m)
    # coloured glossy body
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    for i in range(H):
        t = i / H
        c = lerp(lerp(top, (255, 255, 255), 0.22), bot, t)
        d.line((0, i, W, i), fill=c + (255,))
    m2 = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m2).rounded_rectangle((10, 12, W - 11, H - 13), radius=H // 2 - 12, fill=255)
    im.paste(body, (0, 0), m2)
    # gem on the left
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    cx, cy, r = H * 0.52, H / 2, H * 0.34
    gd.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(255, 225, 120, 255))
    gd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=lerp(top, (255, 255, 255), 0.1) + (255,))
    gd.polygon([(cx, cy - r * 0.75), (cx + r * 0.6, cy), (cx, cy + r * 0.75), (cx - r * 0.6, cy)],
               fill=(255, 250, 230, 235))
    gd.polygon([(cx, cy - r * 0.75), (cx + r * 0.6, cy), (cx, cy)], fill=(255, 255, 255, 255))
    im.alpha_composite(g)
    # text: dark shadow, gold-white fill
    tx, ty = int(H * 1.0), int(H * 0.21)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((tx + 3, ty + 4), text, font=font, fill=(40, 10, 0, 200))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
    tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(tl)
    td.text((tx, ty), text, font=font, fill=(255, 255, 255, 255))
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd2 = ImageDraw.Draw(grad)
    for i in range(H):
        gd2.line((0, i, W, i), fill=lerp((255, 255, 235), (255, 205, 90), i / H) + (255,))
    im.paste(grad, (0, 0), tl.split()[3])
    # gloss
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((18, 16, W - 18, H * 0.45), radius=H // 4, fill=(255, 255, 255, 70))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(3)))
    h = 44
    return im.resize((int(W * h / H), h), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, (a, b) in ROLES.items():
        badge(name, a, b).save(os.path.join(out, "rb_%s.png" % name.lower().replace(" ", "_")))
    print(len(ROLES), "badges")

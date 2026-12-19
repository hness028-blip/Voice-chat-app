"""Clean line icons for the Me list (AYOME-like): dark outline + teal fill, one style for all."""
from PIL import Image, ImageDraw
import math
S = 4 * 64          # draw big, shrink for smooth edges
K = (34, 34, 40, 255)
T = (38, 200, 180, 255)
W = 14


def new():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def save(im, n):
    im.resize((96, 96), Image.LANCZOS).save("assets/li_%s.png" % n)


def person(d, x, y, r, fill=None):
    d.ellipse((x - r, y - r * 2.2, x + r, y - r * 0.2), outline=K, width=W, fill=fill)
    d.pieslice((x - r * 1.9, y + r * 0.1, x + r * 1.9, y + r * 3.6), 180, 360, outline=K, width=W, fill=fill)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=K)
    d.line(pts + [pts[0]], fill=K, width=W, joint="curve")


im, d = new()                                     # BD center
d.ellipse((30, 30, 226, 226), outline=K, width=W, fill=T)
d.text((0, 0), "")
d.rounded_rectangle((70, 90, 186, 166), radius=30, fill=(255, 255, 255, 255), outline=K, width=W)
d.line((100, 105, 100, 151), fill=K, width=W); d.line((150, 105, 150, 151), fill=K, width=W)
save(im, "bd")
im, d = new()                                     # invite
person(d, 110, 110, 40, T); d.line((180, 140, 236, 140), fill=K, width=W); d.line((208, 112, 208, 168), fill=K, width=W)
save(im, "invite")
im, d = new()                                     # upload theme (picture)
d.rounded_rectangle((28, 50, 228, 206), radius=26, outline=K, width=W, fill=(255, 255, 255, 255))
d.polygon([(48, 190), (110, 110), (150, 160), (175, 135), (210, 190)], fill=T, outline=K)
d.ellipse((160, 72, 196, 108), fill=K)
save(im, "theme")
im, d = new()                                     # medal
d.polygon([(128, 24), (216, 74), (216, 170), (128, 222), (40, 170), (40, 74)], fill=T, outline=K)
d.line([(128, 24), (216, 74), (216, 170), (128, 222), (40, 170), (40, 74), (128, 24)], fill=K, width=W, joint="curve")
star(d, 128, 126, 50, (255, 255, 255, 255))
save(im, "medal")
im, d = new()                                     # store
d.rounded_rectangle((40, 100, 216, 220), radius=20, outline=K, width=W, fill=(255, 255, 255, 255))
d.rounded_rectangle((28, 40, 228, 110), radius=24, outline=K, width=W, fill=T)
d.rectangle((104, 150, 152, 220), fill=T, outline=K, width=W)
save(im, "store")
im, d = new()                                     # my dress (hanger + box)
d.rounded_rectangle((40, 120, 216, 216), radius=18, outline=K, width=W, fill=T)
d.line((40, 120, 128, 70, 216, 120), fill=K, width=W, joint="curve")
d.arc((108, 26, 148, 66), 180, 90, fill=K, width=W)
save(im, "dress")
im, d = new()                                     # family
person(d, 100, 100, 36, (255, 255, 255, 255)); person(d, 168, 120, 30, T)
save(im, "family")
im, d = new()                                     # level star
star(d, 128, 136, 100, T)
save(im, "level")
im, d = new()                                     # feedback
d.rounded_rectangle((32, 40, 224, 190), radius=22, outline=K, width=W, fill=(255, 255, 255, 255))
d.polygon([(70, 186), (70, 232), (118, 186)], fill=(255, 255, 255, 255), outline=K)
d.line((70, 186, 70, 228, 112, 190), fill=K, width=W)
for y in (90, 140):
    d.line((76, y, 180, y), fill=K, width=W)
save(im, "feedback")
im, d = new()                                     # settings gear
cx = cy = 128; pts = []
for i in range(16):
    a = i * math.pi / 8; r = 104 if i % 2 == 0 else 80
    for k in (-0.16, 0.16):
        pts.append((cx + r * math.cos(a + k), cy + r * math.sin(a + k)))
d.polygon(pts, fill=(255, 255, 255, 255)); d.line(pts + [pts[0]], fill=K, width=W, joint="curve")
d.ellipse((cx - 36, cy - 36, cx + 36, cy + 36), outline=K, width=W, fill=T)
save(im, "settings")
im, d = new()                                     # bag
d.rounded_rectangle((40, 80, 216, 226), radius=24, outline=K, width=W, fill=T)
d.arc((84, 30, 172, 120), 180, 360, fill=K, width=W)
save(im, "bag")
im, d = new()                                     # rewards gift
d.rounded_rectangle((36, 100, 220, 224), radius=14, outline=K, width=W, fill=T)
d.rounded_rectangle((24, 70, 232, 112), radius=12, outline=K, width=W, fill=(255, 255, 255, 255))
d.line((128, 70, 128, 224), fill=K, width=W)
d.arc((70, 24, 128, 80), 90, 360, fill=K, width=W); d.arc((128, 24, 186, 80), 180, 90, fill=K, width=W)
save(im, "rewards")
im, d = new()                                     # tasks
d.rounded_rectangle((44, 36, 212, 224), radius=20, outline=K, width=W, fill=(255, 255, 255, 255))
d.line((80, 130, 112, 162, 176, 96), fill=T, width=W + 6, joint="curve")
save(im, "tasks")
im, d = new()                                     # ranking trophy
d.pieslice((60, 10, 196, 170), 0, 180, fill=T, outline=K, width=W)
d.rectangle((60, 30, 196, 90), fill=T); d.line((60, 30, 60, 92), fill=K, width=W); d.line((196, 30, 196, 92), fill=K, width=W)
d.line((60, 30, 196, 30), fill=K, width=W)
d.line((128, 170, 128, 200), fill=K, width=W); d.rounded_rectangle((80, 200, 176, 228), radius=8, outline=K, width=W)
save(im, "ranking")
im, d = new()                                     # search people
d.ellipse((40, 40, 170, 170), outline=K, width=W, fill=T); d.line((156, 156, 220, 220), fill=K, width=W + 6)
save(im, "search")
im, d = new()                                     # login
d.rounded_rectangle((120, 36, 216, 220), radius=16, outline=K, width=W, fill=T)
d.line((30, 128, 150, 128), fill=K, width=W); d.line((112, 92, 150, 128, 112, 164), fill=K, width=W, joint="curve")
save(im, "login")
im, d = new()                                     # logout
d.rounded_rectangle((40, 36, 136, 220), radius=16, outline=K, width=W, fill=(255, 255, 255, 255))
d.line((100, 128, 222, 128), fill=(230, 70, 60, 255), width=W); d.line((186, 92, 222, 128, 186, 164), fill=(230, 70, 60, 255), width=W, joint="curve")
save(im, "logout")
print("ok")

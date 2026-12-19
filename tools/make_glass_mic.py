# Glossy glass mic ball for empty seats (same look as Second's seats). Writes assets/seatskin_glass.png
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
S = 512
y, x = np.mgrid[0:S, 0:S].astype(np.float32)
c = S / 2; R = S * 0.46
dx, dy = (x - c) / R, (y - c) / R
r = np.sqrt(dx * dx + dy * dy)
inside = r <= 1
# body: dark glass, lighter at the top-left, coloured rim
base = np.zeros((S, S, 4), np.float32)
t = np.clip(0.5 - 0.5 * (dx * 0.5 + dy * 0.7), 0, 1)
col = np.stack([40 + 90 * t, 60 + 110 * t, 120 + 120 * t], -1)
rim = np.clip((r - 0.86) / 0.14, 0, 1)[..., None]
rimcol = np.array([255, 214, 120])
col = col * (1 - rim * 0.85) + rimcol * rim * 0.85
base[..., :3] = col
base[..., 3] = np.where(inside, 150 + 90 * rim[..., 0], 0)
img = Image.fromarray(base.astype(np.uint8), 'RGBA')
# top gloss
gl = Image.new('L', (S, S), 0)
ImageDraw.Draw(gl).ellipse([c - R * 0.70, c - R * 0.92, c + R * 0.55, c - R * 0.05], fill=150)
gl = gl.filter(ImageFilter.GaussianBlur(S * 0.03))
img.paste((255, 255, 255, 255), (0, 0), Image.fromarray((np.asarray(gl) * inside).astype(np.uint8)))
# mic icon
d = ImageDraw.Draw(img)
w = S * 0.11
d.rounded_rectangle([c - w, c - S * 0.22, c + w, c + S * 0.05], radius=int(w), fill=(255, 255, 255, 235))
d.arc([c - S * 0.17, c - S * 0.12, c + S * 0.17, c + S * 0.13], start=0, end=180, fill=(255, 255, 255, 235), width=int(S * 0.028))
d.line([c, c + S * 0.13, c, c + S * 0.2], fill=(255, 255, 255, 235), width=int(S * 0.028))
d.line([c - S * 0.08, c + S * 0.2, c + S * 0.08, c + S * 0.2], fill=(255, 255, 255, 235), width=int(S * 0.028))
# soft outer glow
glow = Image.new('RGBA', (S, S), (0, 0, 0, 0))
m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).ellipse([c - R, c - R, c + R, c + R], fill=110)
glow.paste((255, 210, 120, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(S * 0.03)))
out = Image.alpha_composite(glow, img)
out.resize((160, 160), Image.LANCZOS).save(sys.argv[1])

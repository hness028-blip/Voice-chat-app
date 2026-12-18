# Turns a still picture (badge, nameplate, frame) into a looping SVGA 1.x:
# black background removed, gentle breathing, glow pulse and twinkling sparkles.
# Also makes colour variants (hue shift). Used for the svga/ server folder.
#   python3 tools/art_to_svga.py IN.png OUT_NAME --w 600 [--hue 0.33] [--sat 1.0] [--still assets/art/x.png --still_w 200]
import argparse, io, json, math, os, random, zipfile
import cv2
import numpy as np
from PIL import Image, ImageFilter

FPS, FRAMES = 30, 75          # 2.5 s loop


def cutout(img):
    """Remove the flat black background that touches the picture's border."""
    a = np.array(img.convert("RGB"))
    h, w = a.shape[:2]
    if img.mode == "RGBA":
        alpha = np.array(img)[:, :, 3]
        return np.dstack([a, alpha])
    mx = a.max(axis=2)
    dark = (mx < 34).astype(np.uint8)
    mask = np.zeros((h + 2, w + 2), np.uint8)
    fill = dark.copy()
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if fill[y, x] == 1:
            cv2.floodFill(fill, mask, (x, y), 2)
    bg = (fill == 2).astype(np.float32)
    # soft edge: glow/embers over black become see-through by brightness
    soft = np.clip((mx.astype(np.float32) - 8) / 60.0, 0, 1)
    alpha = np.where(bg > 0, soft, 1.0)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    return np.dstack([a, (alpha * 255).astype(np.uint8)])


def hue_shift(rgba, hue, sat, keep_gold=False):
    if not hue and sat == 1.0:
        return rgba
    rgb = rgba[:, :, :3]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32)
    move = np.ones(hsv.shape[:2], np.float32)
    if keep_gold:   # leave gold / orange metal and flames, move gems, wings, fabric
        hdeg = hsv[:, :, 0] * 360 / 256.0
        move = ((hdeg > 70) & (hdeg < 345)).astype(np.float32)
        move = cv2.GaussianBlur(move, (5, 5), 0)
    hsv[:, :, 0] = (hsv[:, :, 0] + hue * 256 * move) % 256
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (1 + (sat - 1) * move), 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB_FULL)
    return np.dstack([out, rgba[:, :, 3]])


def crop_alpha(rgba):
    ys, xs = np.where(rgba[:, :, 3] > 8)
    if len(xs) == 0:
        return rgba
    return rgba[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]


def png_bytes(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def sparkle(size=64):
    s = size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) - s / 2 + 0.5
    r = np.sqrt(xx ** 2 + yy ** 2) + 1e-3
    core = np.exp(-(r / (s * 0.07)) ** 2)
    rays = np.exp(-np.abs(xx) / (s * 0.025)) * np.exp(-np.abs(yy) / (s * 0.30)) + \
        np.exp(-np.abs(yy) / (s * 0.025)) * np.exp(-np.abs(xx) / (s * 0.30))
    a = np.clip(core + rays * 0.9, 0, 1)
    rgb = np.ones((s, s, 3), np.float32) * np.array([1.0, 0.97, 0.88])
    return Image.fromarray(np.dstack([(rgb * 255).astype(np.uint8), (a * 255).astype(np.uint8)]), "RGBA")


def tf(scale, cx, cy, w, h):
    # scale around the image centre (w,h = sprite size, placed at cx,cy centre)
    return {"a": scale, "b": 0, "c": 0, "d": scale,
            "tx": cx - w * scale / 2.0, "ty": cy - h * scale / 2.0}


def build(rgba, out, seed=1):
    random.seed(seed)
    base = Image.fromarray(rgba, "RGBA")
    W, H = base.size
    pad = int(max(W, H) * 0.04)
    VW, VH = W + 2 * pad, H + 2 * pad
    cx, cy = VW / 2.0, VH / 2.0
    # glow layer: brightened blurred copy
    g = np.array(base).astype(np.float32)
    g[:, :, :3] = np.clip(g[:, :, :3] * 1.35 + 25, 0, 255)
    glow = Image.fromarray(g.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(max(2, W // 90)))
    sp = sparkle(64)
    # sparkle spots on the brightest pixels
    lum = rgba[:, :, :3].astype(np.float32).mean(axis=2) * (rgba[:, :, 3] > 200)
    ys, xs = np.where(lum > np.percentile(lum[lum > 0], 97) if (lum > 0).any() else lum > 0)
    pts = list(zip(xs, ys))
    random.shuffle(pts)
    chosen = []
    for x, y in pts:
        if all((x - a) ** 2 + (y - b) ** 2 > (W * 0.12) ** 2 for a, b in chosen):
            chosen.append((x, y))
        if len(chosen) >= 9:
            break
    images = {"base": "base.png", "glow": "glow.png", "spark": "spark.png"}
    z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    z.writestr("base.png", png_bytes(base))
    z.writestr("glow.png", png_bytes(glow))
    z.writestr("spark.png", png_bytes(sp))
    sprites = []
    fb, fg = [], []
    for i in range(FRAMES):
        t = i / float(FRAMES)
        s = 1.0 + 0.018 * math.sin(2 * math.pi * t)
        L = {"x": 0, "y": 0, "width": W, "height": H}
        fb.append({"alpha": 1.0, "layout": L, "transform": tf(s, cx, cy, W, H)})
        ga = 0.10 + 0.32 * (0.5 + 0.5 * math.sin(2 * math.pi * t - 1.2))
        fg.append({"alpha": round(ga, 3), "layout": L, "transform": tf(s * 1.01, cx, cy, W, H)})
    sprites.append({"imageKey": "glow", "frames": fg})
    sprites.append({"imageKey": "base", "frames": fb})
    for k, (x, y) in enumerate(chosen):
        ph = random.random()
        size = W * random.uniform(0.07, 0.12)
        fr = []
        for i in range(FRAMES):
            t = (i / float(FRAMES) + ph) % 1.0
            v = max(0.0, math.sin(math.pi * min(1.0, t / 0.45))) if t < 0.45 else 0.0
            if v <= 0.01:
                fr.append({})
                continue
            sc = (size / 64.0) * (0.4 + 0.8 * v)
            px, py = x + pad, y + pad
            fr.append({"alpha": round(min(1.0, v * 1.1), 3), "layout": {"x": 0, "y": 0, "width": 64, "height": 64},
                       "transform": {"a": sc, "b": 0, "c": 0, "d": sc,
                                     "tx": px - 32 * sc, "ty": py - 32 * sc}})
        sprites.append({"imageKey": "spark", "frames": fr})
    spec = {"ver": "1.1.0", "movie": {"viewBox": {"width": VW, "height": VH}, "fps": FPS, "frames": FRAMES},
            "images": images, "sprites": sprites}
    z.writestr("movie.spec", json.dumps(spec, separators=(",", ":")))
    z.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--w", type=int, default=600)
    ap.add_argument("--hue", type=float, default=0.0)
    ap.add_argument("--sat", type=float, default=1.0)
    ap.add_argument("--keep_gold", action="store_true")
    ap.add_argument("--still")
    ap.add_argument("--still_w", type=int, default=240)
    a = ap.parse_args()
    rgba = crop_alpha(hue_shift(cutout(Image.open(a.src)), a.hue, a.sat, a.keep_gold))
    im = Image.fromarray(rgba, "RGBA")
    h = int(im.height * a.w / float(im.width))
    im = im.resize((a.w, h), Image.LANCZOS)
    build(np.array(im), a.out, seed=hash(a.out) & 0xffff)
    if a.still:
        sh = int(im.height * a.still_w / float(im.width))
        im.resize((a.still_w, sh), Image.LANCZOS).save(a.still)
    print(os.path.basename(a.out), im.size, os.path.getsize(a.out) // 1024, "KB")

# Makes every static emo_*.png into an animated emo_*.zip (frames 000.png ...), played by Kivy's zip Image loader.
#   python3 tools/animate_emojis.py ASSETS_DIR
import io, math, os, sys, zipfile
from PIL import Image, ImageDraw

SZ, NF = 144, 14
TAU = 2*math.pi

def kind(name):
    n = name.lower()
    if any(k in n for k in ("love", "heart", "kiss")): return "love"
    if any(k in n for k in ("laugh", "lol", "tongue")): return "laugh"
    if any(k in n for k in ("cry", "sad", "oops")): return "cry"
    if "angry" in n: return "angry"
    if any(k in n for k in ("fire", "star", "party", "clap", "wow")): return "pop"
    if any(k in n for k in ("sleepy", "think", "shh")): return "sway"
    return "bounce"

def frame(src, kd, i):
    ph = i/NF; s = math.sin(ph*TAU); c = math.cos(ph*TAU)
    sx = sy = 1.0; rot = 0.0; dy = 0.0; dx = 0.0
    if kd == "bounce": dy = -10*abs(s); sy = 1+0.05*abs(s); sx = 1-0.04*abs(s)
    elif kd == "love": sx = sy = 1+0.09*max(0, math.sin(ph*TAU*2))
    elif kd == "laugh": dy = -6*abs(math.sin(ph*TAU*2)); rot = 7*math.sin(ph*TAU*2)
    elif kd == "cry": dy = 3*s; rot = 3*s
    elif kd == "angry": dx = 5*math.sin(ph*TAU*3); sx = sy = 1+0.04*abs(s)
    elif kd == "pop": sx = sy = 1+0.12*abs(s); rot = 8*s
    elif kd == "sway": rot = 9*s; dy = 2*c
    w = int(SZ*0.78*sx); h = int(SZ*0.78*sy)
    im = src.resize((max(8, w), max(8, h)), Image.LANCZOS).rotate(rot, resample=Image.BICUBIC, expand=True)
    out = Image.new("RGBA", (SZ, SZ), (0, 0, 0, 0))
    out.alpha_composite(im, (int((SZ-im.width)/2+dx), int((SZ-im.height)/2+dy)))
    d = ImageDraw.Draw(out)
    if kd == "love":
        for k in range(3):
            q = (ph+k/3) % 1; x = 30+k*42+8*math.sin(q*TAU); y = SZ*0.45-q*SZ*0.4; r = 5+3*(1-q)
            d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 90, 150, int(230*(1-q))))
    elif kd == "cry":
        for side in (-1, 1):
            q = (ph+(0 if side < 0 else 0.5)) % 1; x = SZ/2+side*22; y = SZ*0.5+q*SZ*0.35
            d.ellipse([x-4, y-6, x+4, y+6], fill=(110, 200, 255, int(230*(1-q))))
    elif kd == "pop":
        for k in range(4):
            q = (ph*2+k/4) % 1; a = k*TAU/4+0.7; r = 40+q*18
            x = SZ/2+math.cos(a)*r; y = SZ/2+math.sin(a)*r
            d.polygon([(x, y-6), (x+2, y-2), (x+6, y), (x+2, y+2), (x, y+6), (x-2, y+2), (x-6, y), (x-2, y-2)], fill=(255, 235, 120, int(255*(1-q))))
    elif kd == "angry":
        q = abs(s); d.ellipse([SZ-34, 8, SZ-14, 28], outline=(255, 70, 50, int(120+120*q)), width=3)
    elif kd == "sway":
        for k in range(2):
            q = (ph+k/2) % 1; d.text((SZ-40+k*8, 40-q*30), "z", fill=(200, 220, 255, int(220*(1-q))))
    return out

def make(png, zpath):
    src = Image.open(png).convert("RGBA")
    kd = kind(os.path.basename(png)[:-4])
    z = zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED)
    for i in range(NF):
        fr = frame(src, kd, i); al = fr.getchannel("A")
        q = fr.convert("RGB").quantize(96, dither=Image.NONE).convert("RGBA"); q.putalpha(al)
        b = io.BytesIO(); q.save(b, "PNG", optimize=True); z.writestr("%03d.png" % i, b.getvalue())
    z.close()

if __name__ == "__main__":
    d = sys.argv[1]
    for f in sorted(os.listdir(d)):
        if f.startswith("emo_") and f.endswith(".png") and not os.path.exists(os.path.join(d, f[:-4]+".zip")):
            make(os.path.join(d, f), os.path.join(d, f[:-4]+".zip")); print(f)

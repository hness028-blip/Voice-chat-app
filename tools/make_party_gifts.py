# Draws 5 loopable voice-chat gift animations (transparent SVGA, 256x256, 24 frames @12fps)
import io, json, math, random, sys, zipfile
from PIL import Image, ImageDraw, ImageFilter

S, N, SS = 256, 24, 2          # size, frames, supersample
def new(): return Image.new("RGBA", (S*SS, S*SS), (0, 0, 0, 0))
def P(v): return v * SS
def glow(im, blur=8):
    g = im.filter(ImageFilter.GaussianBlur(blur*SS/2)); g.alpha_composite(im); return g
def star(d, cx, cy, r, col):
    pts = []
    for k in range(8):
        a = k*math.pi/4; rr = r if k % 2 == 0 else r*0.3
        pts.append((P(cx+rr*math.cos(a)), P(cy+rr*math.sin(a))))
    d.polygon(pts, fill=col)
def heart(d, cx, cy, r, col):
    pts = []
    for k in range(60):
        t = k/60*2*math.pi
        x = 16*math.sin(t)**3; y = -(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))
        pts.append((P(cx+x*r/16), P(cy+y*r/16)))
    d.polygon(pts, fill=col)
def note(d, cx, cy, r, col):
    d.ellipse([P(cx-r), P(cy), P(cx+r*0.3), P(cy+r*0.8)], fill=col)
    d.rectangle([P(cx+r*0.15), P(cy-r*1.1), P(cx+r*0.3), P(cy+r*0.4)], fill=col)
    d.polygon([(P(cx+r*0.3), P(cy-r*1.1)), (P(cx+r*0.9), P(cy-r*0.6)), (P(cx+r*0.3), P(cy-r*0.4))], fill=col)

def gift_box(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    bob = 3*math.sin(ph*2*math.pi)
    d.rounded_rectangle([P(72), P(150+bob), P(184), P(222+bob)], 10*SS, fill=(150, 90, 230, 255))
    d.rectangle([P(120), P(150+bob), P(136), P(222+bob)], fill=(255, 190, 80, 255))
    lift = 14+10*math.sin(ph*2*math.pi)
    d.rounded_rectangle([P(66), P(124+bob-lift), P(190), P(152+bob-lift)], 8*SS, fill=(185, 120, 255, 255))
    d.rectangle([P(120), P(124+bob-lift), P(136), P(152+bob-lift)], fill=(255, 190, 80, 255))
    mic_y = 120-((ph*1.0) % 1.0)*70
    d.rounded_rectangle([P(116), P(mic_y), P(140), P(mic_y+34)], 12*SS, fill=(255, 235, 150, 255))
    d.arc([P(108), P(mic_y+10), P(148), P(mic_y+48)], 0, 180, fill=(255, 235, 150, 255), width=3*SS)
    im = glow(im, 10)
    d = ImageDraw.Draw(im)
    for k in range(8):
        q = (ph+k/8) % 1.0; a = k*0.8+0.4
        x = 128+math.cos(a)*q*95; y = 130-q*105+math.sin(a)*q*20
        al = int(255*(1-q))
        if k % 2: heart(d, x, y, 10, (255, 110, 170, al))
        else: star(d, x, y, 7, (255, 230, 120, al))
    return im

def soundwave(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    for side, col in ((70, (255, 205, 90, 255)), (186, (255, 120, 110, 255))):
        d.ellipse([P(side-26), P(100), P(side+26), P(152)], fill=col)
        d.rounded_rectangle([P(side-36), P(150), P(side+36), P(215)], 20*SS, fill=col)
    for k in range(3):
        q = (ph+k/3) % 1.0; r = 20+q*80; al = int(220*(1-q))
        for sgn in (1, -1):
            cx = 128+sgn*0
            d.arc([P(70-r*0.0+0-r), P(126-r), P(70+r), P(126+r)], -50, 50, fill=(255, 205, 90, al), width=4*SS)
            d.arc([P(186-r), P(126-r), P(186+r), P(126+r)], 130, 230, fill=(255, 120, 110, al), width=4*SS)
            break
    heart(d, 128, 70+4*math.sin(ph*2*math.pi), 18, (255, 90, 140, 255))
    return glow(im, 8)

def music(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    b = 4*abs(math.sin(ph*2*math.pi))
    d.arc([P(70), P(80-b), P(186), P(190-b)], 180, 360, fill=(255, 60, 210, 255), width=8*SS)
    d.rounded_rectangle([P(60), P(130-b), P(86), P(176-b)], 8*SS, fill=(60, 220, 255, 255))
    d.rounded_rectangle([P(170), P(130-b), P(196), P(176-b)], 8*SS, fill=(60, 220, 255, 255))
    for k in range(5):
        q = (ph+k/5) % 1.0
        x = 60+k*34+10*math.sin(q*6.28); y = 200-q*170
        note(d, x, y, 9, (255, 150, 240, int(255*min(1, 3*(1-q)))))
    return glow(im, 8)

def confetti(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    d.polygon([(P(112), P(210)), (P(144), P(210)), (P(128), P(140))], fill=(255, 200, 70, 255))
    rnd = random.Random(7)
    cols = [(255, 215, 90), (255, 110, 150), (110, 220, 255), (170, 255, 150), (200, 140, 255)]
    for k in range(34):
        a = rnd.uniform(-2.5, -0.65); sp = rnd.uniform(0.5, 1.0); c = cols[k % 5]
        q = min(1.0, ph*1.4 + (k % 4)*0.05) if ph < 0.7 else min(1.0, ph*1.4)
        qq = (ph + (k % 6)/12) % 1.0
        x = 128+math.cos(a)*qq*110*sp; y = 140+math.sin(a)*qq*110*sp+qq*qq*90
        al = int(255*(1-qq**2))
        if k % 3 == 0: star(d, x, y, 6, c+(al,))
        else: d.rectangle([P(x), P(y), P(x+6), P(y+10)], fill=c+(al,))
    d.rounded_rectangle([P(72), P(222), P(184), P(242)], 8*SS, fill=(255, 90, 140, 255))
    return glow(im, 6)

def lantern(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    sw = 5*math.sin(ph*2*math.pi)
    d.line([P(128), P(18), P(128+sw*0.5), P(60)], fill=(255, 220, 150, 255), width=2*SS)
    x0 = 128+sw
    d.ellipse([P(x0-44), P(60), P(x0+44), P(170)], fill=(255, 130, 60, 255))
    d.ellipse([P(x0-22), P(80), P(x0+22), P(150)], fill=(255, 215, 110, 255))
    d.rectangle([P(x0-26), P(56), P(x0+26), P(66)], fill=(200, 60, 40, 255))
    d.rectangle([P(x0-20), P(166), P(x0+20), P(176)], fill=(200, 60, 40, 255))
    for k in range(5): d.line([P(x0), P(176), P(x0+(k-2)*7), P(205)], fill=(255, 200, 100, 255), width=2*SS)
    im = glow(im, 12); d = ImageDraw.Draw(im)
    for k in range(9):
        h = 6+16*abs(math.sin(ph*6.28+k*0.9))
        d.rounded_rectangle([P(70+k*13), P(236-h), P(70+k*13+7), P(236)], 3*SS, fill=(80, 230, 255, 255))
    return im

GIFS = {"party_giftbox": gift_box, "party_soundwave": soundwave, "party_music": music,
        "party_confetti": confetti, "party_lantern": lantern}

def build(fn, out):
    z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED); imgs = {}; sp = []
    for i in range(N):
        im = fn(i).resize((S, S), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "PNG", optimize=True)
        k = "f%03d" % i; z.writestr(k+".png", b.getvalue()); imgs[k] = k+".png"
        fr = [{} for _ in range(N)]
        fr[i] = {"alpha": 1.0, "layout": {"x": 0, "y": 0, "width": S, "height": S}, "transform": {"a": 1, "b": 0, "c": 0, "d": 1, "tx": 0, "ty": 0}}
        sp.append({"imageKey": k, "frames": fr})
    z.writestr("movie.spec", json.dumps({"ver": "1.1.0", "movie": {"viewBox": {"width": S, "height": S}, "fps": 12, "frames": N},
                                         "images": imgs, "sprites": sp}, separators=(",", ":"))); z.close()

if __name__ == "__main__":
    for name, fn in GIFS.items():
        build(fn, "%s/%s.svga" % (sys.argv[1], name)); print(name)

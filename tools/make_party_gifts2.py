# 10 more loopable cartoon gift animations (transparent SVGA 256x256, 24 frames @12fps)
import math, sys
from PIL import ImageDraw
import make_party_gifts as G
from make_party_gifts import new, P, glow, star, heart, note, N

TAU = 2*math.pi
def lamp(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; g = (255, 200, 70, 255)
    d.ellipse([P(60), P(160), P(170), P(210)], fill=g)
    d.rectangle([P(80), P(150), P(150), P(170)], fill=g)
    d.polygon([(P(165), P(170)), (P(215), P(150)), (P(205), P(185))], fill=g)
    d.arc([P(40), P(165), P(80), P(200)], 90, 270, fill=g, width=6*SS if False else 12)
    d.ellipse([P(100), P(142), P(130), P(156)], fill=(255, 235, 150, 255))
    for k in range(40):
        q = (ph+k/40) % 1.0; y = 150-q*100; x = 115+math.sin(q*9+k)*(10+q*30)
        r = 4+q*7; a = int(200*(1-q)); d.ellipse([P(x-r), P(y-r), P(x+r), P(y+r)], fill=(180, 100, 255, a))
    heart(d, 115, 52+3*math.sin(ph*TAU), 26, (255, 90, 170, 255))
    return glow(im, 8)
SS = G.SS
def pizza(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    b = 10*abs(math.sin(ph*TAU)); oy = -b
    d.polygon([(P(50), P(70+oy)), (P(206), P(70+oy)), (P(128), P(215+oy))], fill=(255, 190, 80, 255))
    d.rounded_rectangle([P(46), P(58+oy), P(210), P(84+oy)], 12*SS, fill=(235, 150, 50, 255))
    d.polygon([(P(62), P(88+oy)), (P(194), P(88+oy)), (P(128), P(200+oy))], fill=(255, 215, 90, 255))
    for (x, y) in ((100, 110), (150, 112), (126, 150), (115, 180 )):
        d.ellipse([P(x-11), P(y-11+oy), P(x+11), P(y+11+oy)], fill=(210, 50, 50, 255))
    d.ellipse([P(120), P(205+oy+b), P(136), P(240+oy+b)], fill=(255, 215, 90, 255))
    for k in range(5):
        q = (ph+k/5) % 1; star(d, 40+k*45, 40+20*math.sin(q*TAU), 6, (255, 240, 150, int(255*abs(math.sin(q*3.14)))))
    return glow(im, 6)
def moon(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; s = 3*math.sin(ph*TAU)
    d.ellipse([P(40), P(50+s), P(170), P(180+s)], fill=(255, 235, 150, 255))
    d.ellipse([P(70), P(40+s), P(190), P(160+s)], fill=(0, 0, 0, 0))
    im2 = new(); d2 = ImageDraw.Draw(im2)
    d2.ellipse([P(40), P(50+s), P(170), P(180+s)], fill=(255, 235, 150, 255))
    cut = new(); dc = ImageDraw.Draw(cut); dc.ellipse([P(75), P(40+s), P(195), P(160+s)], fill=(255, 255, 255, 255))
    from PIL import ImageChops
    a = ImageChops.subtract(im2.getchannel("A"), cut.getchannel("A")); im2.putalpha(a); im = im2; d = ImageDraw.Draw(im)
    star(d, 160, 150-s, 30, (255, 220, 90, 255))
    d.ellipse([P(150), P(146-s), P(156), P(152-s)], fill=(60, 40, 20, 255)); d.ellipse([P(166), P(146-s), P(172), P(152-s)], fill=(60, 40, 20, 255))
    for k in range(7):
        q = (ph*2+k/7) % 1; star(d, 30+k*30, 30+((k*37) % 60), 5, (255, 255, 200, int(255*abs(math.sin(q*3.14)))))
    return glow(im, 8)
def hero(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; w = 8*math.sin(ph*TAU*2)
    d.polygon([(P(112), P(100)), (P(30+w), P(130)), (P(55), P(200+w)), (P(95), P(165)), (P(118), P(215)), (P(140), P(100))], fill=(230, 40, 60, 255))
    d.rounded_rectangle([P(104), P(60), P(150), P(130)], 22*SS, fill=(210, 215, 230, 255))
    d.rectangle([P(124), P(125), P(132), P(180)], fill=(150, 155, 170, 255))
    for k in range(4):
        y = 70+k*35; d.line([P(185), P(y), P(235-((ph*80+k*20) % 40)), P(y)], fill=(255, 255, 255, 200), width=3*SS)
    star(d, 205, 45, 12, (255, 220, 60, 255))
    return glow(im, 6)
def bouquet(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; open_ = 0.75+0.25*math.sin(ph*TAU)
    d.polygon([(P(100), P(150)), (P(156), P(150)), (P(128), P(235))], fill=(110, 200, 120, 255))
    cols = [(255, 120, 170), (255, 215, 80), (190, 120, 255), (255, 140, 100), (255, 120, 170)]
    pos = [(128, 70), (85, 100), (171, 100), (105, 135), (151, 135)]
    for (x, y), c in zip(pos, cols):
        r = 24*open_
        for k in range(6):
            a = k*TAU/6; d.ellipse([P(x+math.cos(a)*r*0.8-r*0.6), P(y+math.sin(a)*r*0.8-r*0.6), P(x+math.cos(a)*r*0.8+r*0.6), P(y+math.sin(a)*r*0.8+r*0.6)], fill=c+(255,))
        d.ellipse([P(x-r*0.45), P(y-r*0.45), P(x+r*0.45), P(y+r*0.45)], fill=(255, 245, 160, 255))
    for k in range(6):
        q = (ph+k/6) % 1; star(d, 50+k*30, 200-q*160, 5, (255, 240, 200, int(255*(1-q))))
    return glow(im, 5)
def trophy(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; g = (255, 200, 40, 255)
    d.polygon([(P(80), P(60)), (P(176), P(60)), (P(160), P(140)), (P(96), P(140))], fill=g)
    d.ellipse([P(50), P(70), P(90), P(120)], outline=g, width=8); d.ellipse([P(166), P(70), P(206), P(120)], outline=g, width=8)
    d.rectangle([P(118), P(140), P(138), P(180)], fill=g); d.rounded_rectangle([P(88), P(180), P(168), P(210)], 8*SS, fill=(200, 140, 30, 255))
    star(d, 128, 100, 16, (255, 255, 255, 255))
    for k in range(10):
        q = (ph+k/10) % 1; a = k*TAU/10; r = 40+q*80
        x = 128+math.cos(a)*r; y = 110+math.sin(a)*r*0.8
        if k % 2: star(d, x, y, 8, (80, 255, 200, int(255*(1-q))))
        else: d.rectangle([P(x), P(y), P(x+7), P(y+7)], fill=(255, 90, 220, int(255*(1-q))))
    return glow(im, 7)
def icecream(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; b = 4*math.sin(ph*TAU)
    d.polygon([(P(88), P(130+b)), (P(168), P(130+b)), (P(128), P(230+b))], fill=(225, 170, 100, 255))
    d.ellipse([P(78), P(60+b), P(178), P(150+b)], fill=(255, 170, 200, 255))
    d.ellipse([P(95), P(25+b), P(161), P(90+b)], fill=(255, 235, 160, 255))
    for (x, y) in ((100, 100), (155, 105), (128, 75)):
        d.rectangle([P(x), P(y+b), P(x+4), P(y+12+b)], fill=(120, 220, 255, 255))
    d.ellipse([P(105), P(100+b), P(113), P(110+b)], fill=(70, 40, 40, 255)); d.ellipse([P(143), P(100+b), P(151), P(110+b)], fill=(70, 40, 40, 255))
    d.arc([P(115), P(108+b), P(141), P(130+b)], 20, 160, fill=(70, 40, 40, 255), width=3*SS)
    q = ph; d.ellipse([P(76), P(145+b+q*20), P(88), P(165+b+q*20)], fill=(255, 170, 200, int(255*(1-q))))
    return glow(im, 5)
def clover(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    cx, cy = 128, 118
    for k in range(4):
        a = k*TAU/4+ph*TAU+0.78
        x = cx+math.cos(a)*34; y = cy+math.sin(a)*34
        d.ellipse([P(x-34), P(y-34), P(x+34), P(y+34)], fill=(60, 200, 90, 255))
    d.ellipse([P(cx-14), P(cy-14), P(cx+14), P(cy+14)], fill=(35, 150, 65, 255))
    d.line([P(cx), P(cy), P(cx+10), P(225)], fill=(60, 170, 80, 255), width=8*SS if False else 14)
    for k in range(8):
        q = (ph+k/8) % 1; a = k*TAU/8; r = 70+q*40
        star(d, cx+math.cos(a)*r, cy+math.sin(a)*r, 7, (255, 220, 70, int(255*(1-q))))
    return glow(im, 6)
def guitar(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N
    rot = 12*math.sin(ph*TAU)
    body = new(); db = ImageDraw.Draw(body)
    db.ellipse([P(70), P(120), P(150), P(200)], fill=(230, 60, 50, 255)); db.ellipse([P(55), P(150), P(135), P(230)], fill=(230, 60, 50, 255))
    db.ellipse([P(88), P(158), P(108), P(178)], fill=(40, 20, 20, 255))
    db.rectangle([P(130), P(30), P(144), P(165)], fill=(150, 90, 40, 255)); db.rounded_rectangle([P(124), P(15), P(150), P(40)], 6*SS, fill=(60, 40, 30, 255))
    body = body.rotate(rot, resample=3, center=(P(100), P(160)))
    im.alpha_composite(body); d = ImageDraw.Draw(im)
    for k in range(4):
        q = (ph+k/4) % 1; note(d, 170+k*20 % 60, 190-q*160, 9, (80, 240, 255, int(255*(1-q))))
    for k in range(3):
        d.line([P(30), P(60+k*40), P(60-(ph*30+k*10) % 20), P(60+k*40)], fill=(255, 80, 200, 200), width=3*SS)
    return glow(im, 7)
def unicorn(t):
    im = new(); d = ImageDraw.Draw(im); ph = t/N; s = 1+0.04*math.sin(ph*TAU)
    for k, c in enumerate([(255, 90, 100), (255, 190, 80), (255, 240, 100), (110, 220, 130), (100, 170, 255), (180, 120, 255)]):
        d.arc([P(30+k*7), P(90+k*7), P(226-k*7), P(300-k*7)], 180, 360, fill=c+(255,), width=7*SS)
    cx, cy, r = 128, 140, 48*s
    d.polygon([(P(cx-8), P(cy-r+6)), (P(cx+8), P(cy-r+6)), (P(cx), P(cy-r-48))], fill=(255, 220, 90, 255))
    d.ellipse([P(cx-r), P(cy-r), P(cx+r), P(cy+r)], fill=(250, 245, 255, 255))
    d.polygon([(P(cx-r+4), P(cy-r+14)), (P(cx-r+20), P(cy-r-14)), (P(cx-r+34), P(cy-r+4))], fill=(250, 245, 255, 255))
    for x in (cx-17, cx+17): d.ellipse([P(x-6), P(cy-6), P(x+6), P(cy+8)], fill=(80, 50, 110, 255))
    d.arc([P(cx-12), P(cy+8), P(cx+12), P(cy+30)], 20, 160, fill=(200, 90, 130, 255), width=3*SS)
    d.ellipse([P(cx-34), P(cy+10), P(cx-20), P(cy+22)], fill=(255, 170, 200, 255)); d.ellipse([P(cx+20), P(cy+10), P(cx+34), P(cy+22)], fill=(255, 170, 200, 255))
    for k in range(7):
        q = (ph+k/7) % 1; star(d, 30+k*32, 50+((k*53) % 120), 7, (255, 255, 200, int(255*abs(math.sin(q*3.14)))))
    return glow(im, 6)

G2 = {"party_lamp": lamp, "party_pizza": pizza, "party_moon": moon, "party_hero": hero, "party_bouquet": bouquet,
      "party_trophy": trophy, "party_icecream": icecream, "party_clover": clover, "party_guitar": guitar, "party_unicorn": unicorn}
if __name__ == "__main__":
    for n, fn in G2.items():
        G.build(fn, "%s/%s.svga" % (sys.argv[1], n)); print(n)

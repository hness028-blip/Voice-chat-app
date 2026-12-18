# Turns our sprite-sheet effects (assets/fx_*.png + .json) into SVGA 1.x files
# for the svga/ server folder. Frames are cross-faded so a 10 fps sheet plays
# as a smooth 30 fps SVGA.
import io, json, os, sys, zipfile
from PIL import Image

OUT_FPS = 30


def convert(png, info, out):
    sheet = Image.open(png).convert("RGBA")
    n, cols, w, h = info["n"], info["cols"], info["w"], info["h"]
    src_fps = float(info.get("fps", 10)) or 10.0
    step = OUT_FPS / src_fps                  # output frames per source frame
    total = int(round(n * step))
    imgs, sprites = {}, []
    z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for i in range(n):
        r, c = divmod(i, cols)
        fr = sheet.crop((c * w, r * h, c * w + w, r * h + h))
        bio = io.BytesIO()
        fr.save(bio, "PNG")
        key = "f%03d" % i
        z.writestr(key + ".png", bio.getvalue())
        imgs[key] = key + ".png"
    for i in range(n):
        frames = []
        for t in range(total):
            pos = t / step                    # position in source frames
            k = int(pos)
            frac = pos - k
            if k == i:
                a = 1.0
            elif k + 1 == i and k + 1 < n:
                a = round(frac, 3)            # next frame fades in on top
            else:
                a = 0.0
            if a > 0:
                frames.append({"alpha": a, "layout": {"x": 0, "y": 0, "width": w, "height": h},
                               "transform": {"a": 1, "b": 0, "c": 0, "d": 1, "tx": 0, "ty": 0}})
            else:
                frames.append({})
        sprites.append({"imageKey": "f%03d" % i, "frames": frames})
    spec = {"ver": "1.1.0", "movie": {"viewBox": {"width": w, "height": h}, "fps": OUT_FPS, "frames": total},
            "images": imgs, "sprites": sprites}
    z.writestr("movie.spec", json.dumps(spec, separators=(",", ":")))
    z.close()


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    for fn in sorted(os.listdir(src)):
        if fn.startswith("fx_") and fn.endswith(".json"):
            name = fn[:-5]
            info = json.load(open(os.path.join(src, fn)))
            convert(os.path.join(src, name + ".png"), info, os.path.join(dst, name + ".svga"))
            print(name, os.path.getsize(os.path.join(dst, name + ".svga")) // 1024, "KB")

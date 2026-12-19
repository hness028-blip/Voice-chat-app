# Cuts single items (crown, lion, roses, rocket, yacht) out of a showcase GIF -> one SVGA each.
import io, json, sys, zipfile
import numpy as np
from PIL import Image, ImageSequence

ITEMS = {  # name: (x0, y0, x1, y1) in the 640x360 clip
    "show_crown": (265, 12, 405, 104), "show_lion": (385, 66, 520, 245),
    "show_roses": (250, 226, 390, 360), "show_rocket": (112, 0, 216, 262),
    "show_yacht": (22, 268, 252, 348),
}

def cut(frame, box):
    x0, y0, x1, y1 = box
    a = np.asarray(frame.convert("RGB").crop(box)).astype(np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    ell = np.clip((1.0 - d) / 0.25, 0, 1)
    lum = a.max(axis=2)
    key = np.clip((lum - 22) / 38.0, 0, 1)
    al = (ell * key * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([a.astype(np.uint8), al]), "RGBA")

def build(frames, box, out, fps=10):
    w, h = box[2] - box[0], box[3] - box[1]
    z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    imgs, sprites = {}, []
    n = len(frames)
    for i, f in enumerate(frames):
        b = io.BytesIO(); cut(f, box).save(b, "PNG", optimize=True)
        k = "f%03d" % i; z.writestr(k + ".png", b.getvalue()); imgs[k] = k + ".png"
        fr = [{} for _ in range(n)]
        fr[i] = {"alpha": 1.0, "layout": {"x": 0, "y": 0, "width": w, "height": h},
                 "transform": {"a": 1, "b": 0, "c": 0, "d": 1, "tx": 0, "ty": 0}}
        sprites.append({"imageKey": k, "frames": fr})
    spec = {"ver": "1.1.0", "movie": {"viewBox": {"width": w, "height": h}, "fps": fps, "frames": n},
            "images": imgs, "sprites": sprites}
    z.writestr("movie.spec", json.dumps(spec, separators=(",", ":"))); z.close()

if __name__ == "__main__":
    gif, outdir = sys.argv[1], sys.argv[2]
    frames = [f.copy() for f in ImageSequence.Iterator(Image.open(gif))]
    for name, box in ITEMS.items():
        build(frames, box, "%s/%s.svga" % (outdir, name))
        print(name)

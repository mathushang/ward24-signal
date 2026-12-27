"""Turns the frames from ward_story.py into the light WebP files the front page loads (site/model).

  python3 scripts/blender/pack.py FRAMES_DIR        needs Pillow

Frames are laid on the panel colour of the page. Shadows get a slate tint so gaps between areas never go black.
Two sizes: l for desktop, s for phones and small windows.
"""
import json, os, re, sys
from PIL import Image, ImageChops

SRC, OUT = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "site", "model")
PANEL, SHADE = (0xA9, 0xBC, 0xC9), (0x3C, 0x50, 0x60)
SIZES = dict(l=dict(hold=(2000, 80), f=(1400, 66)), s=dict(hold=(1000, 76), f=(800, 60)))   # width, quality
J = json.load(open(f"{SRC}/frame.json")); W, H = J["size"]

def flat(path):
    im = Image.open(path).convert("RGBA"); r, g, b, a = im.split(); top = ImageChops.lighter(ImageChops.lighter(r, g), b)
    tint = top.point([round(255 * (1 - min(1, v / 26))) for v in range(256)])       # 255 where the pixel is only shadow
    im = Image.composite(Image.new("RGB", im.size, SHADE), im.convert("RGB"), tint); return Image.composite(im, Image.new("RGB", im.size, PANEL), a)
def save(im, path, width, q):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if im.width > width: im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(path, "WEBP", quality=q, method=6); return os.path.getsize(path)

total = dict(l=0, s=0); have = []; names = sorted(n for n in os.listdir(SRC) if re.fullmatch(r"(hold-\d|f-\d-\d\d)\.png", n))
for n in names:
    im = flat(f"{SRC}/{n}"); kind = "hold" if n.startswith("hold") else "f"
    for k, z in SIZES.items(): total[k] += save(im, f"{OUT}/{k}/{n[:-4]}.webp", *z[kind])
    if kind == "f": have.append([int(n[2]), int(n[4:6])])
for i, st in enumerate(J["steps"]):
    if "windows" not in st: continue
    q = [c for t in st["windows"] for w in t for c in w]; x0, x1, y0, y1 = min(q[::2]) - .004, max(q[::2]) + .004, min(q[1::2]) - .004, max(q[1::2]) + .004; st["lit"] = [round(v, 4) for v in (x0, y0, x1, y1)]
    im = flat(f"{SRC}/lit-{i}.png"); im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height))); total["l"] += save(im, f"{OUT}/lit-{i}.webp", 4000, 82)
if os.path.exists(f"{SRC}/pin.json"):
    J["pin"] = json.load(open(f"{SRC}/pin.json"))["box"]
    for n in ("pearl", "lime", "shadow"):
        im = Image.open(f"{SRC}/pin-{n}.png").convert("RGBA"); save(im, f"{OUT}/pin-{n}.webp", 360, 84)
J["have"] = have; json.dump(J, open(f"{OUT}/frame.json", "w"), separators=(",", ":"))
for old in [f"{OUT}/{k}/{f}" for k in SIZES for f in os.listdir(f"{OUT}/{k}") if f[:-5] + ".png" not in names]: os.remove(old)
print(len(names), "frames,", ", ".join(f"{k}: {v / 1e6:.1f} MB" for k, v in total.items()))

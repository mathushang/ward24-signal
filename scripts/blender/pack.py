"""Turns the frames from ward_story.py into the light WebP files the front page loads (site/model).

  python3 scripts/blender/pack.py FRAMES_DIR        needs Pillow

Frames are laid on the panel colour of the page. Shadows get a slate tint so gaps between areas never go black.
Two sizes: l for desktop, s for phones and small windows. Resting views are single files. Moves are bundled: one .webp file holds many
WebP pictures end to end, and frame.json says where each one starts, so the page makes few requests.
"""
import io, json, os, re, sys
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

packs = dict(l={}, s={})
def bundle(n):               # every second picture of a move comes first, the ones between them later
    return f"f-{n[2]}{'b' if n[-1] == 'h' or int(n[4:6]) % 2 else 'a'}" if n[0] == "f" else n[:5]
total = dict(l=0, s=0); have = []; names = sorted(n for n in os.listdir(SRC) if re.fullmatch(r"(hold-\d|f-\d-\d\dh?|m-\w+-(\d\d|hold))\.png", n))
for n in names:
    im = flat(f"{SRC}/{n}"); kind = "hold" if "hold" in n else "f"
    for k, z in SIZES.items():
        if n.startswith(("hold", "m-none")): total[k] += save(im, f"{OUT}/{k}/{n[:-4]}.webp", *z[kind]); continue
        buf = io.BytesIO(); w, q = z[kind]; pic = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width > w else im; pic.save(buf, "WEBP", quality=q, method=6); packs[k].setdefault(bundle(n[:-4]), []).append((n[:-4], buf.getvalue()))
    if n[0] == "f": have.append([int(n[2]), int(n[4:6]) + (.5 if "h" in n[4:] else 0)])
for i, st in enumerate(J["steps"]):
    if "windows" not in st: continue
    q = [c for t in st["windows"] for w in t for c in w]; x0, x1, y0, y1 = min(q[::2]) - .004, max(q[::2]) + .004, min(q[1::2]) - .004, max(q[1::2]) + .004; st["lit"] = [round(v, 4) for v in (x0, y0, x1, y1)]
    im = flat(f"{SRC}/lit-{i}.png"); im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height))); total["l"] += save(im, f"{OUT}/lit-{i}.webp", 4000, 82)
if os.path.exists(f"{SRC}/pin.json"):
    J["pin"] = json.load(open(f"{SRC}/pin.json"))["box"]
    for n in ("pearl", "behind", "shadow"):
        im = Image.open(f"{SRC}/pin-{n}.png").convert("RGBA"); save(im, f"{OUT}/pin-{n}.webp", 360, 84)
for st in J["steps"]:         # postal areas whose whole set of travelling lines is here
    if "sets" in st: f0 = st["focus"][0]; st["ready"] = [a for a in st["sets"] if "m-none-00.png" in names and all(f"m-{a}-{i:02d}.png" in names for i in range(1, st["clip"])) and (a == f0 or f"m-{a}-hold.png" in names)]
J["packs"] = dict(l={}, s={})
for k in SIZES:
    for b, items in sorted(packs[k].items()):
        at = 0; J["packs"][k][b] = []
        for n, d in items: J["packs"][k][b].append([n, at, len(d)]); at += len(d)
        open(f"{OUT}/{k}/{b}.webp", "wb").write(b"".join(d for _, d in items)); total[k] += at
J["have"] = have; json.dump(J, open(f"{OUT}/frame.json", "w"), separators=(",", ":"))
for old in [f"{OUT}/{k}/{f}" for k in SIZES for f in os.listdir(f"{OUT}/{k}") if not (f.endswith(".webp") and f[:-5] + ".png" in names and f.startswith(("hold", "m-none"))) and f[:-5] not in packs[k]]: os.remove(old)
print(len(names), "frames,", ", ".join(f"{k}: {v / 1e6:.1f} MB" for k, v in total.items()))

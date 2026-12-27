"""Ward 24 front page: builds the scroll model in Blender and renders it.

  Blender -b --factory-startup -P scripts/blender/ward_story.py -- COMMAND [options]

  save     --blend FILE              write the scene to a .blend to look at
  stills   --out DIR [--pct --samples]  one test frame per scroll step
  render   --out DIR [--pct --samples]  every frame; files already in DIR are skipped, so it can be stopped and resumed
  clips    --out DIR [--pct --samples]  only the postal areas finding their matches (part of render)
  manifest --out DIR                 frame.json only: where labels, windows and pins sit in the frames

Look (materials, lights, camera angle, building kit) follows the original neighbourhood loop, site/loops/ward24.mp4.
Counts come from site/data. How much of each area rises (ahead) and sinks (behind) is baked into the frames. Lit windows and pins are not:
the page draws those itself from the data. Houses, towers and trees are a toy layout, not real locations.
"""
import argparse, csv, json, math, os, random, re, sys, time
import bpy
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "site", "data")
ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--out", default="."); ap.add_argument("--blend"); ap.add_argument("--pct", type=int, default=100)
ap.add_argument("--samples", type=int, default=96); ap.add_argument("--only", default=""); ap.add_argument("--between", type=int, default=23)
opt = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
random.seed(24); R = random.random
RES = (1400, 1120)          # moving frames
HOLD = 1.5                  # the six resting frames are rendered this much larger
WIDTH = 22.0                # longest side of the ward, in scene units (a big lot is 2.4)
GRID = 73.5                 # turns the ward so its street grid sits square to the original camera angle

# ------------------------------------------------------------------ data
def load(n): return json.load(open(os.path.join(DATA, n), encoding="utf-8"))
ED, SC, FIND, GEO = load("editorial.json"), {r["id"]: r for r in load("scorecard.json")["rows"]}, load("findings.json"), load("areas.geojson")
AREAS = sorted({f["properties"]["area"] for f in GEO["features"]})
def cell_class(r):          # same rule as cellClass in site/app.js
    if r["verdict"] == "too few events to judge": return "few"
    d, n = r.get("agreement_direction"), r.get("agreement") or 0
    return {"worse": "bad", "better": "good"}.get(d, "flat") if n >= 2 else "flat"
STORY = [r for r in SC.values() if not r["measure"].startswith("311_") and r["measure"] != "capital_per_resident" and r["area"] in AREAS and cell_class(r) != "few"]
TRAIL = {a: sum(r["area"] == a and cell_class(r) == "bad" for r in STORY) for a in AREAS}
COUNT = {a: {k: sum(r["area"] == a and cell_class(r) == k for r in STORY) for k in ("good", "flat", "bad")} for a in AREAS}
MATCH = "M1H"               # the example for "how we compare": one neighbourhood, so its ten matches are the ones the numbers use
STEPS = [dict(kind="intro"), dict(kind="match", focus=[MATCH]), dict(kind="gaps")]
for a in ED["brief"]["attention"]:
    if a["finding"] not in ED["findings"] or a["row"] not in SC: continue
    if a.get("pins"): STEPS.append(dict(kind="pins", focus=[p["area"] for p in a["pins"]]))
    else: STEPS.append(dict(kind="pair", focus=[SC[a["row"]]["area"]]))
GREEN = sorted({r.split(":")[1] for g in ED["brief"]["going_well"] for r in ED["findings"].get(g["finding"], {}).get("rows", []) if r.startswith("canopy")})
STEPS.append(dict(kind="good", green=GREEN))
print("STORY", TRAIL, STEPS, flush=True)

# ------------------------------------------------------------------ flat geometry helpers
def area_of(p): return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2
def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; l = dx * dx + dy * dy
    t = 0 if l == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l)); return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
def edge_dist(p, ring): return min(seg_dist(p, ring[i - 1], ring[i]) for i in range(len(ring)))
def inside(p, ring):
    ok = False
    for i in range(len(ring)):
        a, b = ring[i], ring[i - 1]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: ok = not ok
    return ok
def field(rings, pad=1.0, step=.05, on=None):       # signed distance to a set of outlines on a grid, positive inside
    P_ = np.array([p for r in rings for p in r]); lo, hi = P_.min(0) - pad, P_.max(0) + pad; X, Y = on or np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step)); D = np.full(X.shape, 1e9); I = np.zeros(X.shape, bool)
    for r in rings:
        for i in range(len(r)):
            (ax, ay), (bx, by) = r[i - 1], r[i]; dx, dy = bx - ax, by - ay; l = dx * dx + dy * dy
            if l < 1e-12: continue
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / l, 0, 1); D = np.minimum(D, np.hypot(X - ax - t * dx, Y - ay - t * dy))
            if ay != by: I ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
    return lo, step, np.where(I, D, -D)
def thin(q, tol):           # Douglas-Peucker on a closed line
    def dp(p):
        if len(p) < 3: return p
        d = [seg_dist(x, p[0], p[-1]) for x in p[1:-1]]; m = max(range(len(d)), key=d.__getitem__)
        return [p[0], p[-1]] if d[m] < tol else dp(p[:m + 2])[:-1] + dp(p[m + 1:])
    k = max(range(len(q)), key=lambda i: math.dist(q[i], q[0])); return dp(q[:k + 1])[:-1] + dp(q[k:] + q[:1])[:-1]
def contour(fl, level, tol=.018, least=.3):    # closed lines where the field equals level, counter-clockwise
    lo, h, D = fl; D = D - level; D[np.abs(D) < 1e-9] = 1e-9; B = D > 0; mix = B[:-1, :-1].astype(int) + B[1:, :-1] + B[:-1, 1:] + B[1:, 1:]; seg = {}
    for y, x in zip(*np.where((mix > 0) & (mix < 4))):
        c = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]; v = [D[p[1], p[0]] for p in c]; ins, outs = [], []
        for i in range(4):
            a, b, va, vb = c[i], c[(i + 1) % 4], v[i], v[(i + 1) % 4]
            if (va > 0) != (vb > 0):
                t = va / (va - vb); e = tuple(sorted((a, b))); p = (float(lo[0] + (a[0] + (b[0] - a[0]) * t) * h), float(lo[1] + (a[1] + (b[1] - a[1]) * t) * h)); (outs if va > 0 else ins).append((e, p))
        for (e0, p0), (e1, p1) in zip(outs, ins if len(ins) == 1 or v[0] > 0 else ins[::-1]): seg[e0] = (e1, p0)
    out = []
    while seg:
        k = next(iter(seg)); line = []
        while k in seg: k, p = seg.pop(k); line.append(p)
        if len(line) > 8: line = thin(line, tol)
        a = area_of(line) if len(line) > 3 else 0
        if abs(a) > least: out.append(line if a > 0 else line[::-1])
    return out
def offset(ring, d):
    out = []; n = len(ring)
    for i in range(n):
        a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]; l1, l2 = math.dist(a, b), math.dist(b, c)
        n1, n2 = (-(b[1] - a[1]) / l1, (b[0] - a[0]) / l1), (-(c[1] - b[1]) / l2, (c[0] - b[0]) / l2); k = max(.45, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((b[0] + (n1[0] + n2[0]) / k * d, b[1] + (n1[1] + n2[1]) / k * d))
    return out

kx = math.cos(math.radians(43.76)); ca, sa = math.cos(math.radians(GRID)), math.sin(math.radians(GRID))
def flat(c): x, y = c[0] * kx, c[1]; return (x * ca - y * sa, x * sa + y * ca)
polys = [(f["properties"], [flat(c) for c in p[0][:-1]]) for f in GEO["features"] for p in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"])]
xs, ys = [p[0] for _, r in polys for p in r], [p[1] for _, r in polys for p in r]
S = WIDTH / max(max(xs) - min(xs), max(ys) - min(ys)); cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
def place(p): return ((p[0] - cx) * S, (p[1] - cy) * S)
RINGS = {a: [] for a in AREAS}; LABEL = {}
for pr, r in polys:
    LABEL[pr["area"]] = place(flat((pr["label_lon"], pr["label_lat"]))); RINGS[pr["area"]].append([place(p) for p in r])
# opening by a small radius takes off thread-thin hooks the outline picks up along creeks; the rest of the real outline is kept
for a in AREAS: RINGS[a] = contour(field(contour(field(RINGS[a]), .13, .006)), -.13)
ROADS = {a: contour(field(v), .16) for a, v in RINGS.items()}
CENTRE = {a: (sum(area_of(r) * sum(p[0] for p in r) / len(r) for r in v) / sum(map(area_of, v)), sum(area_of(r) * sum(p[1] for p in r) / len(r) for r in v) / sum(map(area_of, v))) for a, v in RINGS.items()}
def clear(p, a): return max((edge_dist(p, r) for r in RINGS[a] if inside(p, r)), default=-1)
def rect_ok(x, y, w, d, a, m):
    pts = [(x + sx * w / 2 * t, y + d / 2 * s) for s in (-1, 1) for sx in (-1, 1) for t in (0, .5, 1)] + [(x + s * w / 2, y + sy * d / 2 * t) for s in (-1, 1) for sy in (-1, 1) for t in (0, .5, 1)]
    if min(clear(p, a) for p in pts) < m: return False
    return not any(abs(p[0] - x) < w / 2 and abs(p[1] - y) < d / 2 for r in RINGS[a] for p in r)

# ------------------------------------------------------------------ scene, materials (numbers from the original build.py)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; sc.name = "Ward 24 story"
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1,)
LIME = (.28, 1.05, .002, 1)   # what AgX turns into the site lime, A6E36B, as near as it gets
BEHIND = "C4837B"           # soft red: results behind similar places. Lime is for results ahead.
FADE = "9FB4C2"             # what an area turns into while another one is the subject
def mat(name, h, rough=.6, coat=0, metal=0, bump=0, glow=0, fade=True, own=0):
    """Object colour R fades the surface towards FADE. Object colour A switches the glow on."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .08; b.inputs["Metallic"].default_value = metal
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    if fade:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(oi.outputs["Color"], sp.inputs[0]); nt.links.new(sp.outputs[0], mx.inputs[0])
        col = [i for i in mx.inputs if i.type == "RGBA"]; col[0].default_value = lin(h); col[1].default_value = lin(FADE); nt.links.new([o for o in mx.outputs if o.type == "RGBA"][0], b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = lin(h)
    if glow:
        ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY"; ma.inputs[1].default_value = glow; nt.links.new(oi.outputs["Alpha"], ma.inputs[0]); nt.links.new(ma.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = lin(BEHIND)
    if own: b.inputs["Emission Strength"].default_value = own; b.inputs["Emission Color"].default_value = lin(h) if name in ("pearl", "behind") else LIME
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 55; n.inputs["Detail"].default_value = 6
        g = nt.nodes.new("ShaderNodeBump"); g.inputs["Strength"].default_value = bump; g.inputs["Distance"].default_value = .02; nt.links.new(n.outputs[0], g.inputs["Height"]); nt.links.new(g.outputs[0], b.inputs["Normal"])
    return m
M = dict(slab=mat("slab", "5E7486", .5, .2, 0, .12), core=mat("core", "4C6071", .6), road=mat("road", "7F909D", .85, 0, 0, .3), lot=mat("lot", "E9ECEB", .8, 0, 0, .15),
         white=mat("white", "F3F2EE", .6, 0, 0, .12), pale=mat("pale", "CBD6DD", .55, 0, 0, .1), blue=mat("blue", "5B7C96", .45, .2, 0, .08), navy=mat("navy", "20394F", .35, .4, 0, .05),
         grass=mat("grass", "7E9A63", .95, 0, 0, .8), leaf=mat("leaf", "2F6138", .9, 0, 0, .9), leaf2=mat("leaf2", "55803F", .9, 0, 0, .9), trunk=mat("trunk", "6B5138", .8),
         line=mat("line", "F5F5F0", .7), steel=mat("steel", "D5DADC", .22, 0, 1, fade=False), brick=mat("brick", "A65A3E", .75, 0, 0, .2), win=mat("win", "2B4152", .12, glow=1.0),
         layer=mat("layer", "84DB38", .38, .4, own=.09), lime=mat("lime", "84DB38", .16, 1, fade=False, own=.3), pearl=mat("pearl", "F6F6F1", .2, 1, fade=False, own=.22),
         red=mat("red", BEHIND, .6, .1, fade=False), plinth=mat("plinth", "8C9DAA", .7, .1, fade=False), behind=mat("behind", BEHIND, .25, 1, fade=False, own=.12))

class Geo:
    def __init__(s): s.v = []; s.f = []
    def box(s, x, y, z, w, d, h):
        i = len(s.v); s.v += [(x + a * w / 2, y + b * d / 2, z + c * h) for a, b, c in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        s.f += [tuple(i + k for k in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    def gable(s, x, y, z, w, d, h):
        i = len(s.v); s.v += [(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z), (x, y - d / 2, z + h), (x, y + d / 2, z + h)]
        s.f += [(i + 3, i + 2, i + 1, i), (i, i + 1, i + 4), (i + 2, i + 3, i + 5), (i + 1, i + 2, i + 5, i + 4), (i + 3, i, i + 4, i + 5)]
    def plate(s, ring, z0, z1, bev):
        n = len(ring)
        for d, z in ((bev, z0), (0, z0 + bev), (0, z1 - bev), (bev * .3, z1 - bev * .3), (bev, z1)):
            s.v += [(x, y, z) for x, y in offset(ring, d)]
        i = len(s.v) - 5 * n; s.f += [tuple(i + k for k in reversed(range(n))), tuple(i + 4 * n + k for k in range(n))]
        s.f += [(i + r * n + k, i + r * n + (k + 1) % n, i + (r + 1) * n + (k + 1) % n, i + (r + 1) * n + k) for r in range(4) for k in range(n)]
    def make(s, name, m, parent=None, bevel=0, seg=3, smooth=0):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.update(); me.materials.append(M[m]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = parent; o.color = (0, 0, 0, 0)
        if bevel:
            b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"
            for p in me.polygons: p.use_smooth = True
            w = o.modifiers.new("w", "WEIGHTED_NORMAL"); w.keep_sharp = True
        if smooth:
            for p in me.polygons: p.use_smooth = True
            me.set_sharp_from_angle(angle=math.radians(smooth))
        return o
def empty(name, parent=None): o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.parent = parent; return o

# ------------------------------------------------------------------ the lot grid: big lots first, then half and quarter lots in the gaps
P, L = 2.4, 1.9
def cells(ox, oy):
    n = int(WIDTH / P / 2) + 2; return [(ox + i * P, oy + j * P) for i in range(-n, n + 1) for j in range(-n, n + 1)]
def fits(ox, oy): return sum(any(rect_ok(x, y, L, L, a, .24) for a in AREAS) for x, y in cells(ox, oy))
OX, OY = max(((i * .3, j * .3) for i in range(8) for j in range(8)), key=lambda q: fits(*q))
LOTS = []                   # (area, x, y, size)
for x, y in cells(OX, OY):
    stack = [(x, y, P)]
    while stack:
        u, v, p = stack.pop(); w = p * L / P; a = next((a for a in AREAS if rect_ok(u, v, w, w, a, .22 if p > 1 else .18)), None)
        if a: LOTS.append((a, u, v, w))
        elif p > .7: stack += [(u + i * p / 4, v + j * p / 4, p / 2) for i in (-1, 1) for j in (-1, 1)]
print("LOTS", len([l for l in LOTS if l[3] > 1.5]), len(LOTS), flush=True)

# where the 100-window pair stands: the roomiest spot of its area
PW, PD, PH, GAP = 1.9, .75, 2.8, .5          # tower width, depth, height, gap between the two
SITE = {}
for a in sorted({s["focus"][0] for s in STEPS if s["kind"] == "pair"}):   # sorted: every run must build the same ward
    w, d = 2 * PW + GAP + .6, PD + .9; ring = max(RINGS[a], key=area_of); best = None
    bx, by = [p[0] for p in ring], [p[1] for p in ring]
    for i in range(60):
        for j in range(60):
            p = (min(bx) + (max(bx) - min(bx)) * i / 59, min(by) + (max(by) - min(by)) * j / 59)
            if not inside(p, ring): continue
            m = min((edge_dist(q, ring) if inside(q, ring) else -edge_dist(q, ring)) for q in [(p[0] + sx * w / 2, p[1] + sy * d / 2) for sx in (-1, 0, 1) for sy in (-1, 1)])
            if m < -.06: score = m * 100
            else: score = min(m, .15) * 4 - sum(l[3] ** 2 for l in LOTS if l[0] == a and abs(l[1] - p[0]) < (w + l[3]) / 2 and abs(l[2] - p[1]) < (d + l[3]) / 2) - .12 * math.dist(p, CENTRE[a])
            if best is None or score > best[0]: best = (score, p)
    SITE[a] = best[1]; print("SITE", a, [round(t, 2) for t in best[1]], "score", round(best[0], 2), flush=True)
def on_site(a, x, y, w):
    if a not in SITE: return False
    q = SITE[a]; return abs(x - q[0]) < (2 * PW + GAP + .6 + w) / 2 and abs(y - q[1]) < (PD + .9 + w) / 2

# ------------------------------------------------------------------ build
def windows(W, x, y, z, w, d, h, fh=.17, ww=.085, gap=.06):
    for r in range(max(1, int((h - .12) / fh))):
        zz = z + .1 + r * fh
        for s, (span, axis) in enumerate(((w, 0), (w, 0), (d, 1), (d, 1))):
            n = max(1, int((span - .08) / (ww + gap))); st = -(n - 1) / 2 * (ww + gap); sg = 1 if s % 2 else -1
            for c in range(n):
                p = st + c * (ww + gap)
                if axis == 0: W.box(x + p, y + sg * d / 2, zz, ww, .016, .095)
                else: W.box(x + sg * w / 2, y + p, zz, .016, ww, .095)
def tree_mesh(k):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); o = bpy.context.object; me = o.data; off = Vector((k * 7, 3, 1))
    for v in me.vertices: v.co *= 1 + noise.noise(v.co * 2.1 + off) * .32 + noise.noise(v.co * 6 + off) * .13
    for v in me.vertices: v.co.z += 1.45
    vs, fs = [tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o); g = Geo(); g.v, g.f = vs, fs; n = len(fs); g.box(0, 0, 0, .18, .18, .9)
    m = bpy.data.meshes.new("tree%d" % k); m.from_pydata(g.v, [], g.f); m.update(); m.materials.append(M["leaf" if k % 2 else "leaf2"]); m.materials.append(M["trunk"])
    for i, p in enumerate(m.polygons): p.use_smooth = i < n; p.material_index = 0 if i < n else 1
    return m
LEAFS = [tree_mesh(k) for k in range(4)]
TREES = []                  # dict(o, r, tall, area, extra)
FOOT = {a: [] for a in AREAS}
def tree(a, par, x, y, z, r, extra=False):
    o = bpy.data.objects.new("tree", random.choice(LEAFS)); sc.collection.objects.link(o); o.parent = par; o.location = (x, y, z); o.rotation_euler = (0, 0, R() * 6); o.color = (0, 0, 0, 0)
    TREES.append(dict(o=o, r=r, tall=1 + R() * .35, area=a, extra=extra)); return o

root = empty("ward"); NODE = {}
for a in AREAS:
    N = NODE[a] = dict(top=empty(a, root)); N["low"], N["high"], N["site"], N["fill"] = (empty(f"{a} {g}", N["top"]) for g in ("low", "high", "site", "fill"))
    slab, road = Geo(), Geo()
    for r in RINGS[a]: slab.plate(offset(r, .025), -.62, -.12, .06)
    for r in ROADS[a]: road.plate(r, -.14, 0, .02)
    slab.make(a + " slab", "slab", N["top"], smooth=38); road.make(a + " road", "road", N["top"], smooth=38)
    G = {(g, m): Geo() for g in ("low", "high", "site", "fill") for m in ("white", "pale", "blue", "navy", "brick", "win", "bits", "r_navy", "r_blue", "r_brick")}; ground = Geo(); grass = Geo()
    big = [l for l in LOTS if l[0] == a and l[3] > 1.5]; kinds = (["house", "mid", "house", "park", "tower", "house", "mid"] * 9)[:len(big)]; random.shuffle(kinds)
    if len(big) < 3: kinds = ["mid", "house"][:len(big)]
    if a in SITE:
        v = lambda l: ((l[1] - SITE[a][0]) - (l[2] - SITE[a][1])) * .707
        kinds = [k if v(l) < 0 or on_site(a, *l[1:]) else {"tower": "house", "mid": "house"}.get(k, k) for l, k in zip(big, kinds)]
    sground = Geo(); sgrass = Geo(); fground = Geo(); fgrass = Geo()
    def add(g, m, x, y, z, w, d, h): G[g, m].box(x, y, z, w, d, h); FOOT[a].append((x, y, w, d))
    for (_, x, y, w), kd in zip(big, kinds):
        z = .05; s = on_site(a, x, y, w); g = "site" if s else "high"; lo = "site" if s else "low"
        if kd == "park":
            (sgrass if s else grass).box(x, y, 0, L, L, .06)
            for t in range(13): tree(a, N[lo], x + (R() - .5) * 1.55, y + (R() - .5) * 1.55, .06, .15 + R() * .13)
            continue
        (sground if s else ground).box(x, y, 0, L, L, .05)
        if kd == "tower":
            c = random.choice(["white", "pale", "navy"]); add(g, "white", x, y, z, 1.25, 1.0, .24); windows(G[g, "win"], x, y, z, 1.25, 1.0, .24); h = 1.7 + R() * .8
            add(g, c, x - .12, y, z + .24, .72, .6, h); windows(G[g, "win"], x - .12, y, z + .24, .72, .6, h); G[g, "bits"].box(x - .2, y + .05, z + .24 + h, .26, .22, .12); G[g, "bits"].box(x + .08, y - .1, z + .24 + h, .12, .12, .07)
            for t in range(4): tree(a, N[lo], x + (.75 if t % 2 else -.78), y - .6 + t * .4, z, .11 + R() * .05)
        elif kd == "mid":
            cs = random.sample(["white", "blue", "brick", "pale"], 3)
            for q, (dx, dy, bw, d) in enumerate(((-.42, -.38, .78, .66), (.45, -.3, .6, .86), (-.1, .5, 1.3, .5))):
                h = .45 + R() * .75; add(g, cs[q], x + dx, y + dy, z, bw, d, h); windows(G[g, "win"], x + dx, y + dy, z, bw, d, h); G[g, "bits"].box(x + dx + .1, y + dy, z + h, .17, .14, .08)
            for t in range(2): tree(a, N[lo], x + .8, y + .45 + t * .3, z, .11)
        else:
            for i in (-1, 0, 1):
                for j in (-1, 1):
                    hx, hy, h = x + i * .6, y + j * .48, .22 + R() * .05; add(lo, random.choice(["white", "white", "pale"]), hx, hy, z, .4, .5, h); windows(G[lo, "win"], hx, hy, z, .4, .5, .27)
                    G[lo, "r_" + random.choice(["navy", "blue", "brick"])].gable(hx, hy, z + h, .48, .58, .2)
            for t in range(5): tree(a, N[lo], x - .82 + t * .41, y + (R() - .5) * .16, z, .085 + R() * .05)
    small = [(l, "site" if on_site(a, *l[1:]) else "low") for l in LOTS if l[0] == a and l[3] < 1.5]; fill = [l for l in LOTS if l[0] == a and on_site(a, *l[1:])]
    while fill:             # what is left of a cleared lot next to the pair gets smaller lots, shown only with the pair
        _, x, y, w = fill.pop(); p = w * P / L / 2
        for i in (-1, 1):
            for j in (-1, 1):
                l = (a, x + i * p / 2, y + j * p / 2, w / 2)
                if not on_site(a, l[1], l[2], w / 2 - .5): small.append((l, "fill"))
                elif p > .7: fill.append(l)
    for (_, x, y, w), lo in small:
        z = .05; s = lo == "site"; ground_, grass_ = {"site": (sground, sgrass), "low": (ground, grass), "fill": (fground, fgrass)}[lo]
        if w > .8 and R() < .72:
            ground_.box(x, y, 0, w, w, .05)
            for i in (-1, 1):
                hx, hy, h = x + i * .235, y - .05, .22 + R() * .05; add(lo, random.choice(["white", "white", "pale"]), hx, hy, z, .36, .5, h); windows(G[lo, "win"], hx, hy, z, .36, .5, .27); G[lo, "r_" + random.choice(["navy", "blue", "brick"])].gable(hx, hy, z + h, .43, .58, .19)
            tree(a, N[lo], x + (R() - .5) * .6, y + .37, z, .08 + R() * .03)
        else:
            grass_.box(x, y, 0, w, w, .055)
            for t in range(4 if w > .8 else 1): tree(a, N[lo], x + (R() - .5) * w * .6, y + (R() - .5) * w * .6, .055, (.12 if w > .8 else .1) + R() * .06)
    # more trees that only appear when the tree step grows
    if a in GREEN:
        for _, x, y, w in [l for l in LOTS if l[0] == a]:
            for t in range(9 if w > 1.5 else 3 if w > .8 else 1):
                e = w / 2 + .02; u = (R() - .5) * w; px, py = random.choice([(x + u, y - e), (x + u, y + e), (x - e, y + u), (x + e, y + u)])
                if clear((px, py), a) > .2: tree(a, N["low"], px, py, .02, .1 + R() * .07, True)
    lanes = Geo(); have = {(round(x, 2), round(y, 2)) for b, x, y, w in LOTS if b == a and w > 1.5}
    for x, y in sorted(have):
        for dx, dy in ((P, 0), (0, P)):
            if (round(x + dx, 2), round(y + dy, 2)) in have:
                for k in range(-2, 3): lanes.box(x + dx / 2 + (k * .34 if dy else 0), y + dy / 2 + (k * .34 if dx else 0), 0, .022 if dx else .16, .022 if dy else .16, .004)
    if lanes.v: lanes.make(a + " lanes", "line", N["top"])
    if ground.v: ground.make(a + " lots", "lot", N["top"], .02)
    if grass.v: grass.make(a + " grass", "grass", N["top"], .02)
    if sground.v: sground.make(a + " site lots", "lot", N["site"], .02)
    if sgrass.v: sgrass.make(a + " site grass", "grass", N["site"], .02)
    if fground.v: fground.make(a + " fill lots", "lot", N["fill"], .02)
    if fgrass.v: fgrass.make(a + " fill grass", "grass", N["fill"], .02)
    for (g, m), geo in G.items():
        if geo.v: geo.make(f"{a} {g} {m}", "pale" if m == "bits" else m.replace("r_", ""), N[g], 0 if m == "win" else .012 if m.startswith("r_") else .016)

# the pair: ten floors of ten windows each, all dark. The page lights them from the data.
PAIR = {}; WINS = {}
for a, (x, y) in SITE.items():
    e = empty(a + " pair", NODE[a]["top"]); e.location = (x, y, 0); PAIR[a] = e; lit = []; WINS[a] = []
    g = Geo(); g.box(0, 0, .0, 2 * PW + GAP + .5, PD + .85, .06); g.make("pair lot", "lot", e, .02)
    for s in (-1, 1):
        tx = s * (PW + GAP) / 2; g = Geo(); g.box(tx, 0, .06, PW + .22, PD + .26, .14); g.make("podium", "pale", e, .02); g = Geo(); g.box(tx, 0, .2, PW, PD, PH); g.make("tower", "white", e, .03)
        g = Geo(); g.box(tx - .3, .05, .2 + PH, .55, .4, .16); g.box(tx + .5, -.05, .2 + PH, .22, .22, .1); g.make("roof", "pale", e, .012); g = Geo(); W = []
        for i in range(100):
            wx, wz = tx + (i % 10 - 4.5) * .176, .38 + (i // 10) * .253; g.box(wx, -PD / 2, wz, .122, .03, .17); W.append((wx, -PD / 2 - .015, wz, .122, .17))
        o = g.make("pair windows", "win", e); lit.append(o); WINS[a].append(W)
    NODE[a]["pairwin"] = lit
    for t in range(7): tree(a, e, -2.15 + t * .72, -PD / 2 - .31 + (R() - .5) * .06, .06, .09 + R() * .03)

# "ahead and behind": the same ward, cut in three per area by its share of results. The cut runs between the lots, so no house is cut.
# Which end rises is only a matter of view (behind sits at the front, where it can be seen). It says nothing about where in the area.
STEP, DROP, LV = 1.0, 1.9, -.12      # how far a piece moves, how far the floor drops away, height of the slab's edge
MOVES = dict(good=STEP, flat=0, bad=-STEP); PIECE = {a: {} for a in AREAS}; VIEW = Vector((1, -1)).normalized()
def cut(a):
    lo, h, D = field(RINGS[a], 1.0, .03); Y, X = np.indices(D.shape); X, Y = lo[0] + X * h, lo[1] + Y * h; lots = [l[1:] for l in LOTS if l[0] == a]
    box = np.stack([np.maximum(abs(X - x), abs(Y - y)) - w / 2 for x, y, w in lots]); near = box.argmin(0); size = np.bincount(near[D > 0], minlength=len(lots)); all_ = size.sum(); kind = ["flat"] * len(lots)
    span = [max(p[i] for r in RINGS[a] for p in r) - min(p[i] for r in RINGS[a] for p in r) for i in (0, 1)]; F = [x if span[0] > span[1] else -y for x, y, w in lots]; side = [y if span[0] > span[1] else x for x, y, w in lots]
    touch = lambda i, j: max(abs(lots[i][0] - lots[j][0]), abs(lots[i][1] - lots[j][1])) - (lots[i][2] + lots[j][2]) / 2 < .62
    for k, sg in (("good", 1), ("bad", -1)):
        want = all_ * COUNT[a][k] / sum(COUNT[a].values()); best = None
        orders = [sorted(range(len(lots)), key=lambda i: (round(sg * F[i] / row), turn * side[i])) for row in (.6, .3, 1.2) for turn in (1, -1)]
        if k == "bad": orders += [sorted(range(len(lots)), key=lambda i: math.dist(lots[i][:2], lots[st][:2])) for st in sorted(range(len(lots)), key=lambda i: lots[i][1] - lots[i][0])[:6]]
        for order in orders:             # several ways to fill up from the end; the one closest to the true share, with the shortest cut, wins
            got, mine = 0, []
            for i in order:
                if kind[i] == "flat" and (not mine or any(touch(i, j) for j in mine)) and abs(got + size[i] - want) < abs(got - want): got += size[i]; mine.append(i)
            for i in range(len(lots)):       # a small level lot shut in by lots that move goes with them
                if kind[i] == "flat" and i not in mine and mine and size[i] < .06 * all_ and all(j in mine for j in range(len(lots)) if j != i and touch(i, j)): mine.append(i); got += size[i]
            edge = sum(min(lots[i][2], lots[j][2]) for i in mine for j in range(len(lots)) if j not in mine and touch(i, j)); cost = abs(got - want) / all_ + .02 * edge - .03 * sum(lots[i][0] - lots[i][1] for i in mine) / max(1, len(mine)) * (k == "bad")      # what sinks should face the camera
            if best is None or cost < best[0]: best = (cost, got, mine)
        got = best[1]
        for i in best[2]: kind[i] = k
        print("CUT", a, k, "wanted", round(want / all_, 3), "got", round(got / all_, 3), flush=True)
    out, taken = {}, np.full(D.shape, -9.0)
    for k in ("good", "bad"):       # thread-thin ends along the creeks stay level with the rest
        me, other = [i for i, q in enumerate(kind) if q == k], [i for i, q in enumerate(kind) if q != k]
        if not me: continue
        m = (box[other].min(0) - box[me].min(0)) / 2; q = contour(field(contour((lo, h, np.minimum(D + .025, m)), .22, .015, .04), 1.0, .03), -.22, .015, .3); f = field(q, on=(X, Y))[2]; taken = np.maximum(taken, f)
        out[k] = (q, contour((lo, h, np.minimum(D - .16, f)), 0, .015, .04))
    out["flat"] = (contour(field(contour((lo, h, np.minimum(D + .025, -taken)), .06, .008, .04), 1.0, .03), -.06, .015, .04), contour((lo, h, np.minimum(D - .16, -taken)), 0, .015, .04))
    for k, sh in out.items():
        for R_ in sh:
            for i, p in enumerate(R_):
                if any(inside(p[0], q) for j, q in enumerate(R_) if j != i): print("HOLE", a, k, [round(v, 2) for v in p[0]], round(area_of(p), 2), flush=True)
    return lots, kind, out
def facing(p, i):           # does this stretch of the outline show its inside face to the camera?
    n = len(p); v = lambda t: Vector((p[(t + 1) % n][0] - p[t][0], p[(t + 1) % n][1] - p[t][1])); e = v(i)
    if e.length < .6:
        for sg in (1, -1):
            d, t = 0, i
            while d < .6: t = (t + sg) % n; f = v(t); d += f.length; e = e + f
    return Vector((-e.y, e.x)).dot(VIEW) > 0
for a in AREAS:
    lots, kind, shape = cut(a); skip = {t["o"] for t in TREES if t["extra"]}
    def whose(x, y): return kind[min(range(len(lots)), key=lambda i: max(abs(x - lots[i][0]), abs(y - lots[i][1])) - lots[i][2] / 2)]
    for k, (outer, inner) in shape.items():
        q = PIECE[a][k] = dict(e=empty(f"{a} {k}", root)); slab, road, col = Geo(), Geo(), Geo()
        for r in outer: slab.plate(r, -.62, LV, .03); col.plate(r, 0, 1, .001)
        for r in inner: road.plate(r, -.14, 0, .012)
        slab.make(f"{a} {k} slab", "slab", q["e"], smooth=38); road.make(f"{a} {k} road", "road", q["e"], smooth=38); q["col"] = col.make(f"{a} {k} plinth", "plinth", None, smooth=38)
        if k == "good": g = Geo(); [g.plate(r, 0, 1, .02) for r in outer]; q["rise"] = g.make(f"{a} rise", "layer", None, smooth=38)
        if k == "bad":
            wall, cap = Geo(), Geo()
            for r in outer:
                for i in [i for i in range(len(r)) if facing(r, i)]:
                    j = (i + 1) % len(r)
                    for G_, A_, B_, H_ in ((wall, offset(r, .015), offset(r, -.11), 1), (cap, offset(r, .05), offset(r, -.13), .08)):
                        b = len(G_.v); G_.v += [(*A_[i], 0), (*A_[j], 0), (*B_[j], 0), (*B_[i], 0), (*A_[i], H_), (*A_[j], H_), (*B_[j], H_), (*B_[i], H_)]; G_.f += [tuple(b + t for t in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
            q["wall"], q["cap"] = wall.make(f"{a} wall", "red"), cap.make(f"{a} edge", "pearl")
    for o in [c for g in [NODE[a]["top"], NODE[a]["low"], NODE[a]["high"], NODE[a]["site"]] for c in g.children if c.type == "MESH"]:
        if o.name in (a + " slab", a + " road") or o in skip: continue
        if o.name.startswith("tree"): c = o.copy(); sc.collection.objects.link(c); c.parent = PIECE[a][whose(*o.location[:2])]["e"]; t = next(t for t in TREES if t["o"] is o or t["o"] == o); c.scale = (t["r"], t["r"], t["r"] * t["tall"]); continue
        V_ = [tuple(v.co) for v in o.data.vertices]; by = {}
        for f in o.data.polygons: by.setdefault(whose(f.center.x, f.center.y), []).append(f)
        for k, fs in by.items():
            ids = sorted({i for f in fs for i in f.vertices}); at = {i: n for n, i in enumerate(ids)}; me = bpy.data.meshes.new(o.name + " " + k); me.from_pydata([V_[i] for i in ids], [], [tuple(at[i] for i in f.vertices) for f in fs]); me.materials.append(o.data.materials[0])
            for n, f in zip(me.polygons, fs): n.use_smooth = f.use_smooth
            c = o.copy(); c.data = me; sc.collection.objects.link(c); c.parent = PIECE[a][k]["e"]
def show_pieces(a, o, up, low):      # up: how far apart the pieces are, low: how far the floor has dropped. True while they stand in for the whole area
    on = low > .002 or up > .002; o = o + Vector((0, 0, -.003 * AREAS.index(a)))      # never two surfaces at exactly one height while areas slide past each other
    for k, q in PIECE[a].items():
        z = MOVES[k] * up; q["e"].location = o + Vector((0, 0, z if on else -900)); fz = -.63 - DROP * low; q["col"].location = o + Vector((0, 0, fz)); q["col"].scale.z = max(.001, min(z, 0) - .6 - fz); q["col"].hide_render = q["col"].hide_viewport = low < .01
        if k == "good": q["rise"].location = o + Vector((0, 0, -.6)); q["rise"].scale.z = max(z, .001); q["rise"].hide_render = q["rise"].hide_viewport = z < .02
        if k == "bad":
            q["wall"].location = o + Vector((0, 0, LV + z)); q["wall"].scale.z = max(-z, .001); q["cap"].location = o + Vector((0, 0, LV))
            for w_ in (q["wall"], q["cap"]): w_.hide_render = w_.hide_viewport = z > -.02
    return on

# "how we compare": every area the matching looks through, as a small block around the ward. Blocks go round by ward number, so
# this is not a map. Towers against houses on a block follow its share of homes in high-rises; the rest is a toy layout.
SEVEN = ["seniors", "renters", "built_pre1981", "highrise", "low_income", "recent_immigrants", "no_official_lang"]
POOL = [r for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "reports", "phase1", "cell_profiles.csv"), encoding="utf-8")) if int(float(r["ward_num"])) != 24 and float(r["pop"] or 0) >= 5000 and all(r[f] for f in SEVEN)]
TEN = load("context.json")["twins"][MATCH]
PARTS = {}                  # each postal area shows the ten matches of its largest part: the numbers match parts, then blend them
for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "reports", "phase1b", "w24_parts.csv"), encoding="utf-8")):
    a = r["cell"][3:]; best = PARTS.get(a); PARTS[a] = dict(part=r["nbhd"], pop=float(r["pop"]), ten=r["part_twins"].split("; "), parts=(best or dict(parts=0))["parts"] + 1) if not best or float(r["pop"]) > best["pop"] else dict(best, parts=best["parts"] + 1)
assert set(PARTS[MATCH]["ten"]) == set(TEN); HITS = {t for v in PARTS.values() for t in v["ten"]}; CLIP = 14
CP, CL = 4.0, 3.3; Q = random.Random(7); CITY = []
spots = [((i - 5.5) * CP, (j - 5.5) * CP) for i in range(12) for j in range(13) if not (3 <= i <= 8 and 3 <= j <= 8)]
spots.sort(key=lambda q: (-math.atan2(q[1], q[0]) - math.radians(100)) % (2 * math.pi)); POOL.sort(key=lambda r: (int(float(r["ward_num"])), r["fsa"]))
assert len(spots) == len(POOL) and all(t in {r["cell"] for r in POOL} for t in TEN), (len(spots), len(POOL)); print("CITY", len(POOL), TEN, flush=True)
city = empty("city")
for (x, y), r in zip(spots, POOL):
    e = empty(r["cell"], city); hit = r["cell"] in HITS; G = {m: Geo() for m in ("slab", "lot", "grass", "white", "pale", "blue", "navy", "brick", "win")}; h = CL / 2
    G["slab"].box(0, 0, -.62, CL, CL, .56); lots = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]; Q.shuffle(lots); n = round(len(lots) * float(r["highrise"])); G["grass"].box(0, 0, -.06, .98, .98, .06); ob = []
    for k, (i, j) in enumerate(lots):
        u, v = i * 1.06, j * 1.06; G["lot"].box(u, v, -.06, .98, .98, .05)
        if k < n: t = Q.uniform(.95, 1.75); G[Q.choice(["white", "pale", "navy", "blue"])].box(u, v, -.01, .56, .5, t); windows(G["win"], u, v, -.01, .56, .5, t, .2, .09, .07); G["pale"].box(u, v, t - .01, .2, .18, .1)
        else:
            for a_ in (-1, 1):
                for b_ in (-1, 1): t = Q.uniform(.2, .27); G["white"].box(u + a_ * .24, v + b_ * .24, -.01, .32, .34, t); G[Q.choice(["navy", "blue", "brick"])].gable(u + a_ * .24, v + b_ * .24, t - .01, .38, .4, .16)
    for m, g in G.items():
        if g.v: ob.append(g.make(f"{r['cell']} {m}", m, e, 0 if m == "win" else .05 if m == "slab" else .012, 2))
    for k in range(4):
        o = bpy.data.objects.new("tree", LEAFS[Q.randrange(4)]); sc.collection.objects.link(o); o.parent = e; o.color = (0, 0, 0, 0); t = Q.uniform(.1, .15); o.location = ((-1, 1)[k % 2] * .34, (-1, 1)[k // 2] * .34, 0); o.scale = (t, t, t * 1.2); ob.append(o)
    base = None
    if hit: g = Geo(); g.box(0, 0, 0, CL + .16, CL + .16, 1); base = g.make(r["cell"] + " base", "layer", empty(r["cell"] + " under", city)); base.parent.location = (x, y, -.62)
    CITY.append(dict(e=e, at=(x, y), ob=ob, base=base, id=r["cell"], fsa=r["fsa"], far=math.hypot(x, y) / 34))
RISE = .95                  # how far M1H and its matches lift
def ball(rad, name):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, segments=48, ring_count=24); o = bpy.context.object; o.name = name; o.data.materials.append(M["lime"]); o.color = (0, 0, 0, 0)
    for q in o.data.polygons: q.use_smooth = True
    return o
HUBS = {a: Vector((*LABEL[a], 3.3)) for a in AREAS}; HUB = HUBS[MATCH]; hub = ball(.5, "hub"); hub.location = HUB
bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=1, vertices=24); stem = bpy.context.object; stem.data.materials.append(M["steel"]); stem.name = "hub stem"
MBS = {}
for a in AREAS: g = Geo(); [g.plate(offset(r, .025), 0, 1, .05) for r in RINGS[a]]; MBS[a] = g.make("match base " + a, "layer", None, smooth=38)
SETS = {a: [] for a in AREAS}; ARCS = SETS[MATCH]; MBASE = MBS[MATCH]
for area, c_ in [(a, c) for a in AREAS for c in sorted((c for c in CITY if c["id"] in PARTS[a]["ten"]), key=lambda c: spots.index(c["at"]))]:
    a, b = HUBS[area], Vector((*c_["at"], RISE + .75)); d = (b - a).length; pts = [a.lerp(b, t / 48) + Vector((0, 0, (.2 * d + 1.2) * 4 * (t / 48) * (1 - t / 48))) for t in range(49)]
    cu = bpy.data.curves.new("line", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .13; cu.bevel_resolution = 5; cu.use_fill_caps = True; sp_ = cu.splines.new("POLY"); sp_.points.add(48); cu.materials.append(M["lime"])
    for q, w_ in zip(sp_.points, pts): q.co = (*w_, 1)
    o = bpy.data.objects.new("line", cu); sc.collection.objects.link(o); end = ball(.34, "end"); end.location = b; SETS[area].append(dict(c=c_, o=o, pts=pts, end=end))
for i, a in enumerate(ARCS): a["c"]["arc"] = i
def show_city(A, B, t):     # out: blocks come up, the rest fade, lines travel one after another. back: lines go home, blocks sink
    if B["kind"] == "match": up, fade, start = lambda c: smooth((t - c["far"] * .18) / .3), smooth((t - .4) / .25), smooth((t - .3) / .15); line = lambda i: smooth((t - .42 - i * .027) / .3)
    elif A["kind"] == "match": up, fade, start = lambda c: 1 - smooth((t - .22 - (1 - c["far"]) * .15) / .3), 1 - smooth((t - .3) / .3), 1 - smooth((t - .2) / .15); line = lambda i: 1 - smooth(t / .3)
    else: up = line = lambda i: 0; fade = start = 0
    for c in CITY:
        u = up(c); own = "arc" in c; n = line(c["arc"]) if own else 0; z = smooth((n - .8) / .2) * RISE; e = c["e"]; e.scale = (max(u, .001),) * 3; e.location = (*c["at"], z - .62 * (1 - u)); off = u < .01
        for o in c["ob"]: o.hide_render = o.hide_viewport = off; o.color = (0 if own else .85 * fade, 0, 0, 0)
        if c["base"]: c["base"].scale.z = max(z, .001); c["base"].hide_render = c["base"].hide_viewport = z < .01 or off
    for i, a in enumerate(ARCS):
        n = line(i); a["o"].data.bevel_factor_end = n; a["o"].hide_render = a["o"].hide_viewport = n < .004; k = smooth((n - .85) / .15); a["end"].scale = (max(k, .001),) * 3; a["end"].hide_render = a["end"].hide_viewport = k < .01
    for a in AREAS:
        if a != MATCH:
            MBS[a].hide_render = MBS[a].hide_viewport = True
            for q in SETS[a]:
                for o in (q["o"], q["end"]): o.hide_render = o.hide_viewport = True
    hub.scale = (max(start, .001),) * 3; h_ = HUB.z * start; stem.scale.z = max(h_, .001); stem.location = (HUB.x, HUB.y, h_ / 2); hub.location = (HUB.x, HUB.y, h_)
    for o in (hub, stem): o.hide_render = o.hide_viewport = start < .01
    MBASE.hide_render = MBASE.hide_viewport = start < .01; return start * RISE

def apply_clip(area, u):    # the same resting view, with one postal area finding its ten: 0 nothing chosen, 1 all lines home
    apply(1); on = smooth(u / .25); ten = {q["c"]["id"]: i for i, q in enumerate(SETS[area])}; line = lambda i: smooth((u - .12 - i * .03) / .5)
    for c in CITY:
        n = line(ten[c["id"]]) if c["id"] in ten else 0; z = smooth((n - .8) / .2) * RISE; c["e"].location.z = z; dim = .85 * (1 - smooth((n - .55) / .3))
        for o in c["ob"]: o.color = (dim, 0, 0, 0)
        if c["base"]: c["base"].scale.z = max(z, .001); c["base"].hide_render = c["base"].hide_viewport = z < .01
    for a in AREAS:
        N = NODE[a]; me = on if a == area else 0; N["high"].scale.z = 1 - .72 * (1 - me); N["top"].location.z = me * RISE; MBS[a].location = (0, 0, -.62); MBS[a].scale.z = max(me * RISE, .001); MBS[a].hide_render = MBS[a].hide_viewport = me < .01
        for ob in N["all"]: ob.color = (1 - me, 0, 0, ob.color[3])
        for i, q in enumerate(SETS[a]):
            n = line(i) if a == area else 0; k = smooth((n - .85) / .15); q["o"].data.bevel_factor_end = n; q["o"].hide_render = q["o"].hide_viewport = n < .004; q["end"].scale = (max(k, .001),) * 3; q["end"].hide_render = q["end"].hide_viewport = k < .01
    H = HUBS[area]; hub.scale = (max(on, .001),) * 3; hub.location = (H.x, H.y, H.z * on); stem.scale.z = max(H.z * on, .001); stem.location = (H.x, H.y, H.z * on / 2)
    for o in (hub, stem): o.hide_render = o.hide_viewport = on < .01
    bpy.context.view_layer.update()

# floor that only catches shadow, original light rig scaled with the model, original camera angle
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.63)); floor = bpy.context.object; floor.is_shadow_catcher = True; floor.data.materials.append(M["white"]); floor.name = "floor"; floor.color = (0, 0, 0, 0)
K = WIDTH / 11.5
LIGHTS = []
def light(loc, size, e, col):
    l = bpy.data.lights.new("key", "AREA"); l.size = size * K; l.energy = e * K * K; l.color = col; o = bpy.data.objects.new("light", l); sc.collection.objects.link(o); o.location = Vector(loc) * K; o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); LIGHTS.append((o, Vector(loc) * K, size * K, e * K * K))
light((-11, -3, 13), 4.5, 2600, (1, .95, .88)); light((9, -10, 9), 9, 500, (.86, .93, 1)); light((4, 12, 8), 6, 700, (.9, .95, 1))
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
for n in w.node_tree.nodes:
    if n.type == "BACKGROUND": n.inputs[0].default_value = (.82, .88, .95, 1); n.inputs[1].default_value = .38
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 66; cd.clip_end = 500
DIR = Vector((17.5, -17.5, 15.95)).normalized(); cam.rotation_euler = (-DIR).to_track_quat("-Z", "Y").to_euler(); ROT = cam.rotation_euler.to_matrix()
RIGHT, UP, FWD = ROT @ Vector((1, 0, 0)), ROT @ Vector((0, 1, 0)), -DIR; ASP = RES[0] / RES[1]
def project(p, tgt, dist):  # to frame coordinates, 0..1 from the top left, plus a size factor
    v = Vector(p) - (tgt + DIR * dist); z = v.dot(FWD); f = cd.lens / 36; return (.5 + v.dot(RIGHT) / z * f, .5 - v.dot(UP) / z * f * ASP, f / z)
def frame_on(pts, fill):
    tgt, dist = Vector((0, 0, 0)), 60.0
    for _ in range(60):
        q = [project(p, tgt, dist) for p in pts]; x0, x1, y0, y1 = min(a[0] for a in q), max(a[0] for a in q), min(a[1] for a in q), max(a[1] for a in q)
        tgt = tgt + RIGHT * ((x0 + x1) / 2 - .5) * dist * 36 / cd.lens - UP * ((y0 + y1) / 2 - .5) * dist * 36 / cd.lens / ASP; dist *= max((x1 - x0), (y1 - y0)) / fill
    return tgt, dist

# ------------------------------------------------------------------ state: where everything is at scroll position s (0 .. steps-1)
def smooth(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
SPLIT = {"intro": 0, "match": 0, "gaps": 1, "pair": .3, "pins": .3, "good": 0}
TAG = {"M1H": (-0.077, 0.207), "M1J": (-0.042, 0.222), "M1M": (0.004, 0.199)}     # step 3 labels moved, in shares of the picture, onto the plain front of the block so they never cover a part that moved
PUSH = {"M1E": (-.6, 2.1), "M1H": (.45, 0), "M1J": (.3, -.15), "M1M": (.45, -.6)}     # opens a clear gap all the way around each area; M1E wraps around M1G, so it has to move furthest
def shift(a, k): c = Vector((*CENTRE[a], 0)); return c * .13 * k + Vector((*PUSH.get(a, (0, 0)), 0)) * max(0, (k - .3) / .7)
def hold_points(st):
    pts = []; sp = SPLIT[st["kind"]]
    if st["kind"] == "match": return [Vector((x + i * CL / 2, y + j * CL / 2, z)) for x, y in spots for i in (-1, 1) for j in (-1, 1) for z in (-.6, 1.6)] + [p for a in ARCS for p in a["pts"]]
    if st["kind"] == "pair":
        a = st["focus"][0]; x, y = SITE[a]; o = shift(a, sp); return [o + Vector((x + i * (PW + GAP / 2 + .2), y + j * (PD / 2 + .2), z)) for i in (-1, 1) for j in (-1, 1) for z in (0, PH + .5)]
    for a in st.get("focus") or AREAS:
        lo_, hi_ = (-DROP - .6, STEP + .6) if st["kind"] == "gaps" else (-.6, .9)
        for r in RINGS[a]: pts += [shift(a, sp) + Vector((p[0], p[1], h)) for p in r for h in (lo_, hi_)]
    return pts
for st in STEPS: st["cam"] = frame_on(hold_points(st), {"pair": .5, "match": .88}.get(st["kind"], .84))
def apply(s):
    k = min(int(s), len(STEPS) - 2); t = s - k; A, B = STEPS[k], STEPS[k + 1]
    def mix(fn, a=0, b=1): return fn(A) + (fn(B) - fn(A)) * smooth((t - a) / (b - a))
    def onoff(fn, out=(0, .42), inn=(.5, 1)):       # leave early, arrive late, so two scenes never overlap
        u, v = fn(A), fn(B); return u if u == v == 1 else max(u * (1 - smooth((t - out[0]) / (out[1] - out[0]))), v * smooth((t - inn[0]) / (inn[1] - inn[0])))
    e = smooth(t); tgt = A["cam"][0].lerp(B["cam"][0], e); dist = math.exp(math.log(A["cam"][1]) * (1 - e) + math.log(B["cam"][1]) * e)
    cam.location = tgt + DIR * dist; cd.dof.use_dof = True; cd.dof.focus_distance = dist - 1.0; cd.dof.aperture_fstop = .2 * (62 / dist) ** 1.6
    held = show_city(A, B, t); wide = mix(lambda S_: 2.0 if S_["kind"] == "match" else 1.0)      # lights back off as the view opens, same strength at the ward
    for o, at, size, en in LIGHTS: o.location = at * wide; o.data.size = size * wide; o.data.energy = en * wide * wide
    for i, a in enumerate(sorted(AREAS, key=lambda a: CENTRE[a][0])):
        N = NODE[a]; q = i * .03; out, inn = A["kind"] == "gaps", B["kind"] == "gaps"; gap = lambda S_: float(S_["kind"] == "gaps"); split = mix(lambda S_: SPLIT[S_["kind"]], .2 if inn else 0, .85 if inn else .7)
        up = mix(gap, (.45 if inn else 0) + q, (.85 if inn else .36) + q); low = mix(gap, .3 if inn else .1, .65 if inn else .5); floor.location.z = -.63 - DROP * low; o = shift(a, split); own = held if a == MATCH else 0
        N["top"].location = Vector((0, 0, -900)) if show_pieces(a, o, up, low) else o + Vector((0, 0, own)); late = .5 if out else 0      # the whole areas are back before anything else changes
        if a == MATCH: MBASE.location = o + Vector((0, 0, -.62)); MBASE.scale.z = max(own, .001)
        dim = mix(lambda S_: float(bool(S_.get("focus")) and a not in S_["focus"]), max(.15, late), .85 + late * .2); subject = lambda S_: float(a in S_.get("focus", []) and S_["kind"] == "pair")
        pinned = lambda S_: float(S_["kind"] == "pins" and a in S_["focus"])
        N["high"].scale.z = max(.002, 1 - .72 * max(dim, mix(pinned)))
        if a in PAIR:
            h = onoff(subject); PAIR[a].scale = (1, 1, max(h, .001)); gone = mix(subject, max(.1, late), .55 + late * .6) if subject(B) > subject(A) else mix(subject, .4, .9)
            N["site"].scale.z = max(.001, 1 - gone)
            for ch in PAIR[a].children: ch.hide_render = ch.hide_viewport = h < .004
            N["fill"].scale.z = max(.001, gone)
            for ch in N["site"].children: ch.hide_render = ch.hide_viewport = gone > .995
            for ch in N["fill"].children: ch.hide_render = ch.hide_viewport = gone < .01
        for ob in N["all"]: ob.color = (dim, 0, 0, ob.color[3])
        grow = mix(lambda S_: float(a in S_.get("green", [])), .15, 1)
        for tr in N["trees"]:
            g = (smooth(grow * 1.3) if tr["extra"] else 1) * (1 + (.55 if tr["extra"] else .8 if tr["r"] < .15 else .3) * grow); r = tr["r"] * max(g, .0001); tr["o"].scale = (r, r, r * tr["tall"] * (1 + .25 * grow))
            if tr["extra"]: tr["o"].hide_render = tr["o"].hide_viewport = g < .01
    bpy.context.view_layer.update(); return tgt, dist
def below(o): return [c for ch in o.children for c in [ch, *below(ch)]]
for a in AREAS: NODE[a]["all"] = [o for o in below(NODE[a]["top"]) if o.type == "MESH"]; NODE[a]["trees"] = [t for t in TREES if t["area"] == a]

# ------------------------------------------------------------------ pin slots: evenly spread, never inside a building or behind one
def slots(k, a, want=140):
    tgt, dist = apply(k); eye = tgt + DIR * dist; o = shift(a, SPLIT["pins"]); dg = bpy.context.evaluated_depsgraph_get(); c = []
    for r in RINGS[a]:
        bx, by = [p[0] for p in r], [p[1] for p in r]; x = min(bx)
        while x < max(bx):
            y = min(by)
            while y < max(by):
                p = (x + (R() - .5) * .08, y + (R() - .5) * .08)
                if inside(p, r) and edge_dist(p, r) > .26 and not any(abs(p[0] - f[0]) < f[2] / 2 + .1 and abs(p[1] - f[1]) < f[3] / 2 + .1 for f in FOOT[a]):
                    q = o + Vector((*p, .07)); d = eye - q
                    if not sc.ray_cast(dg, q + d.normalized() * .02, d.normalized(), distance=d.length)[0]: c.append(p)
                y += .22
            x += .22
    first = min(c, key=lambda p: math.dist(p, CENTRE[a])); out = [first]; near = [math.dist(p, first) for p in c]
    while len(out) < min(want, len(c)):
        i = max(range(len(c)), key=lambda i: near[i]); out.append(c[i]); near = [min(n, math.dist(p, c[i])) for n, p in zip(near, c)]
    return [o + Vector((*p, .05)) for p in out]
def manifest():
    r4 = lambda v: [round(x, 4) for x in v]; J = dict(size=RES, hold=HOLD, between=opt.between, trail=TRAIL, count=COUNT, steps=[])
    for k, st in enumerate(STEPS):
        tgt, dist = apply(k); pr = lambda p: project(p, tgt, dist); q = [pr(p) for p in hold_points(st)]
        d = dict(kind=st["kind"], box=r4([min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)])); sp = SPLIT[st["kind"]]
        if st.get("focus"): d["focus"] = st["focus"]
        if st.get("green"): d["green"] = st["green"]
        if st["kind"] == "gaps": d["tags"] = {a: r4([p + n for p, n in zip(pr(shift(a, sp) + Vector((*LABEL[a], .5)))[:2], TAG.get(a, (0, 0)))]) for a in AREAS}
        if st["kind"] == "match":
            d["pool"] = len(POOL); d["clip"] = CLIP; d["sets"] = {a: dict(part=PARTS[a]["part"], parts=PARTS[a]["parts"], hub=r4(pr(HUBS[a] + Vector((0, 0, .6)))[:2]), ten=[dict(id=q["c"]["id"], fsa=q["c"]["fsa"], tag=r4(pr(q["pts"][-1] + Vector((0, 0, .5)))[:2]), line=[r4(pr(p)[:2]) for p in q["pts"][::3]]) for q in SETS[a]]) for a in AREAS}
        if st["kind"] == "pair":
            a = st["focus"][0]; o = shift(a, sp) + Vector((*SITE[a], 0)); d["tags"] = [r4(pr(o + Vector((s * (PW + GAP) / 2, 0, PH + .42)))[:2]) for s in (-1, 1)]; m = .012
            d["windows"] = [[r4([c for q in ((x - ww / 2 - m, z - m), (x + ww / 2 + m, z - m), (x + ww / 2 + m, z + h + m), (x - ww / 2 - m, z + h + m)) for c in pr(o + Vector((q[0], y, q[1])))[:2]]) for x, y, z, ww, h in W] for W in WINS[a]]
        if st["kind"] == "pins":
            d["pins"] = {a: [r4(pr(p)) for p in slots(k, a)] for a in st["focus"]}; d["scale"] = round(pr(tgt)[2], 5)
        J["steps"].append(d)
    return J

# ------------------------------------------------------------------ render
r = sc.render; r.engine = "CYCLES"; r.film_transparent = True; r.resolution_x, r.resolution_y = RES; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
c = sc.cycles; c.samples = opt.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 6
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .25
def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for d in p.devices: d.use = d.type == "METAL"
    c.device = "GPU"; r.use_persistent_data = True
def shot(path, s, scale=1.0, lit=False, clip=None):
    if opt.only and not re.search(opt.only, os.path.basename(path)): return
    if os.path.exists(path) and os.path.getsize(path) > 1000: return
    t = time.time(); apply_clip(clip, s) if clip else apply(s); r.resolution_percentage = round(opt.pct * scale)
    for N in NODE.values():
        for o in N.get("pairwin", []): o.color = (o.color[0], 0, 0, 1.0 if lit else 0.0)
    r.filepath = path + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(path + ".part.png", path); print("DONE", os.path.basename(path), round(time.time() - t, 1), flush=True)
def sprites(out):           # one pale pin, one red pin and one shadow, drawn by the page as many times as the data says
    k = next((i for i, s in enumerate(STEPS) if s["kind"] == "pins"), None)
    if k is None or all(os.path.exists(f"{out}/pin-{n}.png") for n in ("pearl", "behind", "shadow")): return
    tgt, dist = apply(k); keep = [(o, o.hide_render) for o in sc.objects]
    for o in sc.objects:
        if o.type == "MESH" and o is not floor: o.hide_render = True
    f = .72; at = Vector((tgt.x, tgt.y, 0)); floor.location.z = 0
    bpy.ops.mesh.primitive_cylinder_add(radius=.028 * f, depth=1.0 * f, vertices=32, location=at + Vector((0, 0, .5 * f))); stem = bpy.context.object; stem.data.materials.append(M["steel"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.27 * f, segments=64, ring_count=32, location=at + Vector((0, 0, 1.15 * f))); head = bpy.context.object; made = [stem, head]
    for o in made:
        for q in o.data.polygons: q.use_smooth = True
    x, y, z = project(at, tgt, dist); w, h = 3.6 * z, 2.6 * z * ASP; b = (x - w * .5, x + w * .5, y - h * .62, y + h * .38); r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0], b[1], 1 - b[3], 1 - b[2]; r.resolution_percentage = 300; cd.dof.use_dof = False
    for n in ("pearl", "behind", "shadow"):
        head.data.materials.clear(); head.data.materials.append(M["behind" if n == "shadow" else n]); floor.hide_render = n != "shadow"
        for o in made: o.visible_camera = n != "shadow"
        r.filepath = f"{out}/pin-{n}.png"; bpy.ops.render.render(write_still=True)
    json.dump(dict(box=[round((b[0] - x) / z, 4), round((b[2] - y) / z, 4), round((b[1] - x) / z, 4), round((b[3] - y) / z, 4)]), open(f"{out}/pin.json", "w")); r.use_border = r.use_crop_to_border = False; floor.location.z = -.63
    for o in made: bpy.data.objects.remove(o)
    for o, h in keep: o.hide_render = h

if opt.cmd == "save": apply(0); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt.blend))
else:
    os.makedirs(opt.out, exist_ok=True); json.dump(manifest(), open(f"{opt.out}/frame.json", "w"), separators=(",", ":")); n = len(STEPS)
    if opt.cmd in ("render", "stills"):
        gpu(); sprites(opt.out)
        for k in range(n):
            shot(f"{opt.out}/hold-{k}.png", k, 1 if opt.cmd == "stills" else HOLD)
            if STEPS[k]["kind"] == "pair": shot(f"{opt.out}/lit-{k}.png", k, 1 if opt.cmd == "stills" else HOLD, True)
    if opt.cmd == "render":     # coarse to fine, so a stopped run still covers the whole scroll
        todo = [(k, i) for k in range(n - 1) for i in range(1, opt.between + 1)]
        todo += [(k, i + .5) for k in range(n - 1) if STEPS[k + 1]["kind"] == "match" for i in range(opt.between + 1)]   # twice as many where the lines travel
        todo.sort(key=lambda q: (0 if q[1] % 4 == 0 else 1 if q[1] % 2 == 0 else 2, q))
        for k, i in todo: shot(f"{opt.out}/f-{k}-{int(i):02d}{'h' if i % 1 else ''}.png", k + i / (opt.between + 1))
    if opt.cmd in ("render", "clips"):   # the other postal areas finding their matches, seen from the same resting view
        gpu(); order = [MATCH] + [a for a in AREAS if a != MATCH]; shot(f"{opt.out}/m-none-00.png", 0, 1, clip=MATCH)
        for a in order[1:]: shot(f"{opt.out}/m-{a}-hold.png", 1, HOLD, clip=a)
        for i in sorted(range(1, CLIP), key=lambda i: i % 2):
            for a in order: shot(f"{opt.out}/m-{a}-{i:02d}.png", i / CLIP, clip=a)
print("ALLDONE", flush=True)

/* Ward 24 Signal front page: one model of the ward, pinned, that changes as you scroll. One move per finding.
   This is the rough live 3D mock of the scroll sequence (the final look is meant to come from Blender layers).
   Every number comes from data/*.json through window.W24 (set by app.js). */
import * as THREE from "./vendor/three/three.module.min.js";

const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
const LIME = 0xa6e36b, CLAY = 0xf4f4f0;
let W, GEO;

if (window.W24) start(); else document.addEventListener("w24", start);
function start() { init().catch((e) => console.error(e)); }

const esc = (s) => W.esc(s);
const clamp = (x) => Math.max(0, Math.min(1, x));
const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const clay = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.74, metalness: 0, transparent: true });
function rnd(seed) { let s = seed; return () => { s = (s * 9301 + 49297) % 233280; return s / 233280; }; }
function tally() {
  const rows = W.SCROWS.filter(W.isStory).filter((r) => W.cellClass(r) !== "few"), n = { bad: 0, good: 0, flat: 0 }, by = {};
  rows.forEach((r) => { let c = W.cellClass(r); if (c === "neutral") c = "flat"; n[c]++; (by[r.area] = by[r.area] || { bad: 0, good: 0, flat: 0 })[c]++; });
  return { rows, n, by };
}

// ------------------------------------------------------------------ the model
function buildScene(el, T, steps) {
  const scene = new THREE.Scene(), root = new THREE.Group(); scene.add(root);
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100); cam.position.set(5.2, 8.6, 8.6); cam.lookAt(0, 0.4, 0);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xb4bcc2, 1.15));
  const sun = new THREE.DirectionalLight(0xffffff, 2.1); sun.position.set(-5, 9, 6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 7; sun.shadow.bias = -0.0004;
  Object.assign(sun.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, near: 1, far: 34 }); scene.add(sun);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.ShadowMaterial({ opacity: 0.15 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.02; floor.receiveShadow = true; scene.add(floor);
  let r = null; try { r = new THREE.WebGLRenderer({ antialias: true, alpha: true }); r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; el.prepend(r.domElement); } catch (e) { /* no WebGL: captions still tell the story */ }
  const fit = () => { const w = el.clientWidth || 1, h = el.clientHeight || 1, a = w / h, wide = w > 1000, s = wide ? 12.5 / Math.min(1, a * 0.95) : Math.max(21, 11.5 / a), ox = wide ? -s * a * 0.2 : 0, oy = wide ? 0 : -s * 0.31;
    Object.assign(cam, { left: (-s * a) / 2 + ox, right: (s * a) / 2 + ox, top: s / 2 + oy, bottom: -s / 2 + oy }); cam.updateProjectionMatrix(); if (r) r.setSize(w, h, false); };

  // real ward outline, one slab per postal area, with a toy neighbourhood on top
  const feats = GEO[0].features, kx = Math.cos((43.76 * Math.PI) / 180), P = (c) => [c[0] * kx, c[1]];
  let b = [1e9, 1e9, -1e9, -1e9]; const polys = (f) => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates);
  feats.forEach((f) => polys(f).forEach((p) => p[0].forEach((c) => { const q = P(c); b = [Math.min(b[0], q[0]), Math.min(b[1], q[1]), Math.max(b[2], q[0]), Math.max(b[3], q[1])]; })));
  const S = 8.4 / Math.max(b[2] - b[0], b[3] - b[1]), cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, X = (c) => { const q = P(c); return [(q[0] - cx) * S, (q[1] - cy) * S]; };
  const inside = (pt, ring) => { let ok = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const a = ring[i], c = ring[j]; if ((a[1] > pt[1]) !== (c[1] > pt[1]) && pt[0] < ((c[0] - a[0]) * (pt[1] - a[1])) / (c[1] - a[1]) + a[0]) ok = !ok; } return ok; };
  const A = {}, max = Math.max(...W.AREAS.map((a) => (T.by[a] || {}).bad || 0)) || 1, M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), Sc = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const gHouse = new THREE.BoxGeometry(0.2, 0.13, 0.16).translate(0, 0.065, 0), gRoof = new THREE.ConeGeometry(0.16, 0.1, 4).rotateY(Math.PI / 4).translate(0, 0.18, 0), gTree = new THREE.IcosahedronGeometry(0.1, 1).translate(0, 0.13, 0), gTower = new THREE.BoxGeometry(0.2, 1, 0.2).translate(0, 0.5, 0), gPin = new THREE.SphereGeometry(0.085, 14, 10);
  function tag(html, cls) { const d = document.createElement("div"); d.className = "tag " + cls; d.innerHTML = html; d.hidden = true; el.appendChild(d); return d; }
  feats.forEach((f) => {
    const a = f.properties.area, o = (A[a] = A[a] || { a, n: (T.by[a] || {}).bad || 0, g: new THREE.Group(), props: new THREE.Group(), slabs: [], rings: [], mats: [], top: 0.16 });
    polys(f).forEach((poly) => {
      const ring = poly[0].map(X); o.rings.push(ring);
      const sh = new THREE.Shape(ring.map((p) => new THREE.Vector2(p[0], p[1]))); poly.slice(1).forEach((h) => sh.holes.push(new THREE.Path(h.map((c) => new THREE.Vector2(...X(c))))));
      const geo = new THREE.ExtrudeGeometry(sh, { depth: 1, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.02, bevelSegments: 2 }); geo.rotateX(-Math.PI / 2);
      const m = new THREE.Mesh(geo, clay(CLAY)); m.castShadow = m.receiveShadow = true; o.slabs.push(m); o.g.add(m);
    });
    const p = X([f.properties.label_lon, f.properties.label_lat]); o.c = new THREE.Vector3(p[0], 0, -p[1]);
  });
  Object.values(A).forEach((o, k) => {
    const pts = [], fine = [], R = rnd(11 + k * 7);
    o.rings.forEach((ring) => { let bb = [1e9, 1e9, -1e9, -1e9]; ring.forEach((p) => (bb = [Math.min(bb[0], p[0]), Math.min(bb[1], p[1]), Math.max(bb[2], p[0]), Math.max(bb[3], p[1])]));
      const near = (x, y, d) => [[d, 0], [-d, 0], [0, d], [0, -d]].every(([u, v]) => inside([x + u, y + v], ring));
      for (let x = bb[0]; x < bb[2]; x += 0.36) for (let y = bb[1]; y < bb[3]; y += 0.36) if (near(x, y, 0.16)) pts.push([x + (R() - 0.5) * 0.1, y + (R() - 0.5) * 0.1]);
      for (let x = bb[0]; x < bb[2]; x += 0.21) for (let y = bb[1]; y < bb[3]; y += 0.21) if (near(x, y, 0.1)) fine.push([x, y]); });
    const kinds = pts.map(() => { const v = R(); return v < 0.2 ? "tree" : v < 0.27 ? "tower" : "house"; });
    const put = (geo, mat, list, sc) => { const im = new THREE.InstancedMesh(geo, mat, Math.max(1, list.length)); im.count = list.length;
      list.forEach((p, i) => { Sc.set(1, sc ? sc() : 1, 1); M.compose(V.set(p[0], 0, -p[1]), Q.setFromAxisAngle(UP, (Math.floor(R() * 2) * Math.PI) / 2), Sc); im.setMatrixAt(i, M); });
      im.castShadow = true; im.receiveShadow = true; o.mats.push(mat); return im; };
    const of = (t) => pts.filter((_, i) => kinds[i] === t);
    o.trees = put(gTree, clay(0x7ea36a), of("tree"));
    o.props.add(put(gHouse, clay(0xf1f1ec), of("house")), put(gRoof, clay(0xe08a4f), of("house")), put(gTower, clay(0x7d8f9d), of("tower"), () => 0.5 + R() * 0.7), o.trees);
    o.g.add(o.props); o.fine = fine.map((p) => [R(), p]).sort((x, y) => x[0] - y[0]).map((x) => x[1]); o.slabs.forEach((m) => o.mats.push(m.material)); root.add(o.g);
    o.tag = tag(`${o.a}<b>${o.n}</b>`, "pin");
  });

  // the 100-window pair, moved onto whichever area a housing step is about
  const win = new THREE.BoxGeometry(0.15, 0.2, 0.05), off = new THREE.Color(0xd4d6d2), on = new THREE.Color(LIME), pair = new THREE.Group(); root.add(pair);
  const mkTower = (x, seed) => { const g = new THREE.Group(); g.position.x = x;
    const body = new THREE.Mesh(new THREE.BoxGeometry(2.5, 3.5, 0.9), clay(CLAY)); body.position.y = 1.89; const base = new THREE.Mesh(new THREE.BoxGeometry(2.9, 0.14, 1.3), clay(0xe6e6e1)); base.position.y = 0.07;
    [body, base].forEach((m) => { m.castShadow = m.receiveShadow = true; m.material.transparent = false; });
    const w = new THREE.InstancedMesh(win, new THREE.MeshBasicMaterial(), 100); for (let i = 0; i < 100; i++) { M.makeTranslation(-1.035 + (i % 10) * 0.23, 0.42 + Math.floor(i / 10) * 0.33, 0.46); w.setMatrixAt(i, M); w.setColorAt(i, off); }
    const order = Array.from({ length: 100 }, (_, i) => i), R = rnd(seed); for (let i = 99; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    g.add(body, base, w); pair.add(g); return { g, w, order, lit: -1 }; };
  const tA = mkTower(-1.7, 5), tB = mkTower(1.7, 23), tagA = tag("", ""), tagB = tag("", "");
  const light = (t, n) => { if (n === t.lit) return; t.lit = n; for (let i = 0; i < 100; i++) t.w.setColorAt(t.order[i], i < n ? on : off); t.w.instanceColor.needsUpdate = true; };

  // pins for counted events: pale up to the expected number, lime for the ones beyond it
  const pinSets = []; steps.forEach((st, k) => (st.pins || []).forEach((p) => { const o = A[p.area]; if (!o) return; const n = Math.min(p.seen, o.fine.length), im = new THREE.InstancedMesh(gPin, new THREE.MeshStandardMaterial({ roughness: 0.5 }), n);
    for (let i = 0; i < n; i++) im.setColorAt(i, i < p.expected ? new THREE.Color(0xfafaf7) : on); im.castShadow = true; im.frustumCulled = false; o.g.add(im); pinSets.push({ k, o, im, n }); }));

  const place = (d, v) => { V.copy(v).applyMatrix4(root.matrixWorld).project(cam); d.style.left = (V.x * 0.5 + 0.5) * 100 + "%"; d.style.top = (-V.y * 0.5 + 0.5) * 100 + "%"; };
  const white = new THREE.Color(CLAY), limeC = new THREE.Color(LIME), tmp = new THREE.Vector3(), fc = new THREE.Vector3();
  const kGaps = steps.findIndex((x) => x.kind === "gaps"), kGood = steps.findIndex((x) => x.kind === "good"), ks = steps.map((st, k) => (st.pair ? k : -1)).filter((k) => k >= 0);
  let s = 0, spin = 0;

  function draw() {
    const w = (k) => smooth(1 - Math.abs(s - k)), wG = w(kGaps), wGood = w(kGood), act = Math.round(s);
    let zoom = 0, fw = 0; fc.set(0, 0, 0); const foc = {}, hide = {};
    steps.forEach((st, k) => { if (!st.focus) return; const wk = w(k); if (wk <= 0) return; fw += wk; zoom += wk * (st.focus.length > 1 ? 0.4 : 1);
      st.focus.forEach((a) => { foc[a] = (foc[a] || 0) + wk; fc.addScaledVector(A[a].c, wk / st.focus.length); hide[a] = (hide[a] || 0) + wk * (st.pair ? 1 : 0.82); }); });
    fw = clamp(fw);
    spin += ((act === 0 && !calm ? Math.sin(performance.now() / 5200) * 0.1 : 0) - spin) * 0.05;
    const z = 1 + 0.8 * clamp(zoom); root.scale.setScalar(z); root.rotation.y = spin; root.position.set(-fc.x * z, 0, -fc.z * z + 1.3 * fw);
    Object.values(A).forEach((o) => {
      const h = 0.16 + 0.34 * o.n * wG, out = 0.42 * wG + 0.1 * fw, dim = clamp(fw - (foc[o.a] || 0));
      o.slabs.forEach((m) => { m.scale.y = h; m.material.color.copy(white).lerp(limeC, (o.n / max) * wG); });
      tmp.copy(o.c).setY(0).normalize(); o.g.position.set(tmp.x * out, -0.5 * dim, tmp.z * out);
      o.props.position.y = h; o.props.scale.y = Math.max(0.001, 1 - clamp(hide[o.a] || 0)); o.trees.scale.y = 1 + 1.6 * wGood;
      o.mats.forEach((m) => (m.opacity = 1 - 0.78 * dim)); o.top = h; o.tag.hidden = act !== kGaps;
    });
    let showP = false;
    if (ks.length) { const kNear = ks.reduce((m, k) => (Math.abs(s - k) < Math.abs(s - m) ? k : m), ks[0]), wP = ks.reduce((t, k) => Math.max(t, w(k)), 0); pair.visible = wP > 0.02;
      if (pair.visible) { const st = steps[kNear], o = A[st.focus[0]], first = ks[0], last = ks[ks.length - 1], q = smooth(clamp((s - first) / Math.max(1, last - first)));
        pair.position.copy(A[steps[first].focus[0]].c).lerp(A[steps[last].focus[0]].c, q); pair.position.y = o.top + o.g.position.y;
        pair.scale.setScalar(0.44 * smooth(wP * 1.25)); const pr = clamp((w(kNear) - 0.6) / 0.38); light(tA, Math.round(st.pair[0] * pr)); light(tB, Math.round(st.pair[1] * pr));
        tagA.innerHTML = `${esc(st.pair[2])}<b>${esc(st.pair[3])}</b>`; tagB.innerHTML = `Similar places<b>${esc(st.pair[4])}</b>`; showP = act === kNear && w(kNear) > 0.7; } }
    tagA.hidden = tagB.hidden = !showP;
    pinSets.forEach((ps) => { const wk = w(ps.k); ps.im.visible = wk > 0.02; if (!ps.im.visible) return;
      for (let i = 0; i < ps.n; i++) { const p = ps.o.fine[i], t = smooth(clamp(wk * 1.9 - (i / ps.n) * 0.85)); M.makeTranslation(p[0], ps.o.top + 0.085 + (1 - t) * 4.5, -p[1]); ps.im.setMatrixAt(i, M); } ps.im.instanceMatrix.needsUpdate = true; });
    root.updateMatrixWorld();
    Object.values(A).forEach((o) => { if (!o.tag.hidden) place(o.tag, tmp.copy(o.c).add(o.g.position).setY(o.top + o.g.position.y + 0.1)); });
    if (showP) { place(tagA, tmp.set(-1.7, -0.25, 1).multiplyScalar(pair.scale.x).add(pair.position)); place(tagB, tmp.set(1.7, -0.25, 1).multiplyScalar(pair.scale.x).add(pair.position)); }
    if (r) r.render(scene, cam);
  }
  new ResizeObserver(() => { fit(); draw(); }).observe(el); fit();
  let vis = true, target = 0; new IntersectionObserver((es) => (vis = es[es.length - 1].isIntersecting)).observe(el);
  const loop = () => { if (vis && !$("#view-brief").hidden) { s += (target - s) * (calm ? 1 : 0.14); draw(); } requestAnimationFrame(loop); }; loop();
  return { set: (v) => (target = v) };
}

// ------------------------------------------------------------------ page
async function init() {
  W = window.W24; GEO = await W.loadGeo();
  const B = W.ED.brief || {}, N = B.note || {}, F = W.ED.findings, T = tally(), int = (t) => parseInt(String(W.resolve(t)).replace(/[^\d]/g, ""), 10);
  const att = (B.attention || []).filter((a) => F[a.finding] && W.SC[a.row]), good = (B.going_well || []).filter((g) => F[g.finding]);
  const areasOf = (f) => f.area.split(",").map((x) => x.trim()).filter((a) => W.AREAS.includes(a));
  const things = att.length === 1 ? "One thing stands out." : `${W.cap(W.word(att.length))} things stand out.`;
  const ev = (k) => `<a class="go" href="#" data-ev="${esc(k)}">See the evidence</a>`;

  // ---- small chart builders: every figure is read from the scorecard, nothing is typed in
  const SC = W.SC, num = (r, v) => (v === 0 ? "0" : W.plainVal(r, v).replace(" per 100", "")), city = (r) => ((r.lenses || {}).city || {}).city_total;
  const WORD = { worse: "worse", better: "better", "about the same": "same", higher: "higher", lower: "lower" };
  const meta = (r) => W.rowMeta(r.id);
  function table(rows, hot, head, label) {
    return `<p class="kkey"><i></i>${esc(head)}<u></u>similar places<s></s>Toronto</p><div class="ktbl"><div class="ktr kth"><span></span><span></span><b>${esc(head)}</b><b>Similar</b><b>Toronto</b><b></b></div>${rows.map((r) => {
      const c = city(r), m = Math.max(r.value, r.expected, c || 0) * 1.04 || 1, p = (v) => ((v / m) * 100).toFixed(1);
      return `<div class="ktr${hot.has(r.id) ? " khot" : ""}"><span class="klb">${esc(label(r))}</span><span class="kbar"><i style="width:${p(r.value)}%"></i><u style="left:${p(r.expected)}%"></u>${c == null ? "" : `<s style="left:${p(c)}%"></s>`}</span><b>${esc(num(r, r.value))}</b><span>${esc(num(r, r.expected))}</span><span>${c == null ? "" : esc(num(r, c))}</span><em>${esc(WORD[r.direction] || "")}</em></div>`; }).join("")}</div>`;
  }
  function across(measure, focus) {
    const rows = W.AREAS.map((a) => SC[measure + ":" + a]).filter((r) => r && W.cellClass(r) !== "few"); if (rows.length < 2) return "";
    const m = Math.max(...rows.map((r) => Math.max(r.value, r.expected))) * 1.04 || 1;
    return `<div class="ksub"><h3>Across the ward</h3><div class="ktbl kmini">${rows.map((r) => `<div class="ktr${focus.includes(r.area) ? " khot" : ""}"><span class="klb">${r.area}</span><span class="kbar"><i style="width:${((r.value / m) * 100).toFixed(1)}%"></i><u style="left:${((r.expected / m) * 100).toFixed(1)}%"></u></span><b>${esc(num(r, r.value))}</b></div>`).join("")}</div></div>`;
  }
  function trend(measure, focus) {
    const rows = W.AREAS.map((a) => SC[measure + ":" + a]).filter((r) => r && r.lenses.trend && r.lenses.trend.early != null && r.lenses.trend.late != null);
    const main = rows.find((r) => r.area === focus[0]);
    if (!main) { const r = SC[measure + ":" + focus[0]]; return `<div class="ksub"><h3>Trend</h3><p class="knone">One period of data so far (${esc(r.data_period || "one year")}), so there is no trend to show yet.</p></div>`; }
    const t = main.lenses.trend, m = Math.max(...rows.map((r) => Math.max(r.lenses.trend.early, r.lenses.trend.late))) * 1.08, y = (v) => (78 - (v / m) * 62).toFixed(1), per = (p) => esc(String(p).replace(/(\d{4})-(\d{4})/, "$1 to $2"));
    const line = (r, on) => `<path d="M52 ${y(r.lenses.trend.early)}L168 ${y(r.lenses.trend.late)}" class="${on ? "on" : ""}"/>`;
    return `<div class="ksub"><h3>Trend</h3><svg class="kslope" width="220" height="90" viewBox="0 0 220 90" role="img" aria-label="${esc(main.area)} went from ${esc(num(main, t.early))} to ${esc(num(main, t.late))}">${rows.filter((r) => r !== main).map((r) => line(r, 0)).join("")}${line(main, 1)}<text x="46" y="${+y(t.early) + 4}" text-anchor="end">${esc(num(main, t.early))}</text><text x="174" y="${+y(t.late) + 4}">${esc(num(main, t.late))}</text></svg><p class="kper"><span>${per(t.trend_periods[0])}</span><span>${per(t.trend_periods[1])}</span></p><p class="knone">${esc(main.area)} in black, other Ward 24 areas in grey.${t.gap_twins_trend ? ` The gap with similar places is ${esc(t.gap_twins_trend)}.` : ""}</p></div>`;
  }
  const foot = (text, k) => `<p class="kfoot">${text ? `<span>${esc(text)}</span>` : ""}${ev(k)}</p>`;

  const doms = {}; T.rows.forEach((r) => { let c = W.cellClass(r); if (c === "neutral") c = "flat"; (doms[r.domain] = doms[r.domain] || { bad: 0, flat: 0, good: 0 })[c]++; });
  const dl = Object.entries(doms).sort((a, b) => b[1].bad - a[1].bad), dmax = Math.max(...dl.map(([, d]) => d.bad + d.flat + d.good));
  const steps = [{ kind: "intro", html: `<h1>Ward 24 Signal</h1><p>Most of the ward keeps pace with similar places. ${esc(things)}</p>` },
    { kind: "gaps", card: 1, html: `<h2>${T.n.bad} of ${T.rows.length} results trail similar Toronto neighbourhoods</h2><p class="klede">Each result is one measure in one postal area, compared with the ten most similar areas elsewhere in the city. ${esc(dl[0][0])} and ${esc(dl[1][0].toLowerCase())} hold ${dl[0][1].bad + dl[1][1].bad} of the ${T.n.bad}.</p>
      <p class="kkey"><i></i>trail<u class="m"></u>match<s class="g"></s>beat</p><div class="ktbl kstack"><div class="ktr kth"><span></span><span></span><b>Trail</b><b>Match</b><b>Beat</b></div>${dl.map(([d, c]) => `<div class="ktr${c.bad ? " khot" : ""}"><span class="klb">${esc(d)}</span><span class="kseg">${["bad", "flat", "good"].map((k) => (c[k] ? `<i class="${k}" style="width:${((c[k] / dmax) * 100).toFixed(1)}%"></i>` : "")).join("")}</span><b>${c.bad}</b><span>${c.flat}</span><span>${c.good}</span></div>`).join("")}</div>
      ${foot("On the model, each postal area rises by how many of its results trail.", "overview")}` }];
  att.forEach((a) => { const f = F[a.finding], r = W.SC[a.row], focus = a.pins ? areasOf(f) : [r.area], area = focus[0], main = SC[r.measure + ":" + area] || r;
    const hot = new Set([a.row, ...(a.extra_rows || []), ...(f.rows || [])]), rows = W.SCROWS.filter((x) => x.area === area && x.domain === main.domain && W.cellClass(x) !== "few").sort((x, y) => hot.has(y.id) - hot.has(x.id));
    const html = `<h2>${esc(a.headline || f.title)}</h2><p class="klede">${esc(W.resolve(a.line))}</p>${table(rows, hot, area, (x) => meta(x).label + (meta(x).per && !/%/.test(num(x, x.value)) ? ", " + meta(x).per : ""))}
      <div class="ktwo">${across(main.measure, focus)}${trend(main.measure, focus)}</div>${foot(W.resolve(a.affects || ""), "f-" + a.finding)}`;
    if (a.pins) steps.push({ kind: "pins", card: 1, focus, pins: a.pins.filter((p) => W.AREAS.includes(p.area)).map((p) => ({ area: p.area, seen: int(p.seen), expected: int(p.expected) })), html });
    else steps.push({ kind: "pair", card: 1, focus: [r.area], pair: [Math.round(Math.min(100, r.value)), Math.round(Math.min(100, r.expected)), r.area, W.plainVal(r, r.value), W.plainVal(r, r.expected)], html }); });
  steps.push({ kind: "good", card: 1, html: `<h2>${W.cap(W.word(good.length))} things going well</h2><p class="klede">The same test also shows where Ward 24 does better than similar places.</p>${good.map((g) => { const f = F[g.finding], rows = (f.rows || []).map((id) => SC[id]).filter(Boolean); return rows.length ? `<h3>${esc(g.headline || f.title)}${meta(rows[0]).per ? `<small>${esc(meta(rows[0]).label)}, ${esc(meta(rows[0]).per)}</small>` : ""}</h3>${table(rows, new Set(rows.map((x) => x.id)), "Here", (x) => x.area).replace('<div class="ktbl">', '<div class="ktbl kslim">')}` : ""; }).join("").replace(/<p class="kkey">.*?<\/p>/g, (m, o, all) => (all.indexOf(m) === o ? m : ""))}${foot("", "strengths")}` });

  $("#c-main").innerHTML = `
  <section class="scrolly" id="c-top" style="height:${steps.length * 100}svh"><div class="pinned"><div class="scene" id="c-scene" role="img" aria-label="A model of Ward 24 that changes with each step of the story."></div>
    <div class="caps">${steps.map((st, i) => `<div class="capn${st.card ? " kcard" : ""}" data-k="${i}" ${i ? "hidden" : ""}>${st.html}</div>`).join("")}</div>
    <div class="count s" id="c-count"></div><div class="rail" aria-hidden="true"><i id="c-rail"></i></div><div class="cue s" aria-hidden="true">Scroll<svg viewBox="0 0 12 30" width="12" height="30"><path d="M6 0v28M1 23l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.2"/></svg></div></div></section>
  <section class="talk"><div class="wash"></div>
    <h2>${esc(N.title || "")}</h2>
    <div class="note"><div class="say">${(N.why || []).map((p) => `<p>${esc(p)}</p>`).join("")}<h3>${esc(N.found_title || "")}</h3>${(N.found || []).map((p) => `<p>${esc(p)}</p>`).join("")}<p class="sign s">${esc(N.sign || "")}</p></div>
      <div class="asks"><h3>${esc(N.help_title || "")}</h3><p>${esc(N.help_intro || "")}</p>${(N.help || []).map((h, k) => `<div class="ask"><span class="s">${k + 1}</span><div><b>${esc(h.t)}</b><p>${esc(h.d)}</p></div></div>`).join("")}</div></div>
    <div class="reach"><a class="mail" href="#" data-ev="overview">See all the evidence</a><p class="s">${esc(B.method || "")}</p></div>
  </section>`;

  const model = buildScene($("#c-scene"), T, steps), sec = $(".scrolly"), caps = $$(".capn"), talk = $(".talk"); let shown = -1;
  const onScroll = () => { if ($("#view-brief").hidden) return; const top = sec.getBoundingClientRect().top, v = Math.max(0, Math.min(steps.length - 1, -top / innerHeight)); model.set(v); $("#c-rail").style.transform = `scaleY(${(Math.max(0, Math.min(1, -top / (sec.offsetHeight - innerHeight)))).toFixed(4)})`;
    const k = Math.round(v); if (k !== shown) { shown = k; caps.forEach((c, i) => (c.hidden = i !== k)); $("#c-count").textContent = `${k + 1} / ${steps.length}`; }
    talk.style.setProperty("--p", calm ? 1 : Math.max(0, Math.min(1, (innerHeight - talk.getBoundingClientRect().top) / (innerHeight * 0.6))).toFixed(3)); };
  addEventListener("scroll", onScroll, { passive: true }); addEventListener("resize", onScroll); onScroll();

  $("#view-brief").addEventListener("click", (e) => {
    const t = e.target.closest("[data-ev],[data-copy],#m-full"); if (!t) return;
    if (t.id === "m-full") { e.preventDefault(); return W.showView("full"); }
    if (t.dataset.ev) { e.preventDefault(); return W.showView("full", t.dataset.ev); }
    if (t.dataset.copy) { try { navigator.clipboard.writeText(t.dataset.copy).then(() => { t.textContent = "Copied"; setTimeout(() => (t.textContent = "Copy"), 1500); }, () => {}); } catch (err) { /* no clipboard */ } }
  });
}

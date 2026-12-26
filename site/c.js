/* Ward 24 Signal front page. Layout and type follow mathushan.ca concept C. The 3D models are live and built
   from the data files (they are also the mocks for Blender renders): the real ward shape with each area rising
   by its number of gaps, and 100-window buildings that light one window per household affected.
   Every number comes from data/*.json through window.W24 (set by app.js). */
import * as THREE from "./vendor/three/three.module.min.js";

const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
const INK = 0x191919, LIME = 0xa6e36b, CLAY = 0xf4f4f0;
let W, CTX, GEO;

if (window.W24) start(); else document.addEventListener("w24", start);
function start() { init().catch((e) => console.error(e)); }

// ------------------------------------------------------------------ data helpers
const esc = (s) => W.esc(s);
const areasOf = (f) => f.area.split(",").map((s) => s.trim()).filter((a) => W.AREAS.includes(a));
const names = (a) => (CTX.names[a] || []).join(", ");
function tally() {
  const rows = W.SCROWS.filter(W.isStory).filter((r) => W.cellClass(r) !== "few"), n = { bad: 0, good: 0, flat: 0 }, by = {};
  rows.forEach((r) => { let c = W.cellClass(r); if (c === "neutral") c = "flat"; n[c]++; (by[r.area] = by[r.area] || { bad: 0, good: 0, flat: 0 })[c]++; });
  return { rows, n, by, measures: new Set(rows.map((r) => r.measure)).size };
}
const checkWords = (r) => {
  const L = r.lenses || {}, out = [];
  [["twins", "Similar places"], ["city", "All of Toronto"], ["standard", "Official target"], ["trend", "Trend over time"]].forEach(([k, n]) => {
    const d = (L[k] || {}).direction || ""; let t;
    if (d === "worse") t = k === "trend" ? "Getting worse" : k === "standard" ? "Misses it" : "Worse";
    else if (d === "better") t = k === "trend" ? "Improving" : k === "standard" ? "Meets it" : "Better";
    else if (d === "neutral" || d === "about the same") t = "No clear gap";
    else t = k === "standard" ? "None exists" : k === "trend" ? "One year of data" : "Not available";
    out.push([n, t, d === "worse"]);
  });
  return out;
};

// ------------------------------------------------------------------ 3D stage
class Stage {
  constructor(el, size) {
    this.el = el; this.size = size; this.tags = []; this.t0 = null; this.vis = false; this.mx = 0; this.rot = 0;
    this.scene = new THREE.Scene(); this.root = new THREE.Group(); this.scene.add(this.root);
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100); this.cam.position.set(7, 6.2, 9); this.cam.lookAt(0, 0.6, 0);
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0xb8b8b0, 1.15));
    const sun = new THREE.DirectionalLight(0xffffff, 2.1); sun.position.set(-5, 9, 6); sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 7; sun.shadow.bias = -0.0004;
    Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 30 }); this.scene.add(sun);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: 0.16 }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    try {
      this.r = new THREE.WebGLRenderer({ antialias: true, alpha: true }); this.r.setPixelRatio(Math.min(devicePixelRatio, 2));
      this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFSoftShadowMap; el.prepend(this.r.domElement);
    } catch (e) { this.r = null; }
    new ResizeObserver(() => this.fit()).observe(el); this.fit();
    new IntersectionObserver((es) => { const e = es[es.length - 1]; this.vis = e.isIntersecting; if (this.vis) { if (this.t0 == null && e.intersectionRatio > 0.3) this.t0 = performance.now(); this.loop(); } }, { threshold: [0, 0.35, 0.6] }).observe(el);
    el.addEventListener("pointermove", (e) => { const b = el.getBoundingClientRect(); this.mx = ((e.clientX - b.left) / b.width - 0.5) * 2; });
    el.addEventListener("pointerleave", () => (this.mx = 0));
  }
  fit() {
    const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1, a = w / h, s = this.size / Math.min(1, a);
    Object.assign(this.cam, { left: (-s * a) / 2, right: (s * a) / 2, top: s / 2, bottom: -s / 2 }); this.cam.updateProjectionMatrix();
    if (this.r) this.r.setSize(w, h, false); this.draw();
  }
  tag(html, cls, getPos) { const d = document.createElement("div"); d.className = "tag " + (cls || ""); d.innerHTML = html; this.el.appendChild(d); this.tags.push([d, getPos]); return d; }
  draw() {
    const now = performance.now(), t = this.t0 == null ? 0 : calm ? 99 : (now - this.t0) / 1000;
    this.rot += (this.mx * 0.16 - this.rot) * 0.06; this.root.rotation.y = this.rot;
    if (this.tick) this.tick(t);
    this.root.updateMatrixWorld(); const v = new THREE.Vector3();
    this.tags.forEach(([d, get]) => { v.copy(get()).applyMatrix4(this.root.matrixWorld).project(this.cam); d.style.left = (v.x * 0.5 + 0.5) * 100 + "%"; d.style.top = (-v.y * 0.5 + 0.5) * 100 + "%"; });
    if (this.r) this.r.render(this.scene, this.cam);
  }
  loop() { if (this.run) return; this.run = true; const f = () => { if (!this.vis) { this.run = false; return; } this.draw(); requestAnimationFrame(f); }; requestAnimationFrame(f); }
  replay() { this.t0 = performance.now(); }
}
const ease = (x) => { x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 4); };
const clay = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.72, metalness: 0 });

// the real ward: each postal area is a slab that rises with its number of results behind similar places
function wardModel(el, T, onPick) {
  const st = new Stage(el, 10.5), feats = GEO[0].features, lat0 = 43.76, kx = Math.cos((lat0 * Math.PI) / 180);
  let b = [1e9, 1e9, -1e9, -1e9]; const P = (c) => [c[0] * kx, c[1]];
  feats.forEach((f) => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).forEach((p) => p[0].forEach((c) => { const q = P(c); b = [Math.min(b[0], q[0]), Math.min(b[1], q[1]), Math.max(b[2], q[0]), Math.max(b[3], q[1])]; })));
  const S = 8.2 / Math.max(b[2] - b[0], b[3] - b[1]), cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, X = (c) => { const q = P(c); return [(q[0] - cx) * S, (q[1] - cy) * S]; };
  const max = Math.max(...W.AREAS.map((a) => (T.by[a] || {}).bad || 0)) || 1, slabs = {}, white = new THREE.Color(CLAY), lime = new THREE.Color(LIME);
  feats.forEach((f) => {
    const a = f.properties.area, n = (T.by[a] || {}).bad || 0;
    (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).forEach((poly) => {
      const sh = new THREE.Shape(poly[0].map((c) => new THREE.Vector2(...X(c))));
      poly.slice(1).forEach((h) => sh.holes.push(new THREE.Path(h.map((c) => new THREE.Vector2(...X(c))))));
      const g = new THREE.ExtrudeGeometry(sh, { depth: 1, bevelEnabled: true, bevelSize: 0.035, bevelThickness: 0.02, bevelSegments: 2 }); g.rotateX(-Math.PI / 2);
      const m = new THREE.Mesh(g, clay(white.clone().lerp(lime, n / max))); m.castShadow = m.receiveShadow = true; m.userData.area = a; st.root.add(m);
      (slabs[a] = slabs[a] || { n, h: 0.22 + 0.42 * n, parts: [] }).parts.push(m);
    });
    const p = X([f.properties.label_lon, f.properties.label_lat]); slabs[a].at = new THREE.Vector3(p[0], 0, -p[1]);
  });
  st.root.rotation.order = "YXZ"; st.cam.position.set(3.6, 11, 7.2); st.cam.lookAt(0, 0.6, 0);
  Object.entries(slabs).forEach(([a, s], i) => { s.i = i; s.tag = st.tag(`${a}<b>${s.n}</b>`, "pin s", () => s.at); s.tag.addEventListener("click", () => onPick(a)); });
  st.tick = (t) => Object.values(slabs).forEach((s) => { const k = ease((t - 0.15 - s.i * 0.12) / 1.3), h = 0.06 + (s.h - 0.06) * k; s.parts.forEach((m) => (m.scale.y = h)); s.at.y = h + 0.12; s.tag.style.opacity = k > 0.5 ? 1 : 0; });
  const ray = new THREE.Raycaster(), hit = (e) => { const r = el.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), st.cam); const h = ray.intersectObjects(st.root.children)[0]; return h && h.object.userData.area; };
  el.addEventListener("click", (e) => { if (e.target.closest(".tag")) return; const a = hit(e); if (a) onPick(a); });
  el.addEventListener("pointermove", (e) => (el.style.cursor = hit(e) ? "pointer" : ""));
  st.draw(); return st;
}

// two model buildings with 100 windows each: one window lights per household (or home) out of 100
function towers(el, sets) {
  const st = new Stage(el, 7.4), win = new THREE.BoxGeometry(0.15, 0.2, 0.05), off = new THREE.Color(0xd4d6d2), on = new THREE.Color(LIME), M = new THREE.Matrix4();
  const make = (x) => {
    const g = new THREE.Group(); g.position.x = x;
    const body = new THREE.Mesh(new THREE.BoxGeometry(2.5, 3.5, 0.9), clay(CLAY)); body.position.y = 1.75 + 0.14; body.castShadow = body.receiveShadow = true;
    const base = new THREE.Mesh(new THREE.BoxGeometry(2.9, 0.14, 1.3), clay(0xe6e6e1)); base.position.y = 0.07; base.castShadow = base.receiveShadow = true;
    const cap = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.18, 0.5), clay(0xe6e6e1)); cap.position.set(-0.6, 3.73, 0); cap.castShadow = true;
    const w = new THREE.InstancedMesh(win, new THREE.MeshBasicMaterial(), 100);
    for (let i = 0; i < 100; i++) { M.setPosition(-1.035 + (i % 10) * 0.23, 0.42 + Math.floor(i / 10) * 0.33, 0.46); w.setMatrixAt(i, M); w.setColorAt(i, off); }
    const order = Array.from({ length: 100 }, (_, i) => i); let seed = 7 + Math.round(x * 10);
    for (let i = 99; i > 0; i--) { seed = (seed * 9301 + 49297) % 233280; const j = Math.floor((seed / 233280) * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    g.add(body, base, cap, w); st.root.add(g); return { g, w, order, lit: -1, n: 0 };
  };
  const A = make(-1.75), B = make(1.75); st.cam.position.set(4.2, 4.6, 10); st.cam.lookAt(0, 1.75, 0);
  const ta = st.tag("", "", () => new THREE.Vector3(-1.75, -0.12, 0.7)), tb = st.tag("", "", () => new THREE.Vector3(1.75, -0.12, 0.7));
  const cap = document.createElement("div"); cap.className = "cap q"; el.appendChild(cap);
  let cur = 0;
  const show = (i) => {
    cur = i; const s = sets[i], r = W.SC[s.id];
    A.n = Math.round(Math.min(100, r.value)); B.n = Math.round(Math.min(100, r.expected)); A.lit = B.lit = -1;
    ta.innerHTML = `${esc(r.area)}<b>${esc(W.plainVal(r, r.value))}</b>`; tb.innerHTML = `Similar places<b>${esc(W.plainVal(r, r.expected))}</b>`;
    cap.textContent = s.cap; $$(".swap button", el).forEach((b, k) => b.setAttribute("aria-pressed", String(k === i)));
    el.setAttribute("aria-label", `Two model buildings with 100 windows each. ${r.area}: ${A.n} lit. Similar places: ${B.n} lit. ${s.cap}`);
    if (st.t0 != null) st.replay();
  };
  if (sets.length > 1) { const sw = document.createElement("div"); sw.className = "swap"; sw.innerHTML = sets.map((s, i) => `<button data-k="${i}">${esc(s.name)}</button>`).join(""); el.appendChild(sw); sw.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) show(+b.dataset.k); }); }
  st.tick = (t) => [A, B].forEach((T, k) => {
    T.g.scale.y = 0.02 + 0.98 * ease((t - k * 0.15) / 1.1);
    const lit = Math.round(T.n * Math.max(0, Math.min(1, (t - 0.9 - k * 0.15) / 1.5)));
    if (lit !== T.lit) { T.lit = lit; for (let i = 0; i < 100; i++) T.w.setColorAt(T.order[i], i < lit ? on : off); T.w.instanceColor.needsUpdate = true; }
  });
  show(0); st.draw(); return st;
}

// two plain blocks whose heights compare a rate (used when the measure is not "out of 100")
function blocks(el, id, capText) {
  const st = new Stage(el, 7.4), r = W.SC[id], max = Math.max(r.value, r.expected) || 1;
  const mk = (x, v, c) => { const m = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1, 2.1), clay(c)); m.position.x = x; m.castShadow = m.receiveShadow = true; m.userData.h = 0.3 + 3.2 * (v / max); st.root.add(m); return m; };
  const A = mk(-1.75, r.value, LIME), B = mk(1.75, r.expected, CLAY); st.cam.position.set(5, 5.4, 9.5); st.cam.lookAt(0, 1.5, 0);
  st.tag(`${esc(r.area)}<b>${esc(W.plainVal(r, r.value))}</b>`, "", () => new THREE.Vector3(-1.75, -0.12, 1.5)); st.tag(`Similar places<b>${esc(W.plainVal(r, r.expected))}</b>`, "", () => new THREE.Vector3(1.75, -0.12, 1.5));
  const cap = document.createElement("div"); cap.className = "cap q"; cap.textContent = capText; el.appendChild(cap);
  st.tick = (t) => [A, B].forEach((m, k) => { const h = 0.04 + (m.userData.h - 0.04) * ease((t - k * 0.15) / 1.3); m.scale.y = h; m.position.y = h / 2; });
  st.draw(); return st;
}

// ------------------------------------------------------------------ page
async function init() {
  W = window.W24;
  [CTX, GEO] = await Promise.all([fetch("data/context.json").then((r) => r.json()), W.loadGeo()]);
  const B = W.ED.brief || {}, F = W.ED.findings, T = tally();
  const att = (B.attention || []).filter((a) => F[a.finding] && W.SC[a.row]), good = (B.going_well || []).filter((g) => F[g.finding]);
  const pop = {}; W.SCROWS.forEach((r) => { if (W.AREAS.includes(r.area) && r.residents_2021) pop[r.area] = r.residents_2021; });
  const residents = Object.values(pop).reduce((a, b) => a + b, 0), N = (v) => v.toLocaleString("en-CA");
  const things = att.length === 1 ? "One thing stands out." : `${W.cap(W.word(att.length))} things stand out.`;
  const worst = W.AREAS.slice().sort((a, b) => ((T.by[b] || {}).bad || 0) - ((T.by[a] || {}).bad || 0))[0];
  const words = `We checked ${W.word(W.AREAS.length)} parts of the ward on ${T.measures} everyday things, from housing to road safety, against the Toronto neighbourhoods most like them. Of ${T.rows.length} results, ${T.n.good} beat similar places, ${T.n.flat} match them and ${T.n.bad} fall behind. The gaps are not spread evenly. ${worst} carries the most.`;
  const tones = ["steel", "moss", "gold"];
  const unitCap = (id) => { const m = W.rowMeta(id); return `${m.label}${m.per ? ", " + m.per : ""}. One lit window is one in every 100.`; };

  $("#c-main").innerHTML = `
  <section class="intro" id="c-top"><div class="hero">
    <video muted loop playsinline disablepictureinpicture preload="none" tabindex="-1" aria-hidden="true" poster="loops/ward24-first.jpg"></video>
    <div class="in"><h1><span><i>Most of Ward 24</i></span><span><i>keeps pace.</i></span><span><i>${esc(things)}</i></span></h1>
    <p>An independent look at one Toronto ward, built from public data and checked against places like it.</p></div>
  </div></section>

  <section class="bio">
    <ul class="s"><li>${N(residents)} residents</li><li>${W.cap(W.word(W.AREAS.length))} postal areas</li><li>${T.measures} measures</li><li class="q">${CTX.cells.length} Toronto areas compared</li><li style="margin-top:14px"><i class="dot"></i>Lime marks what needs a look</li></ul>
    <p class="big" id="c-words">${words.split(" ").map((w) => `<span>${esc(w)}</span>`).join(" ")}</p>
  </section>

  <section class="marks" id="c-findings">
    <article class="mark flip" style="--c:var(--stone)">
      <div class="txt"><h2>Where the gaps sit</h2>
        <p class="say">This is the ward's real outline. Each area rises by the number of results where it trails similar places, and turns lime as it does.</p>
        <ul class="facts s">${W.AREAS.map((a) => `<li>${a}<span>${esc(names(a))}</span></li>`).join("")}</ul>
        <div class="state s"><i class="dot"></i>Tap an area to see everything about it</div></div>
      <div class="stage" id="c-ward" role="img" aria-label="A 3D model of Ward 24. ${W.AREAS.map((a) => `${a}: ${(T.by[a] || {}).bad || 0} results behind`).join(". ")}."></div>
    </article>
    ${att.map((a, i) => { const f = F[a.finding], r = W.SC[a.row], q = (f.suggestions || [])[a.ask || 0], ch = checkWords(r);
      return `<article class="mark${i % 2 ? " flip" : ""}" style="--c:var(--${tones[i % 3]})">
      <div class="txt"><h2>${esc(a.headline || f.title)}</h2>
        <p class="say">${esc(W.resolve(a.line || f.short))}</p>
        <ul class="facts s">${ch.map(([n, t, bad]) => `<li>${bad ? '<i class="dot"></i>' : '<i class="dot off"></i>'}${esc(t)}<span>${esc(n)}</span></li>`).join("")}
          ${a.affects ? `<li class="wide">${esc(W.resolve(a.affects))}<span>Who it affects</span></li>` : ""}
          ${f.owner ? `<li class="wide">${esc(a.owner_short || f.owner.text)} <a href="${esc(f.owner.url)}" style="text-decoration:underline">Source</a><span>Who is responsible</span></li>` : ""}</ul>
        <div class="state s">${esc(f.area)} · ${esc(areasOf(f).map(names).join(" · "))}</div>
        <a class="go" href="#" data-ev="f-${esc(a.finding)}">See the evidence</a></div>
      <div class="stage" data-find="${i}" role="img"></div>
    </article>`; }).join("")}
  </section>

  <h3 class="sub">${W.cap(W.word(good.length))} things going well.</h3>
  <section class="index">${good.map((g, i) => { const f = F[g.finding]; return `<a class="line" href="#" data-ev="f-${esc(g.finding)}" style="--c:var(--${tones[i % 3]})"><b>${esc(g.headline || f.title)}</b><span>${esc(W.resolve(f.short))}</span><em>${esc(f.area)}</em></a>`; }).join("")}</section>

  <h3 class="sub" id="c-explore">Pick an area.</h3>
  <div class="areas" id="c-areas">${W.AREAS.map((a) => `<button data-a="${a}" aria-pressed="false">${a}</button>`).join("")}</div>
  <div id="c-x"></div>

  <section class="talk"><div class="wash"></div>
    <h2>${W.cap(W.word(att.length))} questions worth asking.</h2>
    <div class="qs">${att.map((a) => { const f = F[a.finding], q = (f.suggestions || [])[a.ask || 0]; return q ? `<div><span class="s">${esc(a.topic)}, ${esc(f.area)}</span><p>${esc(q)}</p><button class="s" data-copy="${esc(q)}">Copy</button></div>` : ""; }).join("")}</div>
    <div class="reach"><a class="mail" href="#" data-ev="overview">See all the evidence</a><p class="s">${esc(B.method || "")} ${esc(B.priority_note || "")}</p></div>
  </section>`;

  // 3D
  const pick = (a) => { explore(a); $("#c-explore").scrollIntoView(); };
  wardModel($("#c-ward"), T, pick);
  att.forEach((a, i) => {
    const el = $(`[data-find="${i}"]`), ids = [a.row].concat(a.extra_rows || []), per100 = (id) => /%|per 100/.test(W.plainVal(W.SC[id], 1));
    if (ids.every(per100)) towers(el, ids.map((id) => ({ id, name: W.rowMeta(id).label, cap: unitCap(id) })));
    else { const m = W.rowMeta(a.row); blocks(el, a.row, `${m.label}${m.per ? ", " + m.per : ""}. Block height shows the rate.`); el.setAttribute("aria-label", `${m.label}: ${W.SC[a.row].area} ${W.plainVal(W.SC[a.row], W.SC[a.row].value)}, similar places ${W.plainVal(W.SC[a.row], W.SC[a.row].expected)}.`); }
  });

  // explore an area
  function explore(a) {
    $$("#c-areas button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.a === a)));
    const rows = T.rows.filter((r) => r.area === a), by = T.by[a] || { bad: 0, good: 0, flat: 0 };
    const ord = (x, y) => (y.agreement || 0) - (x.agreement || 0) || Math.abs(y.gap || 0) - Math.abs(x.gap || 0);
    const line = (r, lab, c) => { const m = W.rowMeta(r.id); return `<a class="line sm" href="#" data-cell="${esc(r.id)}" style="--c:${c}"><b>${esc(m.label)}</b><span>${esc(W.plainVal(r, r.value))}, against ${esc(W.plainVal(r, r.expected))} in similar places${m.per ? `<span class="q s"> ${esc(m.per)}</span>` : ""}</span><em>${lab}</em></a>`; };
    const bad = rows.filter((r) => W.cellClass(r) === "bad").sort(ord), gd = rows.filter((r) => W.cellClass(r) === "good").sort(ord), hid = rows.filter((r) => r.shared_gap && W.cellClass(r) !== "bad").sort(ord);
    const grp = (t, list, lab, c) => list.length ? `<h4 class="grp">${t}</h4>${list.map((r) => line(r, lab, c)).join("")}` : "";
    $("#c-x").innerHTML = `<p class="xnote">${esc(names(a))}${pop[a] ? `, about ${N(Math.round(pop[a] / 100) * 100)} residents` : ""}. ${by.bad} behind, ${by.flat} about the same, ${by.good} better.${pop[a] && pop[a] < 5000 ? " A small area, so read it with care." : ""}</p>
      <section class="index">${grp("Behind similar places", bad, '<i class="dot"></i>Behind', "var(--lime)")}${grp("Matches similar places, but behind Toronto or an official target", hid, "Shared gap", "var(--stone)")}${grp("Better than similar places", gd, "Better", "var(--moss)")}
      ${!bad.length && !gd.length && !hid.length ? `<p class="xnote" style="padding-left:0">Nothing stands out here. Every result is close to similar places.</p>` : ""}</section>`;
  }
  explore(worst);

  // clicks
  $("#view-brief").addEventListener("click", (e) => {
    const t = e.target.closest("[data-ev],[data-cell],[data-copy],#c-areas button,#m-full"); if (!t) return;
    if (t.id === "m-full") { e.preventDefault(); return W.showView("full"); }
    if (t.dataset.a) return explore(t.dataset.a);
    if (t.dataset.ev) { e.preventDefault(); return W.showView("full", t.dataset.ev); }
    if (t.dataset.cell) { e.preventDefault(); W.showView("full", "scorecard"); return W.showDetail(t.dataset.cell); }
    if (t.dataset.copy) { try { navigator.clipboard.writeText(t.dataset.copy).then(() => { t.textContent = "Copied"; setTimeout(() => (t.textContent = "Copy"), 1500); }, () => {}); } catch (err) { /* no clipboard */ } }
  });

  // scroll-linked transitions, as on mathushan.ca concept C
  const hero = $(".hero"), wordsEl = $$("#c-words span"), movers = $$("#view-brief .mark, #view-brief .sub, #view-brief .talk");
  const onScroll = () => {
    if ($("#view-brief").hidden) return; const vh = innerHeight;
    hero.style.setProperty("--p", Math.max(0, Math.min(1, scrollY / (vh * 0.9))).toFixed(3));
    const wb = $("#c-words").getBoundingClientRect(), k = Math.max(0, Math.min(1, (vh * 0.82 - wb.top) / (wb.height + vh * 0.25)));
    wordsEl.forEach((s, i) => s.classList.toggle("in", i < k * wordsEl.length));
    if (!calm) movers.forEach((m) => m.style.setProperty("--p", Math.max(0, Math.min(1, (vh - m.getBoundingClientRect().top) / (vh * 0.62))).toFixed(3)));
  };
  addEventListener("scroll", onScroll, { passive: true }); addEventListener("resize", onScroll); onScroll();

  // the Blender loop on the first screen: loaded whole, played only while on screen, still frame for reduced motion
  const video = $(".hero video");
  if (calm) video.poster = "loops/ward24-still.jpg";
  else fetch("loops/ward24.mp4").then((r) => { if (!r.ok) throw new Error(r.status); return r.blob(); }).then((b) => {
    video.src = URL.createObjectURL(b);
    new IntersectionObserver((es) => { if (es[es.length - 1].isIntersecting) { const p = video.play(); if (p) p.catch(() => {}); } else video.pause(); }, { threshold: 0.1 }).observe(video);
  }).catch(() => (video.poster = "loops/ward24-still.jpg"));
}

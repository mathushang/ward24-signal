/* Ward 24 Signal front page: one model of the ward, pinned, that changes as you scroll. One move per finding.
   The model is a set of Blender frames in model/ that play from one step to the next, both ways. One scroll is one step, and it always finishes.
   Every number comes from data/*.json through window.W24 (set by app.js). */
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
let W;

if (window.W24) start(); else document.addEventListener("w24", start);
function start() { init().catch((e) => console.error(e)); }

const esc = (s) => W.esc(s);
const SIDE = matchMedia("(min-width:1001px), (min-width:600px) and (max-height:560px)");   // room for the card beside the model; otherwise it sits under it
const clamp = (x) => Math.max(0, Math.min(1, x));
const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
function rnd(seed) { let s = seed; return () => { s = (s * 9301 + 49297) % 233280; return s / 233280; }; }
function tally() {
  const rows = W.SCROWS.filter(W.isStory).filter((r) => W.cellClass(r) !== "few"), n = { bad: 0, good: 0, flat: 0 }, by = {};
  rows.forEach((r) => { let c = W.cellClass(r); if (c === "neutral") c = "flat"; n[c]++; (by[r.area] = by[r.area] || { bad: 0, good: 0, flat: 0 })[c]++; });
  return { rows, n, by };
}

// ------------------------------------------------------------------ the model
// Frames rendered in Blender (scripts/blender), played between steps. Lit windows, pins and every label are drawn here from the data.
const MODEL = "model/", HOLDS = 0.2;              // lights, pins and labels come and go in this share of a step on either side
const LEAVE = 0.12, MOVE = 0.95, FIND = 2.3, LAND = 0.45;     // seconds to clear a step, travel to the next one (FIND: while the lines go out to the matches), and light it up
const frameInfo = fetch(MODEL + "frame.json").then((r) => r.json());
const picture = (src) => fetch(MODEL + src).then((r) => { if (!r.ok) throw new Error(src); return r.blob(); });
function buildScene(el, T, steps, J) {
  const cv = document.createElement("canvas"), g = cv.getContext("2d"), AR = J.size[1] / J.size[0], N = J.between + 1; el.prepend(cv);
  // the renders fit this story only if they were made for the same steps
  const same = J.steps.length === steps.length && J.steps.every((a, k) => a.kind === steps[k].kind && String(a.focus || "") === String(steps[k].focus || ""));
  const caps = $$(".capn"), rests = J.steps.length - 1;
  let dpr = 1, size = "", view = [], s = 0, target = 0, pace = 1, before = 0, dirty = true;

  // ---- frames: the first picture, then the other rests, then the moves from coarse to fine
  const blobs = new Map(), maps = new Map(), busy = new Set(); let queue = [], running = 0, epoch = 0, cq = null; const cb = new Map(), cm = new Map(), cbusy = new Set();
  const name = (i) => (i % N === 0 ? `hold-${i / N}` : `f-${Math.floor(i / N)}-${String(Math.floor(i % N)).padStart(2, "0")}${i % 1 ? "h" : ""}`);
  const have = new Set(J.have.map(([k, i]) => k * N + i)); for (let k = 0; k <= rests; k++) have.add(k * N);
  const idx = new Map([...have].map((i) => [name(i), i])), cut = (b, at, n) => b.slice(at, at + n, "image/webp");
  // what to fetch, in order: the resting views one by one, then each move in two bundles, every second picture first
  const jobs = () => [...Array.from({ length: rests + 1 }, (_, k) => ({ at: k * N, src: name(k * N) + ".webp" })), ...["a", "b"].flatMap((h) => Array.from({ length: rests }, (_, k) => `f-${k}${h}`)).filter((n) => J.packs[size][n]).map((n) => ({ at: (+n[2] + 0.5) * N, src: n + ".webp", items: J.packs[size][n] }))];
  function load() {
    const mine = ++epoch; blobs.clear(); maps.forEach((m) => m.close()); maps.clear(); cb.clear(); cm.forEach((m) => m.close()); cm.clear(); cbusy.clear(); cq = null; busy.clear(); running = 0; queue = jobs();
    const next = () => { while (mine === epoch && queue.length && running < (blobs.size ? 6 : 1)) { const q = queue.splice(soonest(), 1)[0]; running++;
      picture(`${size}/${q.src}`).then((b) => { if (mine === epoch) { if (q.items) q.items.forEach(([n, at, len]) => blobs.set(idx.get(n), cut(b, at, len))); else blobs.set(q.at, b); dirty = true; } }, () => {}).finally(() => { if (mine === epoch) { running--; next(); if (!queue.length && !running) loadClips(); } }); } };
    next();
  }
  // a move the reader is about to see jumps the queue
  function soonest() { if (target === s) return 0; const a = Math.min(s, target) * N, b = Math.max(s, target) * N; return Math.max(0, queue.findIndex((q) => q.at >= a && q.at <= b)); }
  const spot = (v) => { const k = Math.min(rests, Math.floor(v)); return Math.min(rests, k + clamp((v - k - HOLDS) / (1 - 2 * HOLDS))) * N; };
  function decode(i) { if (maps.has(i) || busy.has(i)) return; busy.add(i); const mine = epoch;
    createImageBitmap(blobs.get(i)).then((m) => { if (mine !== epoch) return m.close(); busy.delete(i); maps.set(i, m); dirty = true; }, () => busy.delete(i)); }
  const need = () => target * N, late = () => same && !maps.has(need()) && (blobs.has(need()) || queue.some((q) => q.at === need()) || running > 0);   // the next step's picture is still on its way
  function around(p) {                            // keep only the pictures coming up decoded: they are large in memory
    const q = p + Math.sign(target - s) * 7, far = (a, b) => Math.abs(a - q) - Math.abs(b - q); [...blobs.keys()].sort(far).slice(0, 18).forEach(decode); if (blobs.has(need())) decode(need());
    if (maps.size > 30) [...maps.keys()].sort(far).slice(30).forEach((i) => { if (i === need()) return; maps.get(i).close(); maps.delete(i); });
  }

  // ---- the matching step moves on its own: each postal area in turn sends lines out to its ten matches. Loaded last, after the story itself.
  const mk = same ? J.steps.findIndex((x) => x.kind === "match") : -1, MX = mk < 0 ? null : J.steps[mk], own = MX && MX.focus[0], CL = MX ? MX.clip : 0;
  const tour = MX ? [own, ...Object.keys(MX.sets).filter((a) => a !== own).sort((a, b) => J.trail[b] - J.trail[a])].filter((a) => MX.ready.includes(a)) : [];
  const sub = { a: own, p: CL, want: own, dwell: 0, fade: 0, auto: true, tell: () => {} }, upTo = Array.from({ length: CL + 1 }, (_, i) => i);
  const cname = (a, i) => (i === 0 ? "m-none-00" : i === CL ? (a === own ? `hold-${mk}` : `m-${a}-hold`) : `m-${a}-${String(i).padStart(2, "0")}`);
  function loadClips() { if (cq || tour.length < 2) return; const mine = epoch; cq = ["m-none-00.webp", `hold-${mk}.webp`, ...tour.slice(1).concat(own).map((a) => `m-${a}.webp`)]; let run = 0;
    const next = () => { while (mine === epoch && cq.length && run < 4) { const w = cq.findIndex((n) => n.includes(sub.want)), n = cq.splice(Math.max(0, w), 1)[0]; run++;
      picture(`${size}/${n}`).then((b) => { if (mine !== epoch) return; const pack = J.packs[size][n.slice(0, -5)]; if (pack) pack.forEach(([m, at, len]) => cb.set(m, cut(b, at, len))); else cb.set(n.slice(0, -5), b); }, () => {}).finally(() => { if (mine === epoch) { run--; next(); } }); } }; next(); }
  const cready = (a) => upTo.every((i) => cm.has(cname(a, i))), after = (a) => tour[(tour.indexOf(a) + 1) % tour.length], away = () => sub.a !== own || sub.p < CL;
  function warm() {                               // decoded pictures are large: keep this area's and the next one's only
    const keep = new Set([sub.a, sub.want, sub.auto ? after(sub.a) : sub.a].flatMap((a) => upTo.map((i) => cname(a, i)))); cm.forEach((m, n) => { if (!keep.has(n)) { m.close(); cm.delete(n); } });
    keep.forEach((n) => { if (cm.has(n) || cbusy.has(n) || !cb.has(n)) return; cbusy.add(n); const mine = epoch;
      createImageBitmap(cb.get(n)).then((m) => { if (mine !== epoch) return m.close(); cbusy.delete(n); cm.set(n, m); dirty = true; }, () => cbusy.delete(n)); }); }
  function home() { const was = sub.a; Object.assign(sub, { a: own, p: CL, want: own, dwell: 0, fade: 0 }); if (was !== own) sub.tell(own); }
  function visit(dt) {                            // lines home, next area, lines out, a pause to read
    if (tour.length < 2) return; warm(); sub.fade = 0;
    if (sub.want !== sub.a) {
      if (calm) { if (cm.has(cname(sub.want, CL))) { sub.a = sub.want; sub.p = CL; sub.tell(sub.a); } }
      else if (cready(sub.want) && cready(sub.a)) { sub.p = Math.max(0, sub.p - (CL * dt) / 0.55); if (!sub.p) { sub.a = sub.want; sub.dwell = 0; sub.tell(sub.a); } } }
    else if (sub.p < CL) sub.p = Math.min(CL, sub.p + (CL * dt) / 1.7);
    else if (sub.auto && !calm && (sub.dwell += dt) > 4.5 && cready(after(sub.a))) sub.want = after(sub.a);
  }

  // ---- what the data adds on top of the frames
  const img = (src) => { const i = new Image(); i.onload = () => (dirty = true); i.src = MODEL + src; return i; }, ready = (i) => i && i.complete && i.naturalWidth;
  const lit = {}, pin = {}, tags = [], pinsAt = {};
  const orders = [5, 23].map((seed) => { const o = Array.from({ length: 100 }, (_, i) => i), R = rnd(seed); for (let i = 99; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } return o; });
  function tag(k, p, cls, html, a) { const d = document.createElement("div"); d.className = "tag " + cls; d.innerHTML = html; d.hidden = true; el.appendChild(d); tags.push({ k, p, d, a }); }
  if (same) J.steps.forEach((a, k) => { const st = steps[k];
    if (a.tags && a.kind === "gaps") Object.entries(a.tags).forEach(([area, p]) => tag(k, p, "pin both", `${esc(area)}<em class="u">${(T.by[area] || {}).good || 0}<span> ahead</span></em><em class="d">${(T.by[area] || {}).bad || 0}<span> behind</span></em>`));
    if (a.kind === "match") Object.entries(a.sets).forEach(([area, S]) => { S.ten.forEach((t) => { const by = S.ten.find((o) => o !== t && Math.abs(o.tag[0] - t.tag[0]) < 0.075 && Math.abs(o.tag[1] - t.tag[1]) < 0.05); tag(k, t.tag, "pin mini" + (by ? (by.tag[0] > t.tag[0] ? " l" : " r") : ""), esc(t.fsa), area); }); tag(k, S.hub, "pin own", esc(area), area); });
    if (st.pair) { lit[k] = img(`lit-${k}.webp`); tag(k, a.tags[0], "pin over l", `${esc(st.pair[2])}<b>${esc(st.pair[3])}</b>`); tag(k, a.tags[1], "pin over r", `Similar places<b>${esc(st.pair[4])}</b>`); }
    if (st.pins) { ["pearl", "behind", "shadow"].forEach((n) => (pin[n] = img(`pin-${n}.webp`)));   // pale up to the expected number, red for the ones beyond it
      pinsAt[k] = st.pins.flatMap((q) => a.pins[q.area].slice(0, q.seen).map((p, i) => ({ p, over: i >= q.expected, t: i / q.seen }))).sort((x, y) => x.p[1] - y.p[1]); } });

  // ---- layout: at each rest the subject sits in the part of the panel that the card leaves free
  function fit() {
    const w = el.clientWidth, h = el.clientHeight, wide = SIDE.matches; if (!w || !h) return; dpr = Math.min(devicePixelRatio || 1, 2);
    let cap = 0; const b = el.getBoundingClientRect(), low = parseFloat(getComputedStyle($(".caps")).paddingBottom) || 0;
    // a card that would cover the model or run off the screen drops its extra detail, one level at a time. All of it is in the evidence.
    const room = wide ? h - low - 8 : (h - low) * 0.66, order = wide ? "3421567" : "1234567";
    const shown = caps.map((c) => c.hidden); caps.forEach((c) => (c.hidden = true));   // measured one at a time, so none squeezes another
    caps.forEach((c) => { c.hidden = false; delete c.dataset.trim; for (let n = 1; n <= 7 && c.offsetHeight > room; n++) c.dataset.trim = order.slice(0, n); c.hidden = true; });
    view = J.steps.map((st, k) => {
      const c = caps[same ? k : 0]; c.hidden = false; const top = h - low - c.offsetHeight, right = c.getBoundingClientRect().right - b.left; c.hidden = true;
      const head = st.kind === "pair" ? (wide ? 70 : 44) : wide ? 20 : 8, box = st.box, x0 = wide ? Math.min(right, w * 0.5) + 20 : 10, x1 = wide ? w - 64 : w - 10, y0 = head, y1 = wide ? h - (st.kind === "gaps" ? 78 : 20) : Math.max(y0 + 90, top - (st.kind === "gaps" ? 42 : 8));   // the lowest postal code label hangs under the model, clear of the scroll button
      let f = Math.min((x1 - x0) / (box[2] - box[0]), (y1 - y0) / ((box[3] - box[1]) * AR)); if (!k) cap = f * 1.06; f = Math.min(f, st.kind === "pair" ? Math.max(cap, (h * 1.12) / AR) : cap);
      return [(x0 + x1) / 2 - ((box[0] + box[2]) / 2) * f, (y0 + y1) / 2 - ((box[1] + box[3]) / 2) * f * AR, f]; });
    caps.forEach((c, i) => (c.hidden = shown[i]));
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); dirty = true;
    const z = innerWidth > 1000 || Math.max(...view.map((v) => v[2])) * dpr > 1100 ? "l" : "s"; if (z !== size) { size = z; load(); }
  }

  function draw() {
    if (!view.length) return;
    const v = same ? s : 0, p = spot(v), k0 = Math.min(rests, Math.floor(p / N)), e = smooth(p / N - k0), B = view[Math.min(rests, k0 + 1)], [ox, oy, f] = view[k0].map((a, i) => a + (B[i] - a) * e), fh = f * AR;
    around(p); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.imageSmoothingQuality = "high";
    let lo = -1, hi = -1; maps.forEach((_, i) => { if (i <= p && i > lo) lo = i; if (i >= p && (hi < 0 || i < hi)) hi = i; });
    if (lo < 0) lo = hi; if (hi < 0) hi = lo; if (lo < 0) return;
    const i0 = Math.floor(sub.p), A0 = MX && s === mk && (away() || sub.fade) && cm.get(cname(sub.a, i0));
    if (A0) { g.drawImage(A0, ox, oy, f, fh); const A1 = sub.p > i0 && cm.get(cname(sub.a, i0 + 1)), H = sub.fade && maps.get(mk * N);
      if (A1) { g.globalAlpha = sub.p - i0; g.drawImage(A1, ox, oy, f, fh); } if (H) { g.globalAlpha = smooth(sub.fade); g.drawImage(H, ox, oy, f, fh); } g.globalAlpha = 1; }
    else g.drawImage(maps.get(lo), ox, oy, f, fh);
    const past = Math.floor(lo / N) + 1; if (hi !== lo && p > lo && hi <= past * N) {   // never mix pictures from both sides of a step
      g.globalAlpha = (p - lo) / (hi - lo); g.drawImage(maps.get(hi), ox, oy, f, fh); g.globalAlpha = 1; }
    // melt the picture into the panel so its edge never shows
    const d = f * 0.09; g.globalCompositeOperation = "destination-out";
    [[0, 0, 1, 0], [1, 0, -1, 0], [0, 0, 0, 1], [0, 1, 0, -1]].forEach(([x, y, dx, dy]) => { const X = ox + x * f, Y = oy + y * fh, m = g.createLinearGradient(X, Y, X + dx * d, Y + dy * d); for (let i = 0; i <= 6; i++) m.addColorStop(i / 6, `rgba(0,0,0,${1 - smooth(i / 6)})`);
      g.fillStyle = m; g.fillRect(dx ? Math.min(X - dx, X + dx * d) : ox - 1, dy ? Math.min(Y - dy, Y + dy * d) : oy - 1, dx ? d + 1 : f + 2, dy ? d + 1 : fh + 2); });
    g.globalCompositeOperation = "source-over";
    const k = Math.round(v), on = same && maps.has(k * N) && !(k === mk && (sub.fade || sub.p < CL)) ? clamp((HOLDS - Math.abs(v - k)) / (HOLDS * 0.8)) : 0, st = steps[k], a = J.steps[k];
    if (on && st.pair && ready(lit[k])) { const pr = smooth(on * 1.1), r = a.lit; g.save(); g.beginPath();
      a.windows.forEach((ws, t) => { const n = Math.round(st.pair[t] * pr); for (let i = 0; i < n; i++) { const q = ws[orders[t][i]]; for (let c = 0; c < 8; c += 2) g[c ? "lineTo" : "moveTo"](ox + q[c] * f, oy + q[c + 1] * fh); g.closePath(); } });
      g.clip(); g.drawImage(lit[k], ox + r[0] * f, oy + r[1] * fh, (r[2] - r[0]) * f, (r[3] - r[1]) * fh); g.restore(); }
    if (on && pinsAt[k] && ready(pin.behind) && ready(pin.pearl) && ready(pin.shadow)) { const b = J.pin, go = (o) => smooth(clamp(on * 1.9 - o.t * 0.9));
      const put = (im, q, up) => g.drawImage(im, ox + (q[0] + b[0] * q[2]) * f, oy + (q[1] + b[1] * q[2]) * fh - up, (b[2] - b[0]) * q[2] * f, (b[3] - b[1]) * q[2] * fh);
      pinsAt[k].forEach((o) => { g.globalAlpha = go(o) * 0.5; put(pin.shadow, o.p, 0); }); pinsAt[k].forEach((o) => { const t = go(o); g.globalAlpha = Math.min(1, t * 2.5); put(o.over ? pin.behind : pin.pearl, o.p, (1 - t) * fh * 0.12); }); g.globalAlpha = 1; }
    if (on && st.kind === "match" && !calm) {        // the ten matches send their numbers back: together they make the "similar places" figure
      const r = Math.max(2.2, f * 0.0036), tm = performance.now() / 2600; g.fillStyle = "#fff";
      a.sets[sub.a].ten.forEach(({ line }, j) => { for (let q = 0; q < 7; q++) { const u = ((tm + j * 0.37) % 1) - q * 0.013; if (u < 0) continue; const x = (1 - u) * (line.length - 1), i = Math.min(line.length - 2, Math.floor(x)), e = x - i, A = line[i], Z = line[i + 1];
        g.globalAlpha = on * (1 - q / 7) * Math.min(1, u * 12, (1 - u) * 12); g.beginPath(); g.arc(ox + (A[0] + (Z[0] - A[0]) * e) * f, oy + (A[1] + (Z[1] - A[1]) * e) * fh, r * (1 - q * 0.09), 0, 7); g.fill(); } }); g.globalAlpha = 1; }
    tags.forEach((t) => { t.d.hidden = t.k !== k || on < 0.35 || (t.a && t.a !== sub.a); if (!t.d.hidden) { t.d.style.left = ox + t.p[0] * f + "px"; t.d.style.top = oy + t.p[1] * fh + "px"; } });
  }
  new ResizeObserver(fit).observe(el); if (document.fonts) document.fonts.ready.then(fit);
  let vis = true; new IntersectionObserver((es) => { vis = es[es.length - 1].isIntersecting; if (!vis) { s = target; dirty = true; } }).observe(el);
  // time, not scroll distance, carries the model to the chosen step, so it never stops part of the way
  function advance(dt) {
    const d = target - s, dir = Math.sign(d); if (calm) { s = target; return; }
    const at = s - Math.floor(s), gone = dir > 0 ? at : (1 - at) % 1, seg = dir > 0 ? Math.floor(s + 1e-9) : Math.ceil(s - 1e-9) - 1, move = dir > 0 && steps[seg + 1].kind === "match" ? FIND : MOVE, rate = gone < HOLDS - 1e-6 ? HOLDS / LEAVE : gone < 1 - HOLDS - 1e-6 ? (1 - 2 * HOLDS) / move : HOLDS / LAND, step = rate * pace * dt;
    s = Math.abs(d) <= step ? target : s + dir * step;
  }
  const loop = (now) => { const dt = Math.min(0.05, (now - before) / 1000 || 0); before = now;
    if (vis && !$("#view-brief").hidden) { if (s !== target) { dirty = true; if (s === mk && away() && !calm && sub.fade < 1) sub.fade = Math.min(1, sub.fade + dt / 0.3); else if (!(Number.isInteger(s) && late())) { if (MX) home(); advance(dt); } }
      else if (s === mk) { visit(dt); dirty = true; } if (dirty) { dirty = false; draw(); } } requestAnimationFrame(loop); }; requestAnimationFrame(loop);
  return { tour, onArea: (fn) => (sub.tell = fn), pick: (a) => { sub.auto = false; sub.want = a; }, set: (k) => { if (k !== target) { target = k; pace = Math.max(1, Math.abs(k - s)); } } };
}

// ------------------------------------------------------------------ page
async function init() {
  W = window.W24; const J = await frameInfo;
  const B = W.ED.brief || {}, N = B.note || {}, F = W.ED.findings, T = tally(), int = (t) => parseInt(String(W.resolve(t)).replace(/[^\d]/g, ""), 10);
  const att = (B.attention || []).filter((a) => F[a.finding] && W.SC[a.row]), good = (B.going_well || []).filter((g) => F[g.finding]);
  const areasOf = (f) => f.area.split(",").map((x) => x.trim()).filter((a) => W.AREAS.includes(a));
  const ev = (k) => `<a class="go" href="#" data-ev="${esc(k)}">See the evidence</a>`;

  // ---- small chart builders: every figure is read from the scorecard, nothing is typed in
  const SC = W.SC, num = (r, v) => (v === 0 ? "0" : W.plainVal(r, v).replace(/ (per 100|km)$/, "")), city = (r) => ((r.lenses || {}).city || {}).city_total;
  const WORD = { worse: "worse", better: "better", "about the same": "same", higher: "higher", lower: "lower" };
  const meta = (r) => W.rowMeta(r.id);
  function table(rows, hot, head, label, one) {   // one: every bar on the same scale
    const all = one && Math.max(...rows.flatMap((r) => [r.value, r.expected, city(r) || 0])) * 1.04;
    return `<p class="kkey"><i class="${tone(rows.find((r) => hot.has(r.id)) || rows[0]).trim()}"></i>${esc(head)}<u></u>similar places<s></s>Toronto</p><div class="ktbl"><div class="ktr kth"><span></span><span></span><b>${esc(head)}</b><b>Similar</b><b>Toronto</b><b></b></div>${rows.map((r) => {
      const c = city(r), m = all || Math.max(r.value, r.expected, c || 0) * 1.04 || 1, p = (v) => ((v / m) * 100).toFixed(1);
      return `<div class="ktr${hot.has(r.id) ? " khot" : ""}${tone(r)}"><span class="klb">${esc(label(r))}</span><span class="kbar"><i style="width:${p(r.value)}%"></i><u style="left:${p(r.expected)}%"></u>${c == null ? "" : `<s style="left:${p(c)}%"></s>`}</span><b>${esc(num(r, r.value))}</b><span>${esc(num(r, r.expected))}</span><span>${c == null ? "" : esc(num(r, c))}</span><em>${esc(WORD[r.direction] || "")}</em></div>`; }).join("")}</div>`;
  }
  function across(measure, focus) {
    const rows = W.AREAS.map((a) => SC[measure + ":" + a]).filter((r) => r && W.cellClass(r) !== "few"); if (rows.length < 2) return "";
    const m = Math.max(...rows.map((r) => Math.max(r.value, r.expected))) * 1.04 || 1;
    return `<div class="ksub"><h3>Across the ward</h3><div class="ktbl kmini">${rows.map((r) => `<div class="ktr${focus.includes(r.area) ? " khot" : ""}${tone(r)}"><span class="klb">${r.area}</span><span class="kbar"><i style="width:${((r.value / m) * 100).toFixed(1)}%"></i><u style="left:${((r.expected / m) * 100).toFixed(1)}%"></u></span><b>${esc(num(r, r.value))}</b></div>`).join("")}</div></div>`;
  }
  function trend(measure, focus) {
    const rows = W.AREAS.map((a) => SC[measure + ":" + a]).filter((r) => r && r.lenses.trend && r.lenses.trend.early != null && r.lenses.trend.late != null);
    const main = rows.find((r) => r.area === focus[0]);
    if (!main) { const r = SC[measure + ":" + focus[0]]; return `<div class="ksub"><h3>Trend</h3><p class="knone">One period of data so far (${esc(r.data_period || "one year")}), so there is no trend to show yet.</p></div>`; }
    const t = main.lenses.trend, m = Math.max(...rows.map((r) => Math.max(r.lenses.trend.early, r.lenses.trend.late))) * 1.08, y = (v) => (78 - (v / m) * 62).toFixed(1), per = (p) => esc(String(p).replace(/(\d{4})-(\d{4})/, "$1 to $2"));
    const line = (r, on) => `<path d="M52 ${y(r.lenses.trend.early)}L168 ${y(r.lenses.trend.late)}" class="${on ? "on" : ""}"/>`;
    return `<div class="ksub"><h3>Trend</h3><svg class="kslope" width="220" height="90" viewBox="0 0 220 90" role="img" aria-label="${esc(main.area)} went from ${esc(num(main, t.early))} to ${esc(num(main, t.late))}">${rows.filter((r) => r !== main).map((r) => line(r, 0)).join("")}${line(main, 1)}<text x="46" y="${+y(t.early) + 4}" text-anchor="end">${esc(num(main, t.early))}</text><text x="174" y="${+y(t.late) + 4}">${esc(num(main, t.late))}</text></svg><p class="kper"><span>${per(t.trend_periods[0])}</span><span>${per(t.trend_periods[1])}</span></p><p class="knone">${esc(main.area)} in black, other Ward 24 areas in grey.${t.gap_twins_trend ? ` The gap with similar places is ${esc(t.gap_twins_trend)}.` : ""}</p></div>`;
  }
  const tone = (r) => ({ bad: " bad", good: " good" }[W.cellClass(r)] || "");       // red for behind similar places, green for ahead
  const foot = (text, k) => `<p class="kfoot">${text ? `<span>${esc(text)}</span>` : ""}${ev(k)}</p>`;

  const doms = {}; T.rows.forEach((r) => { let c = W.cellClass(r); if (c === "neutral") c = "flat"; (doms[r.domain] = doms[r.domain] || { bad: 0, flat: 0, good: 0 })[c]++; });
  const dl = Object.entries(doms).sort((a, b) => b[1].bad - a[1].bad), dmax = Math.max(...dl.map(([, d]) => d.bad + d.flat + d.good));
  const mix = W.AREAS.every((a) => (T.by[a] || {}).good && T.by[a].bad), kinds = new Set(T.rows.map((r) => r.measure)).size;
  const stale = W.AREAS.some((a) => ["good", "flat", "bad"].some((k) => ((T.by[a] || {})[k] || 0) !== ((J.count || {})[a] || {})[k]));   // the renders carry the counts they were made with
  const steps = [{ kind: "intro", html: `<h1>Ward 24 Signal</h1><p>I compared Ward 24's ${W.word(W.AREAS.length)} postal codes with similar places across Toronto on ${kinds} factors, from housing to crime. ${mix ? "Each one is ahead on some and behind on others." : "Some are ahead, some are behind."}</p><p class="acts"><button type="button" class="next" data-next>Scroll to see how<svg viewBox="0 0 12 16" width="12" height="16" aria-hidden="true"><path d="M6 1v13M1 9l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.4"/></svg></button><a class="go" href="#evidence" data-ev="overview">Skip to the evidence</a></p>` },
    { kind: "gaps", card: 1, html: `<h2>${mix ? "Every postal code is ahead on some factors and behind on others" : "Some factors are ahead of similar places, some are behind"}</h2><p class="klede kkeep">Next to similar places across Toronto, ${T.n.good} of ${T.rows.length} results are ahead, ${T.n.flat} are about level and ${T.n.bad} are behind. <span class="kmore">In each postal code, the part that is ahead goes up and the part that is behind goes down. The size shows how many results, not where they are.</span></p>
      <p class="kkey"><i class="bad"></i>behind<u class="m"></u>level<s class="g"></s>ahead</p><div class="ktbl kstack"><div class="ktr kth"><span></span><span></span><b>Behind</b><b>Level</b><b>Ahead</b></div>${dl.map(([d, c]) => `<div class="ktr khot"><span class="klb">${esc(d)}</span><span class="kseg">${["bad", "flat", "good"].map((k) => (c[k] ? `<i class="${k}" style="width:${((c[k] / dmax) * 100).toFixed(1)}%"></i>` : "")).join("")}</span><b>${c.bad}</b><span>${c.flat}</span><b>${c.good}</b></div>`).join("")}</div>
      ${foot(`Each result is one factor in one postal code.${stale ? " The model is from an earlier data refresh; the numbers are current." : ""} Houses and trees are decorative.`, "overview")}` }];
  // how the comparison works, told with one area. Shown only if the renders hold it and the numbers still make the point.
  const mt = J.steps.find((x) => x.kind === "match");
  if (mt) { const a = mt.focus[0], key = "crowding:", one = SC[key + a], two = SC[key + "M1J"], MA = W.AREAS.map((x) => SC[key + x]).filter(Boolean), cityBad = (r) => ((r.lenses || {}).city || {}).direction === "worse", clear = one && two && one.direction === "about the same" && two.direction === "worse" && cityBad(one) && cityBad(two), both = MA.filter(cityBad).map((r) => r.area), odd = MA.filter((r) => r.direction === "worse").map((r) => r.area);
    steps.splice(1, 0, { kind: "match", card: 1, focus: [a], html: `<h2>Each postal code is compared with the ten places most like it</h2><p class="klede kkeep">For each one, I looked through ${mt.pool} areas across Toronto for the ten most alike on seven census facts<span class="kmore">: seniors, renters, older homes, high-rises, low income, recent immigrants and language</span>. The middle of those ten is what I call similar places.</p>
      <div class="kpick" role="group" aria-label="Pick a postal code to see its ten matches"></div><p class="knone" id="k-part"></p>
      ${clear ? `<h3>Why it helps<small>${esc(meta(one).label)}</small></h3>${table(MA, new Set([one.id]), "Here", (x) => x.area, true)}<p class="kwhy">Next to all of Toronto, ${esc(W.listWords(both))} look bad. Next to similar places, only ${esc(W.listWords(odd))} stands out. That tells me where to look first. It does not mean the others are fine.</p>` : ""}
      ${foot(`Blocks are in ward order, not a map. More towers means more homes in high-rises. Areas with several parts are matched part by part.`, "overview")}` }); }
  att.forEach((a) => { const f = F[a.finding], r = W.SC[a.row], focus = a.pins ? areasOf(f) : [r.area], area = focus[0], main = SC[r.measure + ":" + area] || r;
    const hot = new Set([a.row, ...(a.extra_rows || []), ...(f.rows || [])]), rows = W.SCROWS.filter((x) => x.area === area && x.domain === main.domain && W.cellClass(x) !== "few").sort((x, y) => hot.has(y.id) - hot.has(x.id));
    const html = `<h2>${esc(a.headline || f.title)}</h2><p class="klede">${esc(W.resolve(a.line))}</p>${table(rows, hot, area, (x) => meta(x).label + (meta(x).per && !/%/.test(num(x, x.value)) ? ", " + meta(x).per : ""))}
      <div class="ktwo">${across(main.measure, focus)}${trend(main.measure, focus)}</div>${foot(W.resolve(a.affects || "") + (a.pins ? " Pins are spread evenly and do not mark real places." : ""), "f-" + a.finding)}`;
    if (a.pins) steps.push({ kind: "pins", card: 1, focus, pins: a.pins.filter((p) => W.AREAS.includes(p.area)).map((p) => ({ area: p.area, seen: int(p.seen), expected: int(p.expected) })), html });
    else steps.push({ kind: "pair", card: 1, focus: [r.area], pair: [Math.round(Math.min(100, r.value)), Math.round(Math.min(100, r.expected)), r.area, W.plainVal(r, r.value), W.plainVal(r, r.expected)], html }); });
  steps.push({ kind: "good", card: 1, html: `<h2>${W.cap(W.word(good.length))} things going well</h2><p class="klede">The same test also shows where Ward 24 does better than similar places.</p>${good.map((g) => { const f = F[g.finding], rows = (f.rows || []).map((id) => SC[id]).filter(Boolean); return rows.length ? `<h3>${esc(g.headline || f.title)}${meta(rows[0]).per ? `<small><span class="kwhat">${esc(meta(rows[0]).label)}, </span>${esc(meta(rows[0]).per)}</small>` : ""}</h3>${table(rows, new Set(rows.map((x) => x.id)), "Here", (x) => x.area).replace('<div class="ktbl">', '<div class="ktbl kslim">')}` : ""; }).join("").replace(/<p class="kkey">.*?<\/p>/g, (m, o, all) => (all.indexOf(m) === o ? m : ""))}${foot("On the model, trees grow in the areas with more tree cover. Houses and trees are decorative.", "strengths")}` });

  $("#c-main").innerHTML = `
  <section class="scrolly" id="c-top" style="height:${steps.length * 100}svh"><div class="pinned"><div class="scene" id="c-scene" role="img" aria-label="A model of Ward 24 that changes with each step of the story."></div>
    <div class="caps">${steps.map((st, i) => `<div class="capn${st.card ? " kcard" : ""}" data-k="${i}" ${i ? "hidden" : ""}>${st.html}</div>`).join("")}</div>
    <div class="count s" id="c-count"></div><div class="rail" aria-hidden="true"><i id="c-rail"></i></div><div class="place s">Scarborough-Guildwood, from public data</div><button type="button" class="next cue" data-next><span id="c-next">Keep scrolling</span><svg viewBox="0 0 12 16" width="12" height="16" aria-hidden="true"><path d="M6 1v13M1 9l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.4"/></svg></button></div></section>
  <section class="talk"><div class="wash"></div>
    <h2>${esc(N.title || "")}</h2>
    <div class="note"><div class="say">${(N.why || []).map((p) => `<p>${esc(p)}</p>`).join("")}<h3>${esc(N.found_title || "")}</h3>${(N.found || []).map((p) => `<p>${esc(p)}</p>`).join("")}<p class="sign s">${esc(N.sign || "")}</p></div>
      <div class="asks"><h3>${esc(N.help_title || "")}</h3><p>${esc(N.help_intro || "")}</p>${(N.help || []).map((h, k) => `<div class="ask"><span class="s">${k + 1}</span><div><b>${esc(h.t)}</b><p>${esc(h.d)}</p></div></div>`).join("")}</div></div>
    <div class="reach"><a class="mail" href="#" data-ev="overview">See all the evidence</a><p class="s">${esc(B.method || "")}</p></div>
  </section>`;

  const model = buildScene($("#c-scene"), T, steps, J), sec = $(".scrolly"), pinned = $(".pinned"), caps = $$(".capn"), talk = $(".talk"), last = steps.length - 1;
  // the postal codes on the matching card follow the model, and picking one stops the tour
  const picks = $(".kpick");
  if (picks) { const mt = J.steps.find((x) => x.kind === "match"), card = picks.closest(".capn"), tell = (a) => { const S = mt.sets[a];
      $$("button", picks).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.a === a))); $$(".ktr:not(.kth)", card).forEach((r) => r.classList.toggle("khot", $(".klb", r).textContent === a));
      $("#k-part").textContent = `Showing ${S.part}${S.parts > 1 ? `, the largest of ${a}'s ${S.parts} parts` : ""}.${W.SC["crowding:" + a] ? "" : ` ${a} has too few renter homes for the numbers below.`}`; };
    picks.innerHTML = model.tour.map((a) => `<button type="button" data-a="${a}">${a}</button>`).join("");
    picks.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) model.pick(b.dataset.a); }); model.onArea(tell); tell(mt.focus[0]); }
  let cur = -1;
  function show(k) { if (k === cur) return; cur = k; model.set(k); caps.forEach((c, i) => (c.hidden = i !== k)); $("#c-count").textContent = `${k + 1} / ${steps.length}`;
    $("#c-rail").style.transform = `scaleY(${k / last})`; pinned.classList.toggle("held", k < last);
    pinned.classList.toggle("first", !k); $("#c-next").textContent = k < last ? "Keep scrolling" : "Why I made this"; }

  // ---- one scroll, one step. The section is pinned, so moving the page under it is not seen: the page is only parked at the step's place.
  const spotOf = (k) => (k ? Math.round(sec.offsetTop + k * innerHeight) : 0), where = () => (scrollY - sec.offsetTop) / innerHeight, off = () => $("#view-brief").hidden;
  const park = () => { const y = spotOf(cur); if (Math.abs(scrollY - y) > 1) scrollTo({ top: y, behavior: "instant" }); };
  const go = (k) => { show(Math.max(0, Math.min(last, k))); park(); };
  const inNote = () => scrollY > spotOf(last) + 2;
  const REST = 850, rest = () => (steps[cur].kind === "match" ? 1700 : REST);                                 // milliseconds before a new scroll counts: the move is nearly done by then
  let took = -1e9, seen = -1e9, low = 0, hand = -1e9, leaving = false, arriving = false, finger = false, idle = 0;
  function fresh(size) {                            // is this wheel event a new push, or the glide left over from the last one?
    const now = performance.now(), gap = now - seen, since = now - took; seen = now;
    const ok = since > rest() && (gap > 150 || size > low * 1.6 + 8 || (since > rest() + 650 && size >= 50)); low = ok || since <= rest() ? size : Math.min(low, size); if (ok) took = now; return ok;
  }
  addEventListener("wheel", (e) => {
    if (off() || e.ctrlKey || !e.deltaY) return; hand = performance.now(); if (inNote()) { seen = hand; return; }
    const dir = Math.sign(e.deltaY), size = Math.abs(e.deltaY) * (e.deltaMode ? 33 : 1);
    if (leaving && dir > 0) return; leaving = false;                                // on the way down to the note
    if (e.cancelable) e.preventDefault();
    if (arriving) { arriving = false; took = seen = hand; low = size; return park(); }   // back up from the note: stop at the last step first
    if (!fresh(size)) return;
    if (cur === last && dir > 0) { leaving = true; scrollBy({ top: e.deltaY * (e.deltaMode ? 33 : 1), behavior: "instant" }); } else go(cur + dir);
  }, { passive: false });
  let y0 = 0, used = false;
  pinned.addEventListener("touchstart", (e) => { finger = true; used = e.touches.length > 1; y0 = e.touches[0].clientY; }, { passive: true });
  pinned.addEventListener("touchmove", (e) => { hand = performance.now(); if (used || cur === last) return; const d = y0 - e.touches[0].clientY; if (Math.abs(d) > 28) { used = true; go(cur + Math.sign(d)); } }, { passive: true });
  addEventListener("keydown", (e) => {
    if (off() || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "Home") { e.preventDefault(); return go(0); } if (inNote()) return;
    const space = e.key === " ", d = e.key === "ArrowDown" || e.key === "PageDown" || (space && !e.shiftKey) ? 1 : e.key === "ArrowUp" || e.key === "PageUp" || space ? -1 : 0;
    if (!d || (space && e.target.closest("a,button")) || (cur === last && d > 0)) return; e.preventDefault(); if (!e.repeat) go(cur + d);
  });
  $("#ms-start").addEventListener("click", (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); if (off()) W.showView("brief"); go(0); });
  $$("[data-next]").forEach((b) => b.addEventListener("click", () => { if (cur < last) return go(cur + 1); hand = -1e9; scrollTo({ top: talk.offsetTop - $(".ms-head").offsetHeight, behavior: calm ? "instant" : "smooth" }); }));

  const settle = () => { if (off()) return; if (!inNote()) { park(); leaving = false; } arriving = inNote(); finger = false; };
  const onScroll = () => { if (off()) return; const v = where(), mine = finger || performance.now() - hand < 400;
    if (inNote()) { arriving = true; show(last); }
    else if (cur < 0 || Math.abs(scrollY - spotOf(cur)) > 2) {                       // moved by a finger, the scroll bar or a jump
      if (arriving && mine) show(last);
      else if (finger) { if (cur === last && v < last - 0.05) show(last - 1); }
      else show(Math.max(0, Math.min(last, Math.round(v)))); }
    clearTimeout(idle); idle = setTimeout(settle, 160);
    talk.style.setProperty("--p", calm ? 1 : Math.max(0, Math.min(1, (innerHeight - talk.getBoundingClientRect().top) / (innerHeight * 0.6))).toFixed(3)); };
  addEventListener("scroll", onScroll, { passive: true }); addEventListener("resize", () => { if (!off() && cur < last) park(); onScroll(); }); onScroll();

  $("#view-brief").addEventListener("click", (e) => {
    const t = e.target.closest("[data-ev],[data-copy]"); if (!t) return;
    if (t.dataset.ev) { e.preventDefault(); return W.showView("full", t.dataset.ev); }
    if (t.dataset.copy) { try { navigator.clipboard.writeText(t.dataset.copy).then(() => { t.textContent = "Copied"; setTimeout(() => (t.textContent = "Copy"), 1500); }, () => {}); } catch (err) { /* no clipboard */ } }
  });
}

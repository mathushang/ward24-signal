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
const LEAVE = 0.12, MOVE = 0.95, LAND = 0.45;     // seconds to clear a step, travel to the next one, and light it up
const frameInfo = fetch(MODEL + "frame.json").then((r) => r.json());
const picture = (src) => fetch(MODEL + src).then((r) => { if (!r.ok) throw new Error(src); return r.blob(); });
function buildScene(el, T, steps, J) {
  const cv = document.createElement("canvas"), g = cv.getContext("2d"), AR = J.size[1] / J.size[0], N = J.between + 1; el.prepend(cv);
  // the renders fit this story only if they were made for the same steps
  const same = J.steps.length === steps.length && J.steps.every((a, k) => a.kind === steps[k].kind && String(a.focus || "") === String(steps[k].focus || ""));
  const caps = $$(".capn"), rests = J.steps.length - 1;
  let dpr = 1, size = "", view = [], s = 0, target = 0, pace = 1, before = 0, dirty = true;

  // ---- frames: the first picture, then the other rests, then the moves from coarse to fine
  const blobs = new Map(), maps = new Map(), busy = new Set(); let queue = [], running = 0, epoch = 0;
  const name = (i) => (i % N === 0 ? `hold-${i / N}` : `f-${Math.floor(i / N)}-${String(i % N).padStart(2, "0")}`);
  const have = new Set(J.have.map(([k, i]) => k * N + i)); for (let k = 0; k <= rests; k++) have.add(k * N);
  const all = [...have], rank = (i) => (i === 0 ? 0 : i % N === 0 ? 1 : i % 4 === 0 ? 2 : i % 2 === 0 ? 3 : 4);
  function load() {
    const mine = ++epoch; blobs.clear(); maps.forEach((m) => m.close()); maps.clear(); busy.clear(); running = 0; queue = [...all].sort((a, b) => rank(a) - rank(b) || a - b);
    const next = () => { while (mine === epoch && queue.length && running < (blobs.size ? 6 : 1)) { const i = queue.splice(soonest(), 1)[0]; running++;
      picture(`${size}/${name(i)}.webp`).then((b) => { if (mine === epoch) { blobs.set(i, b); dirty = true; } }, () => {}).finally(() => { if (mine === epoch) { running--; next(); } }); } };
    next();
  }
  // a move the reader is about to see jumps the queue
  function soonest() { if (target === s) return 0; const a = Math.min(s, target) * N, b = Math.max(s, target) * N; return Math.max(0, queue.findIndex((q) => q >= a && q <= b)); }
  const spot = (v) => { const k = Math.min(rests, Math.floor(v)); return Math.min(rests, k + clamp((v - k - HOLDS) / (1 - 2 * HOLDS))) * N; };
  function decode(i) { if (maps.has(i) || busy.has(i)) return; busy.add(i); const mine = epoch;
    createImageBitmap(blobs.get(i)).then((m) => { if (mine !== epoch) return m.close(); busy.delete(i); maps.set(i, m); dirty = true; }, () => busy.delete(i)); }
  function around(p) {                            // keep only the pictures coming up decoded: they are large in memory
    const q = p + Math.sign(target - s) * 7, far = (a, b) => Math.abs(a - q) - Math.abs(b - q); [...blobs.keys()].sort(far).slice(0, 18).forEach(decode);
    if (maps.size > 30) [...maps.keys()].sort(far).slice(30).forEach((i) => { maps.get(i).close(); maps.delete(i); });
  }

  // ---- what the data adds on top of the frames
  const img = (src) => { const i = new Image(); i.onload = () => (dirty = true); i.src = MODEL + src; return i; }, ready = (i) => i && i.complete && i.naturalWidth;
  const lit = {}, pin = {}, tags = [], pinsAt = {};
  const orders = [5, 23].map((seed) => { const o = Array.from({ length: 100 }, (_, i) => i), R = rnd(seed); for (let i = 99; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } return o; });
  function tag(k, p, cls, html) { const d = document.createElement("div"); d.className = "tag " + cls; d.innerHTML = html; d.hidden = true; el.appendChild(d); tags.push({ k, p, d }); }
  if (same) J.steps.forEach((a, k) => { const st = steps[k];
    if (a.tags && a.kind === "gaps") Object.entries(a.tags).forEach(([area, p]) => tag(k, p, "pin", `${esc(area)}<b>${(T.by[area] || {}).bad || 0}</b>`));
    if (st.pair) { lit[k] = img(`lit-${k}.webp`); tag(k, a.tags[0], "pin over l", `${esc(st.pair[2])}<b>${esc(st.pair[3])}</b>`); tag(k, a.tags[1], "pin over r", `Similar places<b>${esc(st.pair[4])}</b>`); }
    if (st.pins) { ["pearl", "lime", "shadow"].forEach((n) => (pin[n] = img(`pin-${n}.webp`)));   // pale up to the expected number, lime for the ones beyond it
      pinsAt[k] = st.pins.flatMap((q) => a.pins[q.area].slice(0, q.seen).map((p, i) => ({ p, lime: i >= q.expected, t: i / q.seen }))).sort((x, y) => x.p[1] - y.p[1]); } });

  // ---- layout: at each rest the subject sits in the part of the panel that the card leaves free
  function fit() {
    const w = el.clientWidth, h = el.clientHeight, wide = innerWidth > 1000; if (!w || !h) return; dpr = Math.min(devicePixelRatio || 1, 2);
    let cap = 0; const b = el.getBoundingClientRect(), low = parseFloat(getComputedStyle($(".caps")).paddingBottom) || 0;
    view = J.steps.map((st, k) => {
      const c = caps[same ? k : 0], off = c.hidden; c.hidden = false; const top = h - low - c.offsetHeight, right = c.getBoundingClientRect().right - b.left; c.hidden = off;
      const head = st.kind === "pair" ? (wide ? 70 : 44) : wide ? 20 : 8, box = st.box, x0 = wide ? Math.min(right, w * 0.5) + 20 : 10, x1 = wide ? w - 64 : w - 10, y0 = head, y1 = wide ? h - 20 : Math.max(y0 + 90, top - 8);
      let f = Math.min((x1 - x0) / (box[2] - box[0]), (y1 - y0) / ((box[3] - box[1]) * AR)); if (!k) cap = f * 1.06; f = Math.min(f, st.kind === "pair" ? Math.max(cap, (h * 1.12) / AR) : cap);
      return [(x0 + x1) / 2 - ((box[0] + box[2]) / 2) * f, (y0 + y1) / 2 - ((box[1] + box[3]) / 2) * f * AR, f]; });
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); dirty = true;
    const z = wide || Math.max(...view.map((v) => v[2])) * dpr > 1100 ? "l" : "s"; if (z !== size) { size = z; load(); }
  }

  function draw() {
    if (!view.length) return;
    const v = same ? s : 0, p = spot(v), k0 = Math.min(rests, Math.floor(p / N)), e = smooth(p / N - k0), B = view[Math.min(rests, k0 + 1)], [ox, oy, f] = view[k0].map((a, i) => a + (B[i] - a) * e), fh = f * AR;
    around(p); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.imageSmoothingQuality = "high";
    let lo = -1, hi = -1; maps.forEach((_, i) => { if (i <= p && i > lo) lo = i; if (i >= p && (hi < 0 || i < hi)) hi = i; });
    if (lo < 0) lo = hi; if (hi < 0) hi = lo; if (lo < 0) return;
    g.drawImage(maps.get(lo), ox, oy, f, fh); if (hi !== lo && p > lo) { g.globalAlpha = (p - lo) / (hi - lo); g.drawImage(maps.get(hi), ox, oy, f, fh); g.globalAlpha = 1; }
    // melt the picture into the panel so its edge never shows
    const d = f * 0.09; g.globalCompositeOperation = "destination-out";
    [[0, 0, 1, 0], [1, 0, -1, 0], [0, 0, 0, 1], [0, 1, 0, -1]].forEach(([x, y, dx, dy]) => { const X = ox + x * f, Y = oy + y * fh, m = g.createLinearGradient(X, Y, X + dx * d, Y + dy * d); for (let i = 0; i <= 6; i++) m.addColorStop(i / 6, `rgba(0,0,0,${1 - smooth(i / 6)})`);
      g.fillStyle = m; g.fillRect(dx ? Math.min(X - dx, X + dx * d) : ox - 1, dy ? Math.min(Y - dy, Y + dy * d) : oy - 1, dx ? d + 1 : f + 2, dy ? d + 1 : fh + 2); });
    g.globalCompositeOperation = "source-over";
    const k = Math.round(v), on = same ? clamp((HOLDS - Math.abs(v - k)) / (HOLDS * 0.8)) : 0, st = steps[k], a = J.steps[k];
    if (on && st.pair && ready(lit[k])) { const pr = smooth(on * 1.1), r = a.lit; g.save(); g.beginPath();
      a.windows.forEach((ws, t) => { const n = Math.round(st.pair[t] * pr); for (let i = 0; i < n; i++) { const q = ws[orders[t][i]]; for (let c = 0; c < 8; c += 2) g[c ? "lineTo" : "moveTo"](ox + q[c] * f, oy + q[c + 1] * fh); g.closePath(); } });
      g.clip(); g.drawImage(lit[k], ox + r[0] * f, oy + r[1] * fh, (r[2] - r[0]) * f, (r[3] - r[1]) * fh); g.restore(); }
    if (on && pinsAt[k] && ready(pin.lime) && ready(pin.pearl) && ready(pin.shadow)) { const b = J.pin, go = (o) => smooth(clamp(on * 1.9 - o.t * 0.9));
      const put = (im, q, up) => g.drawImage(im, ox + (q[0] + b[0] * q[2]) * f, oy + (q[1] + b[1] * q[2]) * fh - up, (b[2] - b[0]) * q[2] * f, (b[3] - b[1]) * q[2] * fh);
      pinsAt[k].forEach((o) => { g.globalAlpha = go(o) * 0.5; put(pin.shadow, o.p, 0); }); pinsAt[k].forEach((o) => { const t = go(o); g.globalAlpha = Math.min(1, t * 2.5); put(o.lime ? pin.lime : pin.pearl, o.p, (1 - t) * fh * 0.12); }); g.globalAlpha = 1; }
    tags.forEach((t) => { t.d.hidden = t.k !== k || on < 0.35; if (!t.d.hidden) { t.d.style.left = ox + t.p[0] * f + "px"; t.d.style.top = oy + t.p[1] * fh + "px"; } });
  }
  new ResizeObserver(fit).observe(el); if (document.fonts) document.fonts.ready.then(fit);
  let vis = true; new IntersectionObserver((es) => { vis = es[es.length - 1].isIntersecting; if (!vis) { s = target; dirty = true; } }).observe(el);
  // time, not scroll distance, carries the model to the chosen step, so it never stops part of the way
  function advance(dt) {
    const d = target - s, dir = Math.sign(d); if (calm) { s = target; return; }
    const at = s - Math.floor(s), gone = dir > 0 ? at : (1 - at) % 1, rate = gone < HOLDS - 1e-6 ? HOLDS / LEAVE : gone < 1 - HOLDS - 1e-6 ? (1 - 2 * HOLDS) / MOVE : HOLDS / LAND, step = rate * pace * dt;
    s = Math.abs(d) <= step ? target : s + dir * step;
  }
  const loop = (now) => { const dt = Math.min(0.05, (now - before) / 1000 || 0); before = now;
    if (vis && !$("#view-brief").hidden) { if (s !== target) { advance(dt); dirty = true; } if (dirty) { dirty = false; draw(); } } requestAnimationFrame(loop); }; requestAnimationFrame(loop);
  return { set: (k) => { if (k !== target) { target = k; pace = Math.max(1, Math.abs(k - s)); } } };
}

// ------------------------------------------------------------------ page
async function init() {
  W = window.W24; const J = await frameInfo;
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
  const stale = W.AREAS.some((a) => ((T.by[a] || {}).bad || 0) !== (J.trail[a] || 0));   // the renders carry the counts they were made with
  const steps = [{ kind: "intro", html: `<h1>Ward 24 Signal</h1><p>Most of the ward keeps pace with similar places. ${esc(things)}</p>` },
    { kind: "gaps", card: 1, html: `<h2>${T.n.bad} of ${T.rows.length} results trail similar Toronto neighbourhoods</h2><p class="klede">Each result is one measure in one postal area, compared with the ten most similar areas elsewhere in the city. ${esc(dl[0][0])} and ${esc(dl[1][0].toLowerCase())} hold ${dl[0][1].bad + dl[1][1].bad} of the ${T.n.bad}.</p>
      <p class="kkey"><i></i>trail<u class="m"></u>match<s class="g"></s>beat</p><div class="ktbl kstack"><div class="ktr kth"><span></span><span></span><b>Trail</b><b>Match</b><b>Beat</b></div>${dl.map(([d, c]) => `<div class="ktr${c.bad ? " khot" : ""}"><span class="klb">${esc(d)}</span><span class="kseg">${["bad", "flat", "good"].map((k) => (c[k] ? `<i class="${k}" style="width:${((c[k] / dmax) * 100).toFixed(1)}%"></i>` : "")).join("")}</span><b>${c.bad}</b><span>${c.flat}</span><span>${c.good}</span></div>`).join("")}</div>
      ${foot(`On the model, each layer under a postal area is one result that trails.${stale ? " The heights are from an earlier data refresh; the numbers are current." : ""} Houses and trees are decorative.`, "overview")}` }];
  att.forEach((a) => { const f = F[a.finding], r = W.SC[a.row], focus = a.pins ? areasOf(f) : [r.area], area = focus[0], main = SC[r.measure + ":" + area] || r;
    const hot = new Set([a.row, ...(a.extra_rows || []), ...(f.rows || [])]), rows = W.SCROWS.filter((x) => x.area === area && x.domain === main.domain && W.cellClass(x) !== "few").sort((x, y) => hot.has(y.id) - hot.has(x.id));
    const html = `<h2>${esc(a.headline || f.title)}</h2><p class="klede">${esc(W.resolve(a.line))}</p>${table(rows, hot, area, (x) => meta(x).label + (meta(x).per && !/%/.test(num(x, x.value)) ? ", " + meta(x).per : ""))}
      <div class="ktwo">${across(main.measure, focus)}${trend(main.measure, focus)}</div>${foot(W.resolve(a.affects || "") + (a.pins ? " Pins are spread evenly and do not mark real places." : ""), "f-" + a.finding)}`;
    if (a.pins) steps.push({ kind: "pins", card: 1, focus, pins: a.pins.filter((p) => W.AREAS.includes(p.area)).map((p) => ({ area: p.area, seen: int(p.seen), expected: int(p.expected) })), html });
    else steps.push({ kind: "pair", card: 1, focus: [r.area], pair: [Math.round(Math.min(100, r.value)), Math.round(Math.min(100, r.expected)), r.area, W.plainVal(r, r.value), W.plainVal(r, r.expected)], html }); });
  steps.push({ kind: "good", card: 1, html: `<h2>${W.cap(W.word(good.length))} things going well</h2><p class="klede">The same test also shows where Ward 24 does better than similar places.</p>${good.map((g) => { const f = F[g.finding], rows = (f.rows || []).map((id) => SC[id]).filter(Boolean); return rows.length ? `<h3>${esc(g.headline || f.title)}${meta(rows[0]).per ? `<small>${esc(meta(rows[0]).label)}, ${esc(meta(rows[0]).per)}</small>` : ""}</h3>${table(rows, new Set(rows.map((x) => x.id)), "Here", (x) => x.area).replace('<div class="ktbl">', '<div class="ktbl kslim">')}` : ""; }).join("").replace(/<p class="kkey">.*?<\/p>/g, (m, o, all) => (all.indexOf(m) === o ? m : ""))}${foot("On the model, trees grow in the areas with more tree cover. Houses and trees are decorative.", "strengths")}` });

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

  const model = buildScene($("#c-scene"), T, steps, J), sec = $(".scrolly"), pinned = $(".pinned"), caps = $$(".capn"), talk = $(".talk"), last = steps.length - 1;
  let cur = -1;
  function show(k) { if (k === cur) return; cur = k; model.set(k); caps.forEach((c, i) => (c.hidden = i !== k)); $("#c-count").textContent = `${k + 1} / ${steps.length}`;
    $("#c-rail").style.transform = `scaleY(${k / last})`; pinned.classList.toggle("held", k < last); }

  // ---- one scroll, one step. The section is pinned, so moving the page under it is not seen: the page is only parked at the step's place.
  const spotOf = (k) => (k ? Math.round(sec.offsetTop + k * innerHeight) : 0), where = () => (scrollY - sec.offsetTop) / innerHeight, off = () => $("#view-brief").hidden;
  const park = () => { const y = spotOf(cur); if (Math.abs(scrollY - y) > 1) scrollTo({ top: y, behavior: "instant" }); };
  const go = (k) => { show(Math.max(0, Math.min(last, k))); park(); };
  const inNote = () => scrollY > spotOf(last) + 2;
  const REST = 850;                                 // milliseconds before a new scroll counts: the move is nearly done by then
  let took = -1e9, seen = -1e9, low = 0, hand = -1e9, leaving = false, arriving = false, finger = false, idle = 0;
  function fresh(size) {                            // is this wheel event a new push, or the glide left over from the last one?
    const now = performance.now(), gap = now - seen, since = now - took; seen = now;
    const ok = since > REST && (gap > 150 || size > low * 1.6 + 8 || (since > 1500 && size >= 50)); low = ok || since <= REST ? size : Math.min(low, size); if (ok) took = now; return ok;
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
  $("#view-brief .top a").addEventListener("click", (e) => { e.preventDefault(); go(0); });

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
    const t = e.target.closest("[data-ev],[data-copy],#m-full"); if (!t) return;
    if (t.id === "m-full") { e.preventDefault(); return W.showView("full"); }
    if (t.dataset.ev) { e.preventDefault(); return W.showView("full", t.dataset.ev); }
    if (t.dataset.copy) { try { navigator.clipboard.writeText(t.dataset.copy).then(() => { t.textContent = "Copied"; setTimeout(() => (t.textContent = "Copy"), 1500); }, () => {}); } catch (err) { /* no clipboard */ } }
  });
}

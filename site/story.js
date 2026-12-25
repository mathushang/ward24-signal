/* Ward 24 Signal, story view. A guided, animated walk through the findings with the ward map as the stage,
   plus an "explore an area" mode. Every number is read from data/*.json through window.W24 (set by app.js). */
(function () {
  "use strict";
  const RM = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const NS = "http://www.w3.org/2000/svg";
  let W, CTX, MAP, steps = [], cur = 0, mode = "story", exploreArea = "M1J";

  document.addEventListener("w24", () => init().catch((e) => console.error(e)));

  // ---------------------------------------------------------------- map stage (plain SVG, so it can animate)
  function buildMap(geo) {
    const [areas, ward, roads] = geo, svg = $("#s-svg"), box = $("#s-map"), labels = $("#s-labels");
    const lat0 = 43.76, S = 10000, kx = Math.cos((lat0 * Math.PI) / 180) * S;
    const P = (c) => [(c[0] + 79.3) * kx, (lat0 - c[1]) * S + 400];
    const ring = (r) => "M" + r.map((c) => P(c).map((v) => v.toFixed(1)).join(",")).join("L");
    const d = (g) => g.type === "Polygon" ? g.coordinates.map(ring).join("Z") + "Z"
      : g.type === "MultiPolygon" ? g.coordinates.map((p) => p.map(ring).join("Z") + "Z").join("")
      : g.type === "LineString" ? ring(g.coordinates) : g.type === "MultiLineString" ? g.coordinates.map(ring).join("") : "";
    const bbox = {}, flat = (g) => g.type === "Polygon" ? g.coordinates.flat() : g.coordinates.flat(2);
    const grow = (b, pts) => { pts.forEach((c) => { const p = P(c); b[0] = Math.min(b[0], p[0]); b[1] = Math.min(b[1], p[1]); b[2] = Math.max(b[2], p[0]); b[3] = Math.max(b[3], p[1]); }); return b; };
    const el = (n, a) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); return e; };
    const gA = el("g", {}), gR = el("g", { class: "roads" }), gW = el("g", {});
    const paths = {}, lab = {}, pts = {};
    areas.features.forEach((f) => {
      const a = f.properties.area;
      bbox[a] = grow(bbox[a] || [1e9, 1e9, -1e9, -1e9], flat(f.geometry));
      const p = el("path", { d: d(f.geometry), class: "area", "data-area": a, tabindex: "0", role: "button", "aria-label": "Explore " + a });
      (paths[a] = paths[a] || []).push(p); gA.appendChild(p);
      pts[a] = P([f.properties.label_lon, f.properties.label_lat]);
    });
    roads.features.forEach((f) => { if (/LineString/.test(f.geometry.type)) gR.appendChild(el("path", { d: d(f.geometry), class: f.properties.kind })); });
    const wb = [1e9, 1e9, -1e9, -1e9];
    ward.features.forEach((f) => { grow(wb, flat(f.geometry)); gW.appendChild(el("path", { d: d(f.geometry), class: "ward", pathLength: "1" })); });
    svg.append(gA, gR, gW);
    Object.keys(paths).forEach((a) => { const e = document.createElement("button"); e.className = "mlab"; e.dataset.area = a; e.textContent = a; labels.appendChild(e); lab[a] = e; });
    let vb = null, raf = 0;
    const place = () => { for (const a in lab) { lab[a].style.left = ((pts[a][0] - vb[0]) / vb[2]) * 100 + "%"; lab[a].style.top = ((pts[a][1] - vb[1]) / vb[3]) * 100 + "%"; } };
    const apply = (v) => { vb = v; svg.setAttribute("viewBox", v.map((x) => x.toFixed(1)).join(" ")); place(); };
    function target(list) {
      const b = list && list.length ? list.reduce((u, a) => [Math.min(u[0], bbox[a][0]), Math.min(u[1], bbox[a][1]), Math.max(u[2], bbox[a][2]), Math.max(u[3], bbox[a][3])], [1e9, 1e9, -1e9, -1e9]) : wb;
      const pad = list && list.length ? 0.38 : 0.06, ar = (box.clientWidth || 1) / (box.clientHeight || 1);
      let w = (b[2] - b[0]) * (1 + pad), h = (b[3] - b[1]) * (1 + pad);
      if (w / h < ar) w = h * ar; else h = w / ar;
      return [(b[0] + b[2]) / 2 - w / 2, (b[1] + b[3]) / 2 - h / 2, w, h];
    }
    let last = null;
    function focus(list, instant) {
      last = list; const to = target(list); cancelAnimationFrame(raf);
      if (!vb || instant || RM) return apply(to);
      const from = vb.slice(), t0 = performance.now(), D = 900;
      const tick = (t) => { const k = Math.min(1, (t - t0) / D), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; apply(from.map((v, i) => v + (to[i] - v) * e)); if (k < 1) raf = requestAnimationFrame(tick); };
      raf = requestAnimationFrame(tick);
    }
    // state: { M1J: {cls:"hot"|"good"|"sel"|"dim", level:0..1, label:"html"} }
    function state(st) {
      for (const a in paths) {
        const s = (st && st[a]) || {};
        paths[a].forEach((p) => { p.setAttribute("class", "area " + (s.cls || "")); p.style.fillOpacity = s.level != null ? 0.3 + 0.7 * s.level : ""; });
        lab[a].className = "mlab " + (s.cls || "") + (s.label ? " rich" : "");
        lab[a].innerHTML = s.label || a;
      }
    }
    const draw = () => { if (RM) return; $$(".ward", svg).forEach((p) => { p.classList.remove("draw"); void p.getBoundingClientRect(); p.classList.add("draw"); }); };
    const pick = (a) => setMode("explore", a);
    svg.addEventListener("click", (e) => { const a = e.target.dataset && e.target.dataset.area; if (a) pick(a); });
    svg.addEventListener("keydown", (e) => { const a = e.target.dataset && e.target.dataset.area; if (a && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); pick(a); } });
    labels.addEventListener("click", (e) => { const b = e.target.closest(".mlab"); if (b) pick(b.dataset.area); });
    const refit = () => { if (box.clientWidth) focus(last, true); };
    if (window.ResizeObserver) new ResizeObserver(refit).observe(box); else window.addEventListener("resize", refit);
    focus(null, true);
    return { focus, state, draw };
  }

  // ---------------------------------------------------------------- small helpers
  const esc = (s) => W.esc(s);
  const rise = (i) => `class="rise" style="--i:${i}"`;
  const areaList = (f) => f.area.split(",").map((s) => s.trim()).filter((a) => W.AREAS.includes(a));
  const names = (a) => (CTX.names[a] || []).join(", ");
  function countUp(root) {
    $$("[data-n]", root).forEach((el) => {
      const to = +el.dataset.n, f = (v) => Math.round(v).toLocaleString("en-CA");
      if (RM) { el.textContent = f(to); return; }
      const t0 = performance.now(), D = 1100;
      const tick = (t) => { const k = Math.min(1, (t - t0) / D); el.textContent = f(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
    });
  }
  function growBars(root) { requestAnimationFrame(() => requestAnimationFrame(() => $$("[data-w]", root).forEach((b) => (b.style.width = b.dataset.w + "%")))); }
  function tally() {
    const rows = W.SCROWS.filter(W.isStory).filter((r) => W.cellClass(r) !== "few"), n = { bad: 0, good: 0, flat: 0 }, by = {};
    rows.forEach((r) => { let c = W.cellClass(r); if (c === "neutral") c = "flat"; n[c]++; by[r.area] = by[r.area] || { bad: 0, good: 0, flat: 0 }; by[r.area][c]++; });
    return { rows, n, by, total: rows.length, measures: new Set(rows.map((r) => r.measure)).size };
  }
  function bars(id) {
    const r = W.SC[id]; if (!r) return "";
    const c = (r.lenses || {}).city || {}, city = c.city_total != null ? c.city_total : c.city_median;
    const items = [[r.area, r.value, 1], ["Similar places", r.expected, 0]]; if (city != null) items.push(["Toronto", city, 0]);
    const max = Math.max(...items.map((x) => x[1] || 0)) || 1, m = W.rowMeta(id);
    return `<div class="gcmp"><div class="glab">${esc(m.label)}${m.per ? ", " + esc(m.per) : ""}</div>${items.map(([who, v, f]) =>
      `<div class="grow${f ? " focus" : ""}"><span class="who">${esc(who)}</span><span class="gtrack"><span class="gb" data-w="${Math.max(1.5, ((v || 0) / max) * 100).toFixed(1)}"></span></span><span class="gv">${esc(W.plainVal(r, v))}</span></div>`).join("")}</div>`;
  }
  function chips(r) {
    const L = r.lenses || {};
    return `<div class="checks">` + [["twins", "Similar places"], ["city", "All of Toronto"], ["standard", "Official target"], ["trend", "Trend over time"]].map(([k, n], i) => {
      const dir = (L[k] || {}).direction || ""; let cls = "na", t;
      if (dir === "worse") { cls = "bad"; t = k === "trend" ? "▼ Getting worse" : k === "standard" ? "▼ Misses it" : "▼ Worse"; }
      else if (dir === "better") { cls = "good"; t = k === "trend" ? "▲ Improving" : k === "standard" ? "▲ Meets it" : "▲ Better"; }
      else if (dir === "neutral" || dir === "about the same") { cls = "flat"; t = "No clear gap"; }
      else t = k === "standard" ? "No official target" : k === "trend" ? "One year of data" : "Not available";
      return `<div class="check ${cls} pop" style="--i:${i + 6}"><span>${n}</span><b>${t}</b></div>`;
    }).join("") + `</div>`;
  }

  // ---------------------------------------------------------------- story steps
  function buildSteps() {
    const B = W.ED.brief || {}, T = tally(), F = W.ED.findings;
    const att = (B.attention || []).filter((a) => F[a.finding] && W.SC[a.row]);
    const good = (B.going_well || []).filter((g) => F[g.finding]);
    const pop = {}; W.SCROWS.forEach((r) => { if (W.AREAS.includes(r.area) && r.residents_2021) pop[r.area] = r.residents_2021; });
    const residents = Object.values(pop).reduce((a, b) => a + b, 0);
    const things = att.length === 1 ? "One thing stands" : `${W.cap(W.word(att.length))} things stand`;
    const S = [];

    S.push({ short: "Start", cap: "Ward 24, Scarborough-Guildwood. Tap any area to explore it.",
      html: () => `<p class="rise kicker" style="--i:0">${esc(B.kicker || "")}</p>
        <h2 class="rise hero" style="--i:1">Most of Ward 24 keeps pace.<br>${things} out.</h2>
        <p class="rise lead" style="--i:2">An independent look at one Toronto ward, built only from public data, checked against the rest of the city.</p>
        <div class="tiles">
          <div class="tile rise" style="--i:3"><b data-n="${residents}">0</b><span>residents (2021 Census)</span></div>
          <div class="tile rise" style="--i:4"><b data-n="${W.AREAS.length}">0</b><span>postal areas</span></div>
          <div class="tile rise" style="--i:5"><b data-n="${T.measures}">0</b><span>everyday measures</span></div>
          <div class="tile rise" style="--i:6"><b data-n="${CTX.cells.length}">0</b><span>Toronto areas compared</span></div>
        </div>
        <div class="rise cta" style="--i:7"><button class="btn" data-go="next">Start the tour</button><button class="link-btn" data-go="explore">or explore an area</button></div>`,
      enter: () => { MAP.focus(null); MAP.state({}); MAP.draw(); } });

    S.push({ short: "How we compare", cap: "Each Ward 24 area is matched with places like it.",
      html: () => `<p class="rise kicker" style="--i:0">First, a fair comparison</p>
        <h2 ${rise(1)} class="rise">Every area is judged against its 10 closest matches</h2>
        <p class="rise lead" style="--i:2">Comparing a tower neighbourhood with a street of detached homes tells you little. So each area is matched on seven census traits: seniors, renters, building age, high-rises, low income, recent immigrants and language.</p>
        <div class="rise seg" style="--i:3" id="tw-seg">${Object.keys(CTX.twins).map((a, i) => `<button data-a="${a}" aria-pressed="${i === 3 || (i === 0 && !CTX.twins.M1J)}">${a}</button>`).join("")}</div>
        <div class="rise twins" style="--i:4"><svg id="tw-svg" role="img" aria-label="Toronto areas grouped by ward, with the selected area's ten closest matches highlighted"></svg></div>
        <p class="rise note" style="--i:5" id="tw-note"></p>`,
      enter: (root) => { MAP.focus(null); twins(root); } });

    S.push({ short: "Scoreboard", cap: "Number of results where each area trails similar places.",
      html: () => `<p class="rise kicker" style="--i:0">${T.total} results: ${T.measures} measures across ${W.word(W.AREAS.length)} areas</p>
        <h2 ${rise(1)} class="rise">${T.n.good + T.n.flat > T.n.bad ? "Most results match or beat similar places" : "Ward 24 trails similar places on many results"}</h2>
        <div class="score" id="sb">${[["good", "▲ Better", T.n.good], ["flat", "About the same", T.n.flat], ["bad", "▼ Behind", T.n.bad]].map(([c, l, n]) =>
          `<div class="scol ${c}"><div class="snum"><b data-n="${n}">0</b><span>${l}</span></div><div class="sdots">${"<i></i>".repeat(n)}</div></div>`).join("")}</div>
        <p class="rise lead" style="--i:8">Each dot is one measure in one area. The ${T.n.bad} behind are not spread evenly, as the map shows. The next steps cover the ones that matter most.</p>`,
      enter: (root) => {
        const max = Math.max(...W.AREAS.map((a) => (T.by[a] || {}).bad || 0)) || 1, st = {};
        W.AREAS.forEach((a) => { const b = (T.by[a] || {}).bad || 0; st[a] = { cls: b ? "hot" : "", level: b / max, label: `<b>${b}</b>${a}` }; });
        MAP.focus(null); MAP.state(st); flyDots(root);
      } });

    att.forEach((a, i) => {
      const f = F[a.finding], r = W.SC[a.row], list = areaList(f), q = (f.suggestions || [])[a.ask || 0];
      S.push({ short: `${a.topic} · ${f.area}`, cap: list.map((x) => `${x}: ${names(x)}`).join(" · "),
        html: () => `<div class="rise tagline" style="--i:0"><span class="num-badge">${i + 1}</span><span class="pill ${a.tier === "On watch" ? "flat" : "bad"}">${esc(a.tier || "")}</span><span class="pill area">${esc(a.topic)} · ${esc(f.area)}</span></div>
          <h2 ${rise(1)} class="rise">${esc(a.headline || f.title)}</h2>
          <p class="rise lead" style="--i:2">${esc(W.resolve(a.line || f.short))}</p>
          <div ${rise(3)} class="rise">${[a.row].concat(a.extra_rows || []).map(bars).join("")}</div>
          <p class="rise sub" style="--i:5">How sure are we? ${esc(W.checksText(r))}${a.sure_note ? " " + esc(a.sure_note) : ""}.</p>
          ${chips(r)}
          <dl class="facts">
            ${a.affects ? `<div ${rise(10)} class="rise"><dt>Who it affects</dt><dd>${esc(W.resolve(a.affects))}</dd></div>` : ""}
            ${f.owner ? `<div ${rise(11)} class="rise"><dt>Who is responsible</dt><dd>${esc(a.owner_short || f.owner.text)} <a href="${esc(f.owner.url)}">Source</a></dd></div>` : ""}
          </dl>
          ${q ? `<div class="rise ask" style="--i:12"><span>A question worth asking</span><p>${esc(q)}</p></div>` : ""}
          <div class="rise cta" style="--i:13"><button class="link-btn" data-ev="f-${esc(a.finding)}">See the evidence</button></div>`,
        enter: () => { const st = {}; W.AREAS.forEach((x) => (st[x] = list.includes(x) ? { cls: "hot", label: `<b>${i + 1}</b>${x}` } : { cls: "dim" })); MAP.state(st); MAP.focus(list); } });
    });

    S.push({ short: "Going well", cap: "Areas that do better than similar places on the selected card.",
      html: () => `<p class="rise kicker" style="--i:0">It is not all gaps</p>
        <h2 ${rise(1)} class="rise">${W.cap(W.word(good.length))} things Ward 24 does better than similar places</h2>
        <div class="wins">${good.map((g, i) => { const f = F[g.finding]; return `<button class="win rise" style="--i:${i + 2}" data-areas="${esc(areaList(f).join(","))}" data-ev="f-${esc(g.finding)}">
          <span class="pill good">▲ Better</span><span class="pill area">${esc(f.area)}</span><b>${esc(g.headline || f.title)}</b><span class="wt">${esc(W.resolve(f.short))}</span></button>`; }).join("")}</div>
        <p class="rise note" style="--i:6">Point at a card to see where. Tap it for the evidence.</p>`,
      enter: (root) => {
        const show = (list) => { const st = {}; W.AREAS.forEach((x) => (st[x] = list.includes(x) ? { cls: "good" } : { cls: "dim" })); MAP.state(st); };
        const all = Array.from(new Set(good.flatMap((g) => areaList(F[g.finding]))));
        MAP.focus(null); show(all);
        $$(".win", root).forEach((b) => { const l = b.dataset.areas.split(","); ["mouseenter", "focus"].forEach((ev) => b.addEventListener(ev, () => show(l))); ["mouseleave", "blur"].forEach((ev) => b.addEventListener(ev, () => show(all))); });
      } });

    S.push({ short: "Use it", cap: "Tap any area to see everything we found there.",
      html: () => `<p class="rise kicker" style="--i:0">What this is for</p>
        <h2 ${rise(1)} class="rise">${W.cap(W.word(att.length))} questions worth asking</h2>
        <div class="qs">${att.map((a, i) => { const f = F[a.finding], q = (f.suggestions || [])[a.ask || 0]; return q ? `<div class="q rise" style="--i:${i + 2}"><span class="num-badge">${i + 1}</span><div><span class="qto">${esc(a.owner_short || (f.owner || {}).text || "")}</span><p>${esc(q)}</p></div><button class="link-btn" data-copy="${esc(q)}">Copy</button></div>` : ""; }).join("")}</div>
        <div class="rise cta" style="--i:6"><button class="btn" data-go="explore">Explore an area</button><button class="link-btn" data-go="full">See the full evidence</button></div>
        <p class="rise note" style="--i:7">${esc(B.method || "")} ${esc(B.priority_note || "")}</p>`,
      enter: () => { MAP.focus(null); const st = {}; att.forEach((a, i) => areaList(F[a.finding]).forEach((x) => { if (!st[x]) st[x] = { cls: "hot", label: `<b>${i + 1}</b>${x}` }; })); MAP.state(st); } });
    return S;
  }

  // twins: every Toronto area as a dot, grouped by ward; the selected area's real ten matches light up
  function twins(root) {
    const svg = $("#tw-svg", root), byW = {}, pos = {}, COLS = 5, BW = 104, BH = 58;
    CTX.cells.forEach((c) => (byW[c.ward] = byW[c.ward] || []).push(c));
    let h = "";
    Object.keys(byW).map(Number).sort((a, b) => a - b).forEach((w, i) => {
      const x0 = (i % COLS) * BW + 6, y0 = Math.floor(i / COLS) * BH + 4;
      h += `<text x="${x0}" y="${y0 + 11}" class="${w === 24 ? "w24" : ""}">Ward ${w}</text>`;
      byW[w].forEach((c, j) => { const x = x0 + 6 + (j % 6) * 15, y = y0 + 24 + Math.floor(j / 6) * 15; pos[c.id] = [x, y]; h += `<circle cx="${x}" cy="${y}" r="5" data-id="${c.id}"><title>Ward ${w}, ${c.fsa}</title></circle>`; });
    });
    svg.setAttribute("viewBox", `0 0 ${COLS * BW} ${Math.ceil(Object.keys(byW).length / COLS) * BH + 4}`);
    svg.innerHTML = `<g id="tw-lines"></g>` + h;
    const pick = (a) => {
      const me = "24-" + a, list = CTX.twins[a] || [];
      $$("circle", svg).forEach((c) => c.setAttribute("class", c.dataset.id === me ? "me" : list.includes(c.dataset.id) ? "tw" : c.dataset.id.startsWith("24-") ? "w24" : ""));
      $("#tw-lines", svg).innerHTML = list.filter((t) => pos[t]).map((t, i) => `<line x1="${pos[me][0]}" y1="${pos[me][1]}" x2="${pos[t][0]}" y2="${pos[t][1]}" pathLength="1" style="--i:${i}"/>`).join("");
      $$("#tw-seg button", root).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.a === a)));
      const wards = Array.from(new Set(list.map((t) => +t.slice(0, 2)))).sort((x, y) => x - y);
      $("#tw-note", root).textContent = `${a} (${names(a)}): its 10 closest matches sit in wards ${W.listWords(wards.map(String))}. Each dot is one ward-by-postal-area piece of Toronto. The scorecard goes one step finer and matches each neighbourhood part.`;
      const st = {}; W.AREAS.forEach((x) => (st[x] = x === a ? { cls: "sel" } : { cls: "dim" })); MAP.state(st);
    };
    $$("#tw-seg button", root).forEach((b) => b.addEventListener("click", () => pick(b.dataset.a)));
    pick(CTX.twins.M1J ? "M1J" : Object.keys(CTX.twins)[0]);
  }
  function flyDots(root) {
    const box = $("#sb", root); if (!box || RM) return;
    const c = box.getBoundingClientRect(), cx = c.left + c.width / 2, cy = c.top + c.height / 2;
    $$(".sdots i", box).forEach((d, i) => {
      const r = d.getBoundingClientRect();
      d.style.transition = "none"; d.style.opacity = "0";
      d.style.transform = `translate(${cx - r.left + (Math.random() - 0.5) * 60}px,${cy - r.top + (Math.random() - 0.5) * 40}px) scale(.3)`;
      setTimeout(() => { d.style.transition = "transform .9s cubic-bezier(.2,.8,.2,1), opacity .4s"; d.style.opacity = "1"; d.style.transform = "none"; }, 250 + i * 9);
    });
  }

  // ---------------------------------------------------------------- explore an area
  function explorer(a) {
    const T = tally(), by = T.by[a] || { bad: 0, good: 0, flat: 0 }, tot = by.bad + by.good + by.flat || 1;
    const rows = T.rows.filter((r) => r.area === a), res = (rows[0] || {}).residents_2021;
    const order = (x, y) => (y.agreement || 0) - (x.agreement || 0) || Math.abs(y.gap || 0) - Math.abs(x.gap || 0);
    const item = (r, i) => { const m = W.rowMeta(r.id), mx = Math.max(r.value || 0, r.expected || 0) || 1;
      return `<button class="xrow rise" style="--i:${Math.min(i, 10) + 4}" data-cell="${esc(r.id)}"><span class="xl">${esc(m.label)}${m.per ? `<small>${esc(m.per)}</small>` : ""}</span>
        <span class="xb"><span class="gtrack"><span class="gb me" data-w="${Math.max(2, ((r.value || 0) / mx) * 100).toFixed(1)}"></span></span><span class="gtrack"><span class="gb" data-w="${Math.max(2, ((r.expected || 0) / mx) * 100).toFixed(1)}"></span></span></span>
        <span class="xv"><b>${esc(W.plainVal(r, r.value))}</b> vs ${esc(W.plainVal(r, r.expected))}</span></button>`; };
    const group = (cls, title, list, n0) => list.length ? `<h3 class="xh ${cls} rise" style="--i:${n0}">${title} <span>${list.length}</span></h3>${list.sort(order).map(item).join("")}` : "";
    const bad = rows.filter((r) => W.cellClass(r) === "bad"), goodR = rows.filter((r) => W.cellClass(r) === "good"), hid = rows.filter((r) => r.shared_gap && W.cellClass(r) !== "bad");
    return `<div class="rise seg" style="--i:0" id="x-seg">${W.AREAS.map((x) => `<button data-a="${x}" aria-pressed="${x === a}">${x}</button>`).join("")}</div>
      <h2 class="rise hero" style="--i:1">${a}</h2>
      <p class="rise lead" style="--i:2">${esc(names(a))}${res ? ` · about ${(Math.round(res / 100) * 100).toLocaleString("en-CA")} residents (2021 Census)` : ""}${res && res < 5000 ? ". A small area, so read results with care." : ""}</p>
      <div class="rise split" style="--i:3"><div class="split-bar"><i class="good" style="width:${(by.good / tot) * 100}%"></i><i class="flat" style="width:${(by.flat / tot) * 100}%"></i><i class="bad" style="width:${(by.bad / tot) * 100}%"></i></div>
        <div class="split-key"><span class="good">▲ ${by.good} better</span><span>${by.flat} about the same</span><span class="bad">▼ ${by.bad} behind</span></div></div>
      <p class="rise note" style="--i:3">Green bar: ${a}. Grey bar: similar places. Tap a row for all its checks and sources.</p>
      ${group("bad", "▼ Behind similar places", bad, 4)}${group("flat", "Matches similar places, but behind Toronto or an official target", hid, 5)}${group("good", "▲ Better than similar places", goodR, 5)}
      ${!bad.length && !goodR.length && !hid.length ? `<p class="lead">Nothing stands out here: every result is close to similar places.</p>` : ""}`;
  }

  // ---------------------------------------------------------------- render and navigation
  function render() {
    const pane = $("#s-pane"), rail = $("#s-rail");
    pane.classList.remove("on"); void pane.offsetWidth;
    if (mode === "explore") {
      pane.innerHTML = explorer(exploreArea);
      const st = {}; W.AREAS.forEach((x) => (st[x] = x === exploreArea ? { cls: "sel" } : {})); MAP.state(st); MAP.focus(null);
      $("#s-cap").textContent = "Tap another area to switch.";
      rail.hidden = true;
    } else {
      const s = steps[cur]; pane.innerHTML = s.html(); $("#s-cap").textContent = s.cap || ""; s.enter(pane);
      rail.hidden = false;
      rail.innerHTML = `<button class="rb" data-go="prev" aria-label="Previous step" ${cur === 0 ? "disabled" : ""}>←</button>
        <div class="rsteps">${steps.map((x, i) => `<button class="rs${i === cur ? " on" : i < cur ? " done" : ""}" data-step="${i}" aria-label="Step ${i + 1}: ${esc(x.short)}" ${i === cur ? 'aria-current="step"' : ""}><i></i>${i === cur ? `<span>${esc(x.short)}</span>` : ""}</button>`).join("")}</div>
        <span class="rc">${cur + 1} of ${steps.length}</span>
        <button class="rb next" data-go="next" aria-label="Next step" ${cur === steps.length - 1 ? "disabled" : ""}>→</button>`;
    }
    pane.classList.add("on"); countUp(pane); growBars(pane);
    $("#m-story").classList.toggle("active", mode === "story"); $("#m-explore").classList.toggle("active", mode === "explore");
  }
  function go(i) { cur = Math.max(0, Math.min(steps.length - 1, i)); mode = "story"; render(); const top = $(".stage").getBoundingClientRect().top; if (top < 0 || window.innerWidth < 900) window.scrollTo({ top: window.scrollY + top - 12, behavior: RM ? "auto" : "smooth" }); }
  function setMode(m, a) { if (m === "full") return W.showView("full"); mode = m; if (a) exploreArea = a; render(); }
  function act(e) {
    const t = e.target.closest("[data-go],[data-step],[data-ev],[data-copy],[data-cell],#x-seg button"); if (!t) return;
    if (t.dataset.step != null) return go(+t.dataset.step);
    if (t.dataset.go === "next") return go(cur + 1);
    if (t.dataset.go === "prev") return go(cur - 1);
    if (t.dataset.go) return setMode(t.dataset.go);
    if (t.dataset.ev) return W.showView("full", t.dataset.ev);
    if (t.dataset.cell) { W.showView("full", "scorecard"); return W.showDetail(t.dataset.cell); }
    if (t.dataset.a) return setMode("explore", t.dataset.a);
    if (t.dataset.copy) { try { navigator.clipboard.writeText(t.dataset.copy).then(() => { t.textContent = "Copied"; setTimeout(() => (t.textContent = "Copy"), 1500); }, () => {}); } catch (err) { /* clipboard not available */ } }
  }

  async function init() {
    W = window.W24;
    const [ctx, geo] = await Promise.all([fetch("data/context.json").then((r) => r.json()), W.loadGeo()]);
    CTX = ctx; MAP = buildMap(geo); steps = buildSteps();
    $("#view-brief").addEventListener("click", act);
    [["m-story", "story"], ["m-explore", "explore"], ["m-full", "full"]].forEach(([id, m]) => $("#" + id).addEventListener("click", (e) => { e.preventDefault(); setMode(m); }));
    document.addEventListener("keydown", (e) => {
      if ($("#view-brief").hidden || mode !== "story" || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
      if (e.key === "ArrowRight") go(cur + 1); else if (e.key === "ArrowLeft") go(cur - 1);
    });
    let x0 = null; const pane = $("#s-pane");
    pane.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    pane.addEventListener("touchend", (e) => { if (x0 == null || mode !== "story") return; const dx = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(dx) > 70) go(cur + (dx < 0 ? 1 : -1)); }, { passive: true });
    render();
  }
})();

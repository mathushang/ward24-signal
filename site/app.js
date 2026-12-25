/* Ward 24 Signal. A three-minute summary in front, the full diagnosis-first story behind it, built only from data/*.json (copies of dashboard/*.json).
   Every number on the page is read from those files at load time. No tracking, no calls outside this site. */
(function () {
  "use strict";

  const REPO = "https://github.com/mathushang/ward24-signal/blob/main/";
  const AREAS = ["M1E", "M1G", "M1H", "M1J", "M1M"];
  // Presentation only: row order, short labels and the unit line for each measure.
  const ROWS = [
    ["Housing", [["housing_yellow_red", "Rental homes in 'needs improvement' buildings", "per 100 renter households"],
                 ["core_need", "Renters in core housing need", "% of renter households"], ["major_repairs", "Homes needing major repairs", "% of homes"],
                 ["crowding", "Households short of bedrooms", "% of households"], ["rent_burden", "Renters spending 30% or more of income on housing", "% of renter households"]]],
    ["Road safety", [["ksi_per_100k", "Serious-injury collisions, per resident", "per 100,000 a year"],
                     ["ksi_per_100km", "Serious-injury collisions, per km of road", "per 100 km a year"]]],
    ["Crime", [["crime_assault", "Assault", "per 1,000 a year"], ["crime_break_and_enter", "Break and enter", "per 1,000 a year"],
               ["crime_auto_theft", "Auto theft", "per 1,000 a year"], ["crime_robbery", "Robbery", "per 1,000 a year"],
               ["crime_theft_over", "Theft over $5,000", "per 1,000 a year"]]],
    ["Access", [["walk_library", "Walking distance to a library", "km"], ["dist_library", "Library distance, straight line", "km"],
                ["library_size", "Size of nearest library", "sq ft"], ["library_hours", "Hours of nearest library", "hours a week"],
                ["dist_rec_centre", "Distance to a recreation centre", "km, straight line"],
                ["dist_park", "Distance to a park", "km, straight line"], ["child_care", "Child care spaces", "per 100 children aged 0 to 4"]]],
    ["Environment", [["canopy_2018", "Tree canopy (2018 data)", "share of land"], ["street_trees", "City street trees", "per km of road"]]],
    ["City services (311)", [["311_total", "All 311 requests", "per 1,000 a year"], ["311_transportation", "Roads and transportation", "per 1,000 a year"],
                             ["311_solid", "Garbage and recycling", "per 1,000 a year"], ["311_municipal", "Bylaw (licensing and standards)", "per 1,000 a year"],
                             ["311_environment", "Trees and environment", "per 1,000 a year"], ["311_toronto", "Water and sewers", "per 1,000 a year"],
                             ["311_311", "311 contact centre", "per 1,000 a year"]]]
  ];
  const LIMIT_MAP = {
    "City services (311)": ["311 location", "311 time to resolve"], "Housing": ["Inside apartment units"],
    "Environment": ["Tree canopy currency"], "Access": ["Transit"], "Road safety": ["Official standards"],
    "City investment": ["City investment detail"]
  };
  const DIR_WORDS = { worse: "Worse", better: "Better", higher: "Higher", lower: "Lower", mixed: "Mixed", none: "No clear signal" };
  const NUM_WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  // Soft earth tints for area identity (deliberately not the olive and brick used for better and worse).
  const AREA_FILL = { M1E: "#D5E3D8", M1G: "#E9DCCB", M1H: "#EEE3C6", M1J: "#DEE3C8", M1M: "#ECD9D0" };

  let SC = {}, SCROWS = [], FIND = {}, LIMITS = [], ED = {}, CHANGES = null, META = {};
  let filter = null, layers = {}, open311 = false, selected = null;

  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const word = (n) => (n < NUM_WORDS.length ? NUM_WORDS[n] : String(n));
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

  // ---------- formatting
  function fmt(v, f) {
    if (v === null || v === undefined || v === "" || (typeof v === "number" && isNaN(v))) return "n/a";
    if (typeof v !== "number") return String(v);
    switch (f) {
      case "int": return Math.round(v).toLocaleString("en-CA");
      case "inv": return Math.round(100 - v).toLocaleString("en-CA");
      case "pct": { const n = Math.sign(v) * Math.round(Math.abs(v) * 100); return (n > 0 ? "+" : "") + n + "%"; }
      case "pctabs": return Math.round(Math.abs(v) * 100) + "%";
      case "share": return Math.round(v * 100) + "%";
      case "d1": return v.toFixed(1);
      case "d2": case "km": return v.toFixed(2);
      case "sqft": return Math.round(v).toLocaleString("en-CA");
      case "r0": return Math.round(v).toLocaleString("en-CA");
      case "r1": return (Math.round(v * 10) / 10).toLocaleString("en-CA");
      default: return String(v);
    }
  }
  function ratioWords(r) {
    if (r == null || isNaN(r)) return "n/a";
    if (r === 0) return "none of";
    if (r < 0.9) {
      const fr = [[0.1, "about a tenth"], [0.2, "about a fifth"], [0.25, "about a quarter"], [1 / 3, "about a third"],
                  [0.5, "about half"], [2 / 3, "about two thirds"], [0.75, "about three quarters"]];
      return fr.reduce((a, b) => (Math.abs(b[0] - r) < Math.abs(a[0] - r) ? b : a))[1];
    }
    if (r <= 1.1) return "about the same as";
    if (r < 1.9) return `about ${Math.round((r - 1) * 100)}% more than`;
    return `about ${timesNum(r)} times`;
  }
  function timesNum(n) { return n >= 9.95 ? Math.round(n).toString() : (Math.round(n * 10) / 10).toString(); }
  function gapText(r) {
    if (r.value === 0) return "none";
    if (r.gap != null && r.gap > 2) return `about ${timesNum(r.gap + 1)}×`;
    return r.gap == null ? "n/a" : fmt(r.gap, "pct");
  }
  function getPath(obj, path) { return path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), obj); }
  function resolve(text) {
    if (!text) return "";
    text = text.replace(/\{\{ratio:([^}]+)\}\}/g, (m, id) => {
      const r = SC[id]; return r ? ratioWords(r.value / r.expected) : "n/a";
    });
    return text.replace(/\{\{(sc|f):([^:}]+:[^:}]+|[^:}]+):([^|}]+)(?:\|([a-z0-9]+))?\}\}/g, (m, kind, id, path, f) => {
      if (kind === "sc") return fmt(getPath(SC[id], path), f);
      const fd = FIND[id];
      if (!fd) return "n/a";
      let ev;
      if (/^ev\d+$/.test(path)) ev = fd.evidence[+path.slice(2)];
      else ev = fd.evidence.find((e) => e.text.replace(/ /g, "_") === path);
      return fmt(ev ? ev.value : undefined, f);
    });
  }
  // Plain, rounded value with its unit, for charts and the detail view.
  function plainVal(r, v) {
    if (v == null || isNaN(v)) return "n/a";
    if (v === 0) return "none";
    const m = r.measure, u = r.unit || "";
    if (m === "canopy_2018") return fmt(v, "share");
    if (m === "housing_yellow_red" || m === "child_care") return `${fmt(v, "r0")} per 100`;
    if (["core_need", "major_repairs", "crowding", "rent_burden"].includes(m)) return `${fmt(v, "r0")}%`;
    if (m === "library_size") return `${(Math.round(v / 100) * 100).toLocaleString("en-CA")} sq ft`;
    if (m === "library_hours") return `${fmt(v, "r0")} hours`;
    if (m === "capital_per_resident") return "$" + fmt(v, "r0");
    if (u === "km" || u.startsWith("km") || /^(walk_|dist_)/.test(m)) return `${v < 1 ? fmt(v, "d2") : fmt(v, "r1")} km`;
    if (v >= 10) return fmt(v, "r0");
    if (v >= 1) return fmt(v, "r1");
    return fmt(v, "d2");
  }
  function rowMeta(id) {
    const m = id.split(":")[0];
    for (const [, rows] of ROWS) for (const [mm, label, per] of rows) if (mm === m) return { label, per };
    const r = SC[id] || {};
    return { label: r.label || m, per: r.unit || "" };
  }
  const labelFor = (id) => rowMeta(id).label;
  function cellClass(r) {
    if (r.verdict === "too few events to judge") return "few";
    const d = r.agreement_direction, n = r.agreement || 0;
    if (n >= 2 && d === "worse") return "bad";
    if (n >= 2 && d === "better") return "good";
    if (n >= 2 && (d === "higher" || d === "lower")) return "neutral";
    return "flat";
  }
  function dotClass(d) {
    if (["worse", "better", "higher", "lower"].includes(d)) return d;
    if (d === "neutral" || d === "about the same") return "flat";
    return "";
  }
  function dotsHTML(r) {
    const L = r.lenses || {}, names = ["Similar places", "Toronto", "Standard", "Trend"];
    return '<span class="dots" aria-hidden="true">' + ["twins", "city", "standard", "trend"].slice(0, r.checks_that_apply || 4).map((k, i) => {
      const d = L[k] ? L[k].direction : "";
      return `<i class="dot ${dotClass(d)}" title="${names[i]}: ${esc(d || "n/a")}"></i>`;
    }).join("") + "</span>";
  }
  function srcLink(s) {
    if (!s) return "";
    if (typeof s === "string") return esc(s);
    const file = s.file ? `<a href="${REPO}${esc(s.file)}">${esc(s.file)}</a>` : "";
    const scr = s.script ? `<a href="${REPO}${esc(s.script)}">${esc(s.script)}</a>` : "";
    return `${scr}${scr && file ? " → " : ""}${file}${s.where ? ` (${esc(s.where)})` : ""}`;
  }
  const checksText = (r) => r.checks_that_apply ? `${r.agreement} of the ${r.checks_that_apply} checks that apply agree` : `${r.agreement} of 4 checks agree`;
  const listWords = (a) => a.length < 3 ? a.join(" and ") : `${a.slice(0, -1).join(", ")} and ${a[a.length - 1]}`;
  const pill = (cls, text) => `<span class="pill ${cls}">${esc(text)}</span>`;
  const isStory = (r) => r && !r.measure.startsWith("311_") && r.measure !== "capital_per_resident" && AREAS.includes(r.area);

  // ---------- front page: the three-minute summary
  let geo = null, fullMapDone = false;
  const loadGeo = () => geo || (geo = Promise.all(["areas", "ward24", "roads"].map((n) => fetch(`data/${n}.geojson`).then((r) => r.json()))));
  function showView(name, targetId) {
    $("#view-brief").hidden = name !== "brief";
    $("#view-full").hidden = name !== "full";
    if (name === "full" && !fullMapDone) {
      fullMapDone = true;
      renderMap().catch((e) => { $("#map").textContent = "Map could not load."; console.error(e); });
    }
    const t = targetId && document.getElementById(targetId);
    if (t) t.scrollIntoView({ block: "start" }); else window.scrollTo(0, 0);
  }
  function renderBrief() {
    const B = ED.brief || {};
    const rows = SCROWS.filter(isStory).filter((r) => cellClass(r) !== "few");
    const n = { bad: 0, good: 0, flat: 0 };
    rows.forEach((r) => { const c = cellClass(r); n[c === "neutral" ? "flat" : c]++; });
    const total = n.bad + n.good + n.flat;
    const measures = new Set(rows.map((r) => r.measure)).size;
    const att = (B.attention || []).filter((a) => ED.findings[a.finding] && SC[a.row]);
    const good = (B.going_well || []).filter((g) => ED.findings[g.finding]);
    const things = att.length === 1 ? "one thing stands" : `${word(att.length)} things stand`;

    $("#b-kicker").textContent = B.kicker || "";
    $("#b-h").textContent = n.good + n.flat > n.bad ? `Most of Ward 24 keeps pace. ${cap(things)} out.` : `${cap(things)} out in Ward 24.`;
    $("#b-support").textContent = `We compared ${word(AREAS.length)} parts of the ward with similar Toronto neighbourhoods on ${measures} everyday measures, from housing to road safety.`;
    const pct = (v) => (v / total) * 100;
    $("#b-split").innerHTML = `<div class="split-bar"><i class="good" style="width:${pct(n.good)}%"></i><i class="flat" style="width:${pct(n.flat)}%"></i><i class="bad" style="width:${pct(n.bad)}%"></i></div>
      <div class="split-key"><span class="good">▲ ${n.good} better</span><span>${n.flat} about the same</span><span class="bad">▼ ${n.bad} behind</span></div>`;
    $("#b-split").setAttribute("aria-label", `${n.good} results better than similar places, ${n.flat} about the same, ${n.bad} behind.`);
    $("#b-meta").textContent = `Scarborough-Guildwood · independent volunteer project · public data to late 2026`;
    $("#b-promise").textContent = B.promise || "";
    $("#b-method").textContent = [B.method, B.priority_note].filter(Boolean).join(" ");

    $("#b-attention").innerHTML = att.map((a, i) => {
      const f = ED.findings[a.finding], r = SC[a.row];
      const q = (f.suggestions || [])[a.ask || 0];
      const owner = f.owner ? `<div><dt>Who is responsible</dt><dd>${esc(a.owner_short || f.owner.text)} <a href="${esc(f.owner.url)}">Source</a></dd></div>` : "";
      return `<article class="card attn" id="b-${esc(a.finding)}">
        <div class="tagline"><span class="num-badge">${i + 1}</span><span class="pill area">${esc(a.topic)} · ${esc(f.area)}</span>${a.tier ? pill(a.tier === "On watch" ? "flat" : "bad", a.tier) : ""}</div>
        <h3 class="card-h">${esc(a.headline || f.title)}</h3>
        <p class="card-s">${esc(resolve(a.line || f.short))}</p>
        ${[a.row].concat(a.extra_rows || []).map((id) => cmpChart(id)).join("")}
        <dl class="use">
          ${a.affects ? `<div><dt>Who it affects</dt><dd>${esc(resolve(a.affects))}</dd></div>` : ""}
          ${owner}
          ${q ? `<div class="ask"><dt>A question worth asking</dt><dd>${esc(q)}</dd></div>` : ""}
        </dl>
        <div class="sure"><span class="sure-l">${dotsHTML(r)}${checksText(r)}${a.sure_note ? " " + esc(a.sure_note) : ""}</span>
          <button class="link-btn" data-go="f-${esc(a.finding)}">See the evidence</button></div>
      </article>`;
    }).join("");

    $("#b-good-sum").textContent = `${cap(word(good.length))} places where parts of Ward 24 do better than similar neighbourhoods.`;
    $("#b-good").innerHTML = good.map((g) => {
      const f = ED.findings[g.finding];
      return `<article class="card">
        <div class="tagline">${pill("good", "▲ Better")}${pill("area", f.area)}</div>
        <h3 class="card-h">${esc(g.headline || f.title)}</h3>
        <p class="card-s">${esc(resolve(f.short))}</p>
        <button class="link-btn" data-go="f-${esc(g.finding)}">See the evidence</button>
      </article>`;
    }).join("");

    const shared = (ED.groups.find((g) => g.key === "shared") || { findings: [] }).findings.length;
    const w = B.watching || [];
    $("#b-more").textContent = (w.length ? `Also in the evidence: ${w.join(", ")}. ` : "") +
      `Plus ${word(shared)} gaps Ward 24 shares with much of Toronto, and every measure for every area with its sources.`;

    document.querySelectorAll("#view-brief [data-go]").forEach((b) => b.addEventListener("click", () => showView("full", b.dataset.go)));
    $("#to-full").addEventListener("click", () => showView("full"));
    $("#to-brief").addEventListener("click", (e) => { e.preventDefault(); showView("brief"); });
    renderBriefMap(att).catch((e) => { $("#b-map").textContent = "Map could not load."; console.error(e); });
  }
  async function renderBriefMap(att) {
    const [areas, ward, roads] = await loadGeo();
    const num = {}; att.forEach((a, i) => { num[SC[a.row].area] = i + 1; });
    const key = {}; att.forEach((a) => { key[SC[a.row].area] = a.finding; });
    const map = L.map("b-map", { zoomSnap: 0, zoomControl: false, attributionControl: false, dragging: false,
      scrollWheelZoom: false, doubleClickZoom: false, boxZoom: false, keyboard: false, touchZoom: false, tap: false });
    const go = (a) => { const t = key[a] && document.getElementById("b-" + key[a]); if (t) t.scrollIntoView({ block: "start", behavior: "smooth" }); };
    const merged = {};
    areas.features.forEach((f) => { (merged[f.properties.area] = merged[f.properties.area] || []).push(f); });
    Object.entries(merged).forEach(([a, feats]) => {
      L.geoJSON({ type: "FeatureCollection", features: feats }, { style: { color: "#ffffff", weight: 1.5, fillColor: num[a] ? "#F1D9D0" : "#EAE6DF", fillOpacity: 1 } })
        .on("click", () => go(a)).addTo(map);
    });
    L.geoJSON(roads, { filter: (f) => /LineString/.test(f.geometry.type), style: (f) => ({ color: "#A39A90", opacity: 0.45, weight: f.properties.kind === "expressway" ? 2.5 : 1, interactive: false }) }).addTo(map);
    const wl = L.geoJSON(ward, { style: { color: "#5A514A", weight: 1.5, fill: false, interactive: false } }).addTo(map);
    Object.entries(merged).forEach(([a, feats]) => {
      const p = feats[0].properties;
      const html = num[a] ? `<span class="hot"><b>${num[a]}</b>${a}</span>` : `<span class="quiet">${a}</span>`;
      L.marker([p.label_lat, p.label_lon], { icon: L.divIcon({ className: "area-pin", html, iconSize: null }), keyboard: false, title: a }).on("click", () => go(a)).addTo(map);
    });
    const bounds = wl.getBounds();
    const fit = () => { if (!document.getElementById("b-map").offsetWidth) return; map.invalidateSize(false); map.fitBounds(bounds, { padding: [12, 12], animate: false }); };
    fit();
    if (window.ResizeObserver) new ResizeObserver(fit).observe(document.getElementById("b-map"));
    else window.addEventListener("resize", fit);
  }

  // ---------- verdict, status, drivers
  function renderTop() {
    const story = ED.story || {};
    const rows = SCROWS.filter(isStory).filter((r) => cellClass(r) !== "few");
    const n = { bad: 0, good: 0, flat: 0 };
    rows.forEach((r) => { const c = cellClass(r); n[c === "neutral" ? "flat" : c]++; });
    const total = n.bad + n.good + n.flat;
    const probs = (ED.groups.find((g) => g.key === "problems") || { findings: [] }).findings;
    const labels = probs.map((k) => (story.short_labels || {})[k] || ED.findings[k].area);

    $("#primary-q").textContent = story.primary_question || "";
    $("#verdict-h").textContent = n.good + n.flat > n.bad
      ? `Most of Ward 24 keeps pace; ${word(probs.length)} gaps stand out`
      : `Ward 24 trails places like it on ${word(n.bad)} results`;
    $("#verdict-support").textContent =
      `Across ${word(AREAS.length)} postal areas, ${n.good} results beat similar places, ${n.flat} match them and ${n.bad} fall behind. ` +
      `The clearest gaps are ${listWords(labels)}.`;
    const tile = (cls, lab, v, arrow) => `<div class="tile ${cls}"><div class="lab">${lab}</div><div class="num">${v}</div>
      <div class="bar"><i style="width:${Math.round((v / total) * 100)}%"></i></div><div class="ch">${arrow} ${Math.round((v / total) * 100)}% of results</div></div>`;
    $("#mix").innerHTML = tile("good", "Better than similar places", n.good, "▲") + tile("flat", "About the same", n.flat, "") + tile("bad", "Behind similar places", n.bad, "▼");
    $("#mix").setAttribute("aria-label", `${n.good} better, ${n.flat} about the same, ${n.bad} behind, out of ${total} results.`);

    // quiet status row
    const pop = {}; SCROWS.forEach((r) => { if (AREAS.includes(r.area) && r.residents_2021) pop[r.area] = r.residents_2021; });
    const residents = Object.values(pop).reduce((a, b) => a + b, 0);
    const measures = new Set(rows.map((r) => r.measure)).size;
    const domains = new Set(rows.map((r) => r.domain)).size;
    const s = (lab, num, ch) => `<div class="s"><div class="lab">${lab}</div><div class="num">${num}</div><div class="ch">${ch}</div></div>`;
    $("#status").innerHTML = s("Residents", residents.toLocaleString("en-CA"), "2021 Census") + s("Postal areas", AREAS.length, "in Ward 24") +
      s("Measures", measures, `across ${domains} topics`) + s("Checks per result", "Up to 4", "places, city, standard, trend");
    $("#meta-line").textContent = `Scarborough-Guildwood · public data to late 2026 · edition ${CHANGES && CHANGES.edition ? CHANGES.edition : 1}`;

    // drivers: one level deeper, no number repeated from above
    const bad = rows.filter((r) => cellClass(r) === "bad");
    const worsening = bad.filter((r) => r.lenses && r.lenses.trend && r.lenses.trend.direction === "worse");
    const hidden = rows.filter((r) => r.shared_gap);
    const top = bad.slice().sort((a, b) => (b.gap || 0) - (a.gap || 0))[0];
    const byArea = {}; bad.forEach((r) => (byArea[r.area] = (byArea[r.area] || 0) + 1));
    const large = Object.entries(byArea).filter(([a]) => (pop[a] || 0) >= 5000).sort((a, b) => b[1] - a[1])[0];
    const small = Object.entries(byArea).filter(([a]) => (pop[a] || 0) < 5000 && large && b(a) > large[1]);
    function b(a) { return byArea[a]; }
    const card = (lab, num, txt) => `<article class="card driver"><div class="lab">${lab}</div><div class="num">${num}</div><div class="txt">${txt}</div></article>`;
    let html = "";
    if (top) html += card("Widest gap", esc(gapText(top)), `${esc(top.area)}: ${esc(labelFor(top.id).toLowerCase())}, against similar places.`);
    html += card("Gaps also getting worse", `${worsening.length} of ${bad.length}`, "results that trail similar places and are worsening over time.");
    if (large) html += card("Most gaps in a large area", esc(large[0]), `${large[1]} results behind similar places${small.length ? `. ${esc(small[0][0])} has more, but about ${(Math.round(pop[small[0][0]] / 100) * 100).toLocaleString("en-CA")} residents` : ""}.`);
    html += card("Hidden by comparison", hidden.length, "results that match similar places but trail most of Toronto.");
    $("#drivers").innerHTML = html;
  }

  // ---------- story sections
  function cmpChart(id, focusLabel) {
    const r = SC[id]; if (!r) return "";
    const c = (r.lenses || {}).city || {};
    const city = c.city_total != null ? c.city_total : c.city_median;
    const items = [[r.area, r.value, true], ["Similar places", r.expected, false]];
    if (city != null) items.push(["Toronto", city, false]);
    const max = Math.max(...items.map((x) => x[1] || 0)) || 1;
    const { label, per } = rowMeta(id);
    const bars = items.map(([who, v, f]) => `<div class="bar-row${f ? " focus" : ""}"><span class="who">${esc(who)}</span>
      <span class="track"><span class="b" style="width:${Math.max(1, Math.round(((v || 0) / max) * 82))}%"></span><span class="v">${esc(plainVal(r, v))}</span></span></div>`).join("");
    const L = r.lenses || {}, notes = [];
    if (L.standard && L.standard.meets === false) notes.push(pill("bad", "▼ Misses City standard"));
    if (L.standard && L.standard.meets === true) notes.push(pill("good", "▲ Meets City standard"));
    const t = L.trend || {};
    if (typeof t.own_change === "number") {
      const cls = t.direction === "worse" ? "bad" : t.direction === "better" ? "good" : "flat";
      const arrow = cls === "bad" ? "▼ " : cls === "good" ? "▲ " : "";
      notes.push(pill(cls, `${arrow}${t.own_change >= 0 ? "Up" : "Down"} ${fmt(t.own_change, "pctabs")} over time`));
    }
    return `<div class="cmp"><div class="cmp-label">${esc(focusLabel ? r.area + " · " : "")}${esc(label)}${per ? ", " + esc(per) : ""}</div>${bars}
      ${notes.length ? `<div class="note-line">${notes.join("")}</div>` : ""}</div>`;
  }
  function storyCard(key) {
    const f = ED.findings[key];
    const st = { worse: ["bad", "Gap"], watch: ["flat", "Watch"], better: ["good", "Strength"], shared: ["bad", "Hidden gap"], citywide: ["flat", "Citywide"] }[f.status] || ["flat", f.status];
    const rows = (f.rows || []).filter((id) => SC[id]);
    const shown = rows.slice(0, 3);
    const multi = rows.length > 1;
    return `<article class="card" id="f-${esc(key)}">
      <div class="tagline">${pill(st[0], st[1])}${pill("area", f.area)}</div>
      <h3 class="card-h">${esc(f.title)}</h3>
      <p class="card-s">${esc(resolve(f.short))}</p>
      ${shown.map((id) => cmpChart(id, multi)).join("")}
      ${rows.length > shown.length ? `<p class="more-rows">${rows.length - shown.length} more in the evidence below and in the scorecard.</p>` : ""}
    </article>`;
  }
  function evidenceItem(key) {
    const f = ED.findings[key];
    const ev = (f.evidence || []).map((e) => `<li>${esc(resolve(e))}</li>`).join("");
    const lim = (f.limits || []).map((e) => `<li>${esc(e)}</li>`).join("");
    const sec = f.owner && f.owner.secondary ? f.owner.secondary.map((s) => `; <a href="${esc(s.url)}">${esc(s.source)}</a>`).join("") : "";
    const owner = f.owner ? `<h5>Who is responsible</h5><p>${esc(f.owner.text)}</p><p class="src">Source: <a href="${esc(f.owner.url)}">${esc(f.owner.source)}</a>${sec}</p>` : "";
    return `<div class="ev-item"><h4>${esc(f.title)}</h4><p class="label">${esc(f.verdict)} · ${esc(f.date)}</p>
      <div class="ev-cols">
        <div><h5>Evidence</h5>${ev ? `<ul>${ev}</ul>` : "<p>See the scorecard cells.</p>"}
          ${f.why ? `<h5>Why it matters</h5><p>${esc(resolve(f.why))}</p>` : ""}</div>
        <div>${owner}
          ${f.change_mind ? `<h5>What would change this</h5><p>${esc(f.change_mind)}</p>` : ""}
          ${lim ? `<h5>Limits</h5><ul>${lim}</ul>` : ""}</div>
      </div></div>`;
  }
  function renderSections() {
    const story = ED.story || {}, q = story.section_questions || {};
    const titles = { problems: "Clear gaps", watch: "Watch", strengths: "Strengths", shared: "Hidden gaps" };
    const sums = {
      problems: (g) => `${cap(word(g.findings.length))} gaps where most checks agree: ${listWords(g.findings.map((k) => (story.short_labels || {})[k] || ED.findings[k].area))}.`,
      watch: (g) => `${cap(word(g.findings.length))} real signals that are mixed, recent or not yet explained.`,
      strengths: (g) => `${cap(word(g.findings.length))} places where Ward 24 areas do better than places like them.`,
      shared: (g) => `${cap(word(g.findings.length))} results that look normal next to similar places, but trail Toronto or an official target.`
    };
    $("#sections").innerHTML = ED.groups.map((g) => `
      <section class="sec" id="${esc(g.key)}" aria-labelledby="h-${esc(g.key)}">
        <div class="sec-head"><h2 id="h-${esc(g.key)}">${esc(titles[g.key] || g.title)}</h2>
          <p class="sum">${esc((sums[g.key] || (() => g.intro))(g))}</p></div>
        <div class="two">${g.findings.map(storyCard).join("")}</div>
        ${q[g.key] ? `<p class="q-end"><span class="lab">The question this raises</span>${esc(q[g.key])}</p>` : ""}
        <details class="fold"><summary>Show evidence</summary><div class="fold-body">${g.findings.map(evidenceItem).join("")}</div></details>
      </section>`).join("");
  }

  // ---------- scorecard
  function renderGrid() {
    const t = $("#grid");
    const pop = {};
    SCROWS.forEach((r) => { if (AREAS.includes(r.area)) pop[r.area] = r.residents_2021; });
    let html = "<thead><tr><th></th>" + AREAS.map((a) =>
      `<th class="${filter && filter !== a ? "hidden-col" : ""}"><b>${a}</b>${(Math.round((pop[a] || 0) / 100) * 100).toLocaleString("en-CA")} people${pop[a] < 5000 ? "*" : ""}</th>`).join("") + "</tr></thead><tbody>";
    const capRow = () => {
      const c = SC["capital_per_resident:ward24"];
      if (!c || filter) return "";
      return `<tr class="dom"><th colspan="${AREAS.length + 1}">City investment (ward level only, weak data)</th></tr>
        <tr><th class="rowlabel" scope="row">Capital plan, ward-specific projects<span>dollars per resident, 2026 to 2035</span></th>
        <td colspan="${AREAS.length}"><div class="cell wide flat" tabindex="0" role="button" data-id="${esc(c.id)}">
        ${esc(resolve("Ward 24: about ${{sc:capital_per_resident:ward24:value|r0}} per resident vs about ${{sc:capital_per_resident:ward24:expected|r0}} in similar wards. Only a small share of the plan is tagged to a ward."))}</div></td></tr>`;
    };
    ROWS.forEach(([dom, rows]) => {
      const is311 = dom.startsWith("City services");
      if (is311) {
        html += capRow();
        html += `<tr class="dom"><th colspan="${AREAS.length + 1}"><button class="group-toggle" aria-expanded="${open311}">${open311 ? "−" : "+"} ${esc(dom)} · ${rows.length} rows, more or fewer requests, not good or bad</button></th></tr>`;
      } else html += `<tr class="dom"><th colspan="${AREAS.length + 1}">${esc(dom)}</th></tr>`;
      rows.forEach(([m, label, per]) => {
        html += `<tr class="${is311 ? "row311" + (open311 ? "" : " collapsed") : ""}"><th class="rowlabel" scope="row">${esc(label)}<span>${esc(per)}</span></th>`;
        AREAS.forEach((a) => {
          const r = SC[`${m}:${a}`];
          const hide = filter && filter !== a ? " hidden-col" : "";
          if (!r) { html += `<td class="${hide}"></td>`; return; }
          const cls = cellClass(r);
          const g = cls === "few" ? "too few" : gapText(r);
          const said = { bad: "worse", good: "better", neutral: (DIR_WORDS[r.agreement_direction] || "similar").toLowerCase(), few: "too few events", flat: "similar or mixed" }[cls];
          html += `<td class="${hide}"><div class="cell ${cls}${selected === r.id ? " sel" : ""}" tabindex="0" role="button" data-id="${esc(r.id)}"
            aria-label="${esc(label)}, ${a}: ${esc(g)}, ${esc(said)}, ${checksText(r)}">${esc(g)}${dotsHTML(r)}</div></td>`;
        });
        html += "</tr>";
      });
    });
    t.innerHTML = html + "</tbody>";
    const tg = t.querySelector(".group-toggle");
    if (tg) tg.addEventListener("click", () => { open311 = !open311; renderGrid(); });
    t.classList.toggle("filtered", !!filter);
    t.querySelectorAll(".cell").forEach((el) => {
      el.addEventListener("click", () => showDetail(el.dataset.id));
      el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); showDetail(el.dataset.id); } });
    });
    $("#filter-label").textContent = filter ? `Showing ${filter} only` : "Showing all five areas";
    $("#show-all").hidden = !filter;
  }
  function lensBlock(name, l, body) {
    const d = l ? l.direction : "n/a";
    const cls = d === "worse" ? "bad" : d === "better" ? "good" : "flat";
    const lab = DIR_WORDS[d] || d || "n/a";
    return `<div class="lens"><div class="lens-top"><b>${name}</b>${pill(cls, lab)}</div>${body}
      ${l && l.source ? `<p class="src">Source: ${srcLink(l.source)}</p>` : ""}</div>`;
  }
  function showDetail(id) {
    const r = SC[id]; if (!r) return;
    selected = id; renderGrid();
    const L = r.lenses || {};
    const label = r.measure === "capital_per_resident" ? r.label : labelFor(id);
    const twins = `<p>${esc(r.area)}: <b>${esc(plainVal(r, r.value))}</b>. Similar places: about ${esc(plainVal(r, r.expected))}, normal range ${esc(plainVal(r, (r.normal_range || [])[0]))} to ${esc(plainVal(r, (r.normal_range || [])[1]))}. Gap ${esc(fmt(r.gap, "pct"))}${r.gap > 2 ? ` (about ${timesNum(r.gap + 1)} times)` : ""}.</p>
      <p>${r.robust_5_10_20_twins == null ? "Inside the normal range for similar places." : `Holds with 5, 10 and 20 twins: ${r.robust_5_10_20_twins ? "yes" : "no"}.`}</p>`;
    const c = L.city || {};
    const city = c.percentile_among_cells != null ? `<p>Higher than about ${esc(fmt(c.percentile_among_cells, "int"))}% of Toronto areas. Toronto overall: ${esc(plainVal(r, c.city_total))}${c.city_median == null ? "" : `; middle area: ${esc(plainVal(r, c.city_median))}`}.</p>` : `<p>${esc(c.direction || "Not available")}.</p>`;
    const s = L.standard || {};
    const std = s.standard ? `<p>${esc(s.standard.text)}</p><p>${s.meets === true ? "<b>Meets.</b> " : s.meets === false ? "<b>Does not meet.</b> " : ""}${esc(s.standard.applies_as)}</p>
      <p class="src">Standard: <a href="${esc(s.standard.url)}">${esc(s.standard.source)}</a></p>` : `<p>No official standard applies.</p>`;
    const t = L.trend || {};
    const trend = t.trend_periods ? `<p>${esc(t.trend_periods[0])}: ${esc(plainVal(r, t.early))}. ${esc(t.trend_periods[1])}: ${esc(plainVal(r, t.late))} (${esc(fmt(t.own_change, "pct"))}). Gap to similar places ${esc(t.gap_twins_trend)}; gap to Toronto ${esc(t.gap_city_trend)}.</p>`
      : `<p>${r.measure === "canopy_2018" ? "Only one comparable year (2018)." : "One year of data only, so no trend."}</p>`;
    const lim = (LIMIT_MAP[r.domain] || []).concat(["Population since 2021"]).map((d) => LIMITS.find((l) => l.domain === d)).filter(Boolean);
    const box = $("#cell-detail");
    box.hidden = false;
    box.innerHTML = `<div class="grid-tools"><h3>${esc(label)} · ${esc(r.area)}</h3><button class="link-btn" id="close-detail">Close</button></div>
      <p class="label">${esc(r.agreement_note || "")} · ${esc(r.data_period || "")} · data quality ${esc(r.data_quality)}${r.small_area ? " · small area, read with care" : ""}</p>
      <div class="lens-grid">${lensBlock("Similar places", L.twins, twins)}${lensBlock("Toronto", L.city, city)}${lensBlock("Official standard", L.standard, std)}${lensBlock("Trend", L.trend, trend)}</div>
      <p class="label" style="margin-top:12px">${lim.map((l) => esc((ED.limits_plain || {})[l.domain] || l.detail)).join(" ")}</p>
      <p class="src">Row source: ${srcLink(r.source)}</p>`;
    $("#close-detail").addEventListener("click", () => { box.hidden = true; selected = null; renderGrid(); });
    box.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  // ---------- map
  function setFilter(a) {
    filter = filter === a ? null : a;
    renderGrid();
    document.querySelectorAll("#map-areas button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.area === filter)));
    Object.entries(layers).forEach(([k, l]) => l.setStyle(styleFor(k)));
    if (filter && layers[filter]) layers[filter].bringToFront();
  }
  function styleFor(a) {
    const on = filter === a, dim = filter && !on;
    return { color: on ? "#2B241F" : "#ffffff", weight: on ? 2.5 : 1.5, fillColor: AREA_FILL[a] || "#EEEAE4", fillOpacity: dim ? 0.35 : 1 };
  }
  async function renderMap() {
    const [areas, ward, roads] = await loadGeo();
    const map = L.map("map", { zoomSnap: 0, zoomControl: false, attributionControl: false, dragging: false,
      scrollWheelZoom: false, doubleClickZoom: false, boxZoom: false, keyboard: false, touchZoom: false, tap: false });
    const merged = {};
    areas.features.forEach((f) => { (merged[f.properties.area] = merged[f.properties.area] || []).push(f); });
    Object.entries(merged).forEach(([a, feats]) => {
      const layer = L.geoJSON({ type: "FeatureCollection", features: feats }, { style: styleFor(a) }).addTo(map);
      layer.on("click", () => setFilter(a));
      layers[a] = layer;
    });
    L.geoJSON(roads, { filter: (f) => /LineString/.test(f.geometry.type), style: (f) => ({ color: "#A39A90", opacity: 0.55, weight: f.properties.kind === "expressway" ? 2.5 : 1, interactive: false }) }).addTo(map);
    const wl = L.geoJSON(ward, { style: { color: "#5A514A", weight: 1.5, fill: false, interactive: false } }).addTo(map);
    Object.entries(merged).forEach(([a, feats]) => {
      const p = feats[0].properties;
      const icon = L.divIcon({ className: "area-pin", html: `<span>${a}</span>`, iconSize: null });
      L.marker([p.label_lat, p.label_lon], { icon, keyboard: false, title: a }).on("click", () => setFilter(a)).addTo(map);
    });
    const bounds = wl.getBounds();
    const fit = () => { if (!document.getElementById("map").offsetWidth) return; map.invalidateSize(false); map.fitBounds(bounds, { padding: [12, 12], animate: false }); };
    fit();
    if (window.ResizeObserver) new ResizeObserver(fit).observe(document.getElementById("map"));
    else window.addEventListener("resize", fit);
    $("#map-areas").innerHTML = AREAS.map((a) => `<button data-area="${a}" aria-pressed="false">${a}</button>`).join("");
    document.querySelectorAll("#map-areas button").forEach((b) => b.addEventListener("click", () => setFilter(b.dataset.area)));
  }

  // ---------- questions and trust
  function renderTrust() {
    $("#question-list").innerHTML = ED.questions.map((q) => `<div class="qi"><span class="lab">${esc(q.topic)}</span><p>${esc(q.question)}</p><p class="why">${esc(q.why)}</p></div>`).join("");
    $("#how-list").innerHTML = ED.how_it_works.map((h) => `<p><b>${esc(h.title)}.</b> ${esc(h.text)}</p>`).join("");
    const plain = ED.limits_plain || {};
    $("#limit-list").innerHTML = LIMITS.map((l) => `<li>${esc(plain[l.domain] || l.detail)}</li>`).join("");
    const box = $("#change-box");
    if (!CHANGES || CHANGES.baseline) box.innerHTML = "<p>Baseline, first edition. Later editions will list what moved since this one.</p>";
    else box.innerHTML = `<p>Compared with the edition of ${esc(CHANGES.previous_date)}:</p><ul>${(CHANGES.changes || []).map((c) =>
      `<li>${esc(c.area || "")} ${esc(c.label || c.id)}: ${esc(c.field)} changed from ${esc(c.before)} to ${esc(c.after)}</li>`).join("") || "<li>No verdict or direction changed.</li>"}</ul>`;
    $("#updated").textContent = META.generated;
    $("#edition").textContent = CHANGES && CHANGES.edition ? CHANGES.edition : 1;
  }
  function wireTabs() {
    document.querySelectorAll(".tabs a:not(.back)").forEach((a) => a.addEventListener("click", () => {
      document.querySelectorAll(".tabs a:not(.back)").forEach((x) => x.classList.toggle("active", x === a));
    }));
  }

  // ---------- boot
  async function boot() {
    const get = (n) => fetch(`data/${n}.json`).then((r) => (r.ok ? r.json() : null));
    const [sc, fi, li, ed, ch] = await Promise.all(["scorecard", "findings", "limits", "editorial", "changes"].map(get));
    SCROWS = sc.rows; SCROWS.forEach((r) => (SC[r.id] = r));
    fi.rows.forEach((f) => (FIND[f.id] = f));
    LIMITS = li.rows; ED = ed; CHANGES = ch; META = sc.meta;
    renderTop(); renderSections(); renderGrid(); renderTrust(); wireTabs(); renderBrief();
    $("#show-all").addEventListener("click", () => setFilter(filter));
  }
  boot().catch((e) => {
    document.querySelector("#view-brief main").insertAdjacentHTML("afterbegin",
      '<div class="card"><p><b>Data could not load.</b> Open this page through a local web server (see the project README), not as a file.</p></div>');
    console.error(e);
  });
})();

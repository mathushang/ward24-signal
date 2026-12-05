/* Ward 24 Signal dashboard. Reads data/*.json (copies of dashboard/*.json). No tracking, no network calls elsewhere. */
(function () {
  "use strict";

  const REPO = "https://github.com/mathushang/ward24-signal/blob/main/";
  const AREAS = ["M1E", "M1G", "M1H", "M1J", "M1M"];
  // Presentation only: row order, short labels and how to print each unit.
  const ROWS = [
    ["Housing", [["housing_yellow_red", "Rental homes in 'needs improvement' buildings", "per 100 renter households"]]],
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

  let SC = {}, SCROWS = [], FIND = {}, LIMITS = [], ED = {}, CHANGES = null, META = {};
  let filter = null, layers = {}, open311 = false, mapObj = null;

  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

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
  // plain words for a ratio: "about half", "about a third", "about 2.5 times"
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
    // grid and headline wording: none / about N times / signed percent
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
  function valueText(r, unit) {
    const v = r.value;
    if (v == null) return "n/a";
    if (r.measure === "canopy_2018") return fmt(v, "share");
    if (unit === "km" || unit.startsWith("km")) return fmt(v, "km") + " km";
    if (r.measure === "library_size") return fmt(v, "int") + " sq ft";
    if (r.measure === "capital_per_resident") return "$" + fmt(v, "int");
    if (r.measure === "street_trees" || r.measure === "child_care" || r.measure === "library_hours") return fmt(v, "int");
    return Math.abs(v) < 1 ? fmt(v, "d2") : fmt(v, "d1");
  }
  function expText(r, v) {
    const fake = Object.assign({}, r, { value: v });
    return valueText(fake, r.unit || "");
  }
  function cellClass(r) {
    if (r.verdict === "too few events to judge") return "few";
    const d = r.agreement_direction, n = r.agreement || 0;
    if (n >= 2 && (d === "worse" || d === "better")) return d;
    if (n >= 2 && (d === "higher" || d === "lower")) return "neutral";
    return "similar";
  }
  function dotClass(d) {
    if (["worse", "better", "higher", "lower"].includes(d)) return d;
    if (d === "neutral" || d === "about the same") return "flat";
    return "";
  }
  function lensDirs(r) {
    const L = r.lenses || {};
    return ["twins", "city", "standard", "trend"].map((k) => (L[k] ? L[k].direction : ""));
  }
  function dotsHTML(r) {
    const names = ["Twins", "City", "Standard", "Trend"];
    return '<span class="dots" aria-hidden="true">' + lensDirs(r).map((d, i) =>
      `<i class="dot ${dotClass(d)}" title="${names[i]}: ${esc(d || "n/a")}"></i>`).join("") + "</span>";
  }
  function srcLink(s) {
    if (!s) return "";
    if (typeof s === "string") return esc(s);
    const file = s.file ? `<a href="${REPO}${esc(s.file)}">${esc(s.file)}</a>` : "";
    const scr = s.script ? `<a href="${REPO}${esc(s.script)}">${esc(s.script)}</a>` : "";
    return `${scr}${scr && file ? " → " : ""}${file}${s.where ? ` <span class="muted">(${esc(s.where)})</span>` : ""}`;
  }
  function chip(status, text) { return `<span class="chip ${esc(status)}">${esc(text)}</span>`; }

  // ---------- headline
  function renderHeadline() {
    const box = $("#headline-cards");
    const rank = { worse: 0, watch: 1, better: 2 };
    const items = ED.headline.slice().sort((a, b) => (rank[ED.findings[a.finding].status] ?? 1) - (rank[ED.findings[b.finding].status] ?? 1));
    box.innerHTML = items.map((h) => {
      const f = ED.findings[h.finding], r = SC[h.row];
      const kind = f.status === "worse" ? "problem" : f.status === "better" ? "strength" : "watchcard";
      const status = f.status === "worse" ? chip("worse", "Problem") : f.status === "better" ? chip("better", "Strength") : chip("watch", "Watch");
      const agree = r ? `${r.agreement} of 4 checks agree` : "";
      return `<article class="card hl ${kind}">
        <div>${status} <span class="chip est">Estimate</span></div>
        <div class="area">${esc(f.area)}</div>
        <p><b>${esc(resolve(f.short))}</b></p>
        <div class="agree">${esc(agree)}</div>
        <a class="ev" href="#f-${esc(h.finding)}">See evidence →</a>
      </article>`;
    }).join("");
  }

  // ---------- grid
  function renderGrid() {
    const t = $("#grid");
    const cols = AREAS;
    const pop = {};
    SCROWS.forEach((r) => { if (AREAS.includes(r.area)) pop[r.area] = r.residents_2021; });
    let html = "<thead><tr><th></th>" + cols.map((a) =>
      `<th class="${filter && filter !== a ? "hidden-col" : ""}">${a}<span class="pop">${(pop[a] || 0).toLocaleString("en-CA")} people${pop[a] < 5000 ? "*" : ""}</span></th>`).join("") + "</tr></thead><tbody>";
    const capRow = () => {
      const cap = SC["capital_per_resident:ward24"];
      if (!cap || filter) return "";
      return `<tr class="dom"><th colspan="${cols.length + 1}">City investment (ward level only, weak data)</th></tr>
        <tr><th class="rowlabel" scope="row">Capital plan, ward-specific projects<span class="per">dollars per resident, 2026 to 2035</span></th>
        <td colspan="${cols.length}"><div class="cell wide ${cellClass(cap)}" tabindex="0" role="button" data-id="${esc(cap.id)}">
        <span class="g">${esc(resolve("Ward 24: about ${{sc:capital_per_resident:ward24:value|r0}} per resident vs about ${{sc:capital_per_resident:ward24:expected|r0}} in similar wards. Only a small share of the plan is tagged to a ward."))}</span></div></td></tr>`;
    };
    ROWS.forEach(([dom, rows]) => {
      const is311 = dom.startsWith("City services");
      if (is311) {
        html += capRow();
        html += `<tr class="dom group311"><th colspan="${cols.length + 1}"><button class="group-toggle" aria-expanded="${open311}">
          <span class="caret">${open311 ? "▾" : "▸"}</span> ${esc(dom)} <span class="muted">· ${rows.length} rows, more or fewer requests (not good or bad)</span></button></th></tr>`;
      } else {
        html += `<tr class="dom"><th colspan="${cols.length + 1}">${esc(dom)}</th></tr>`;
      }
      rows.forEach(([m, label, per]) => {
        html += `<tr class="${is311 ? "row311" + (open311 ? "" : " collapsed") : ""}"><th class="rowlabel" scope="row">${esc(label)}<span class="per">${esc(per)}</span></th>`;
        cols.forEach((a) => {
          const r = SC[`${m}:${a}`];
          const hide = filter && filter !== a ? " hidden-col" : "";
          if (!r) { html += `<td class="${hide}"></td>`; return; }
          const cls = cellClass(r);
          const g = cls === "few" ? "too few" : gapText(r);
          html += `<td class="${hide}"><div class="cell ${cls}" tabindex="0" role="button" data-id="${esc(r.id)}"
            aria-label="${esc(label)}, ${a}: ${esc(g)}, ${esc({ worse: "worse", better: "better", neutral: DIR_WORDS[r.agreement_direction] ? DIR_WORDS[r.agreement_direction].toLowerCase() : "similar", few: "too few events", similar: "similar or mixed" }[cls])}, ${r.agreement} of 4 checks agree">
            <span class="g">${esc(g)}</span>${dotsHTML(r)}</div></td>`;
        });
        html += "</tr>";
      });
    });
    t.innerHTML = html + "</tbody>";
    const tg = t.querySelector(".group-toggle");
    if (tg) tg.addEventListener("click", () => { open311 = !open311; renderGrid(); });
    t.classList.toggle("filtered", !!filter);
    t.querySelectorAll(".cell").forEach((el) => {
      el.addEventListener("click", () => openPanel(el.dataset.id));
      el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPanel(el.dataset.id); } });
    });
    $("#filter-label").textContent = filter ? `Showing ${filter} only` : "Showing all five areas";
    $("#show-all").hidden = !filter;
  }

  // ---------- map
  function setFilter(a) {
    filter = filter === a ? null : a;
    renderGrid();
    document.querySelectorAll("#map-areas button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.area === filter)));
    Object.entries(layers).forEach(([k, l]) => l.setStyle(styleFor(k)));
    if (filter && layers[filter]) layers[filter].bringToFront();
  }
  // Soft identity colours for the five areas (deliberately not the red/blue used for worse/better).
  const AREA_FILL = { M1E: "#bfe3d9", M1G: "#d9d0f0", M1H: "#f4ddb3", M1J: "#cfe5c2", M1M: "#f2cfe0" };
  function styleFor(a) {
    const on = filter === a, dim = filter && !on;
    return { color: on ? "#191919" : "#ffffff", weight: on ? 3 : 2, fillColor: AREA_FILL[a] || "#e9ebef",
             fillOpacity: dim ? 0.35 : 0.95 };
  }
  async function renderMap() {
    const [areas, ward, roads] = await Promise.all(["areas", "ward24", "roads"].map((n) => fetch(`data/${n}.geojson`).then((r) => r.json())));
    // A fixed, non-scrolling map: it always shows the whole ward and nothing else.
    const map = L.map("map", { zoomSnap: 0, zoomControl: false, attributionControl: false, dragging: false,
      scrollWheelZoom: false, doubleClickZoom: false, boxZoom: false, keyboard: false, touchZoom: false, tap: false });
    mapObj = map;
    const merged = {};
    areas.features.forEach((f) => { (merged[f.properties.area] = merged[f.properties.area] || []).push(f); });
    Object.entries(merged).forEach(([a, feats]) => {
      const layer = L.geoJSON({ type: "FeatureCollection", features: feats }, { style: styleFor(a) }).addTo(map);
      layer.on("click", () => setFilter(a));
      layers[a] = layer;
    });
    L.geoJSON(roads, { filter: (f) => /LineString/.test(f.geometry.type), style: (f) => ({ color: "#9aa0a9", opacity: 0.55, weight: f.properties.kind === "expressway" ? 2.5 : 1, interactive: false }) }).addTo(map);
    const wl = L.geoJSON(ward, { style: { color: "#4a4d55", weight: 2, fill: false, interactive: false } }).addTo(map);
    // labels at precomputed points well inside each area; clickable too
    Object.entries(merged).forEach(([a, feats]) => {
      const p = feats[0].properties;
      const pop = (SC[`311_total:${a}`] || {}).residents_2021;
      const icon = L.divIcon({ className: "area-pin", html: `<span>${a}</span>`, iconSize: null });
      L.marker([p.label_lat, p.label_lon], { icon, keyboard: false, title: pop ? `${a}: ${pop.toLocaleString("en-CA")} residents` : a })
        .on("click", () => setFilter(a)).addTo(map);
    });
    const bounds = wl.getBounds();
    const fit = () => { map.invalidateSize(false); map.fitBounds(bounds, { padding: [14, 14], animate: false }); };
    fit();
    if (window.ResizeObserver) new ResizeObserver(fit).observe(document.getElementById("map"));
    else window.addEventListener("resize", fit);
    $("#map-areas").innerHTML = AREAS.map((a) => `<button data-area="${a}" aria-pressed="false"><i class="swatch" style="background:${AREA_FILL[a]}"></i>${a}</button>`).join("");
    document.querySelectorAll("#map-areas button").forEach((b) => b.addEventListener("click", () => setFilter(b.dataset.area)));
  }

  // ---------- findings
  function findingCard(key) {
    const f = ED.findings[key];
    const statusMap = { worse: ["worse", "Clear problem"], watch: ["watch", "Watch"], better: ["better", "Strength"], shared: ["shared", "Shared gap"], citywide: ["citywide", "Citywide gap"] };
    const [cls, word] = statusMap[f.status] || ["similar", f.status];
    const full = ["worse", "watch"].includes(f.status) || ED.headline.some((h) => h.finding === key);
    const ev = (f.evidence || []).map((e) => `<li>${esc(resolve(e))}</li>`).join("");
    const lim = (f.limits || []).map((e) => `<li>${esc(e)}</li>`).join("");
    const rows = (f.rows || []).filter((id) => SC[id]).map((id) => `<button data-id="${esc(id)}">${esc(id.split(":")[1])}: ${esc(labelFor(id))}</button>`).join("");
    let more = `<div class="blocks">
        <div class="block"><h4>Evidence</h4>${ev ? `<ul>${ev}</ul>` : "<p>See the linked scorecard cells.</p>"}</div>
        <div class="block"><h4>Limits</h4>${lim ? `<ul>${lim}</ul>` : "<p>See 'What we can't see'.</p>"}<p class="src">Data: ${esc(f.date)}</p></div>`;
    if (full && f.why) {
      more += `<div class="block"><h4>Why it matters</h4><p>${esc(resolve(f.why))}</p></div>`;
      if (f.owner) more += `<div class="block"><h4>Who owns it</h4><p>${esc(f.owner.text)}</p><p class="src">Source: <a href="${esc(f.owner.url)}">${esc(f.owner.source)}</a></p>${(f.owner.secondary || []).map((x) => `<p class="src">Also: <a href="${esc(x.url)}">${esc(x.source)}</a></p>`).join("")}</div>`;
      if (f.suggestions && f.suggestions.length) more += `<div class="block suggest"><h4>Questions the office could ask</h4>
        <p class="tag">Suggestions, not data. Written by a resident, not an adviser.</p>
        <ul>${f.suggestions.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></div>`;
      if (f.change_mind) more += `<div class="block"><h4>What would change our mind</h4><p>${esc(f.change_mind)}</p></div>`;
    }
    more += "</div>";
    return `<article class="card finding" id="f-${esc(key)}">
      <div class="meta">${chip(cls, word)}<span class="chip est">Estimate</span><span class="chip similar">${esc(f.area)}</span></div>
      <h3>${esc(f.title)}</h3>
      <p class="short">${esc(resolve(f.short))}</p>
      <p class="small muted">${esc(f.verdict)}</p>
      ${rows ? `<div class="rowlinks">${rows}</div>` : ""}
      <details ${full ? "" : ""}><summary>${full ? "Evidence, why it matters and questions to ask" : "Evidence and limits"}</summary>${more}</details>
    </article>`;
  }
  function perFor(id, r) {
    const m = id.split(":")[0];
    for (const [, rows] of ROWS) for (const [mm, , per] of rows) if (mm === m) return per.replace(/^km.*/, "").replace(/^sq ft$/, "").replace(/^share of land$/, "of land");
    return r.unit === "dollars per resident" ? "per resident" : "";
  }
  function labelFor(id) {
    const m = id.split(":")[0];
    for (const [, rows] of ROWS) for (const [mm, label] of rows) if (mm === m) return label;
    return m;
  }
  function renderFindings() {
    $("#finding-groups").innerHTML = ED.groups.map((g) => `<div class="group">
      <div class="group-head"><h3>${esc(g.title)}</h3><span class="hint">${esc(g.intro)}</span></div>
      ${g.findings.map(findingCard).join("")}</div>`).join("");
    document.querySelectorAll(".rowlinks button").forEach((b) => b.addEventListener("click", () => openPanel(b.dataset.id)));
    // open the finding when arriving from a headline link
    document.querySelectorAll('a.ev').forEach((a) => a.addEventListener("click", () => {
      const el = document.querySelector(a.getAttribute("href"));
      if (el) { const d = el.querySelector("details"); if (d) d.open = true; }
    }));
  }

  // ---------- questions, changes, limits, how
  function renderQuestions() {
    $("#question-list").innerHTML = ED.questions.map((q) => `<article class="card q">
      <div class="topic">${esc(q.topic)}</div><h3>${esc(q.question)}</h3><p>${esc(q.why)}</p></article>`).join("");
  }
  function renderChanges() {
    const box = $("#change-box");
    if (!CHANGES || CHANGES.baseline) {
      box.innerHTML = `<p><b>Baseline, first edition.</b> Future editions will list what moved since this one: new gaps, gaps that closed, and verdicts that changed.</p>`;
      return;
    }
    const items = (CHANGES.changes || []).map((c) => `<li><b>${esc(c.area || "")}</b> ${esc(c.label || c.id)}: ${esc(c.field)} changed from ${esc(c.before)} to ${esc(c.after)}</li>`).join("");
    box.innerHTML = `<p>Compared with the edition of ${esc(CHANGES.previous_date)}:</p>${items ? `<ul>${items}</ul>` : "<p>No verdict or direction changed.</p>"}`;
  }
  function renderLimits() {
    const plain = ED.limits_plain || {};
    $("#limit-list").innerHTML = LIMITS.map((l) => `<article class="card q">
      <div class="topic">${esc(l.domain)}</div><p>${esc(plain[l.domain] || l.detail)}</p></article>`).join("");
  }
  function renderHow() {
    $("#how-list").innerHTML = ED.how_it_works.map((h) => `<article class="card q"><h3>${esc(h.title)}</h3><p>${esc(h.text)}</p></article>`).join("");
  }

  // ---------- panel
  function lensBlock(name, l, body) {
    const d = l ? l.direction : "n/a";
    const c = dotClass(d);
    const label = ["worse", "better", "higher", "lower"].includes(d) ? DIR_WORDS[d] : d;
    return `<div class="lens"><div class="lens-top"><b>${name}</b>${c ? chip(c === "flat" ? "similar" : (c === "higher" || c === "lower" ? "similar" : c), label) : `<span class="small muted">${esc(label)}</span>`}</div>${body}
      ${l && l.source ? `<p class="src">Source: ${srcLink(l.source)}</p>` : ""}</div>`;
  }
  function openPanel(id) {
    const r = SC[id];
    if (!r) return;
    const L = r.lenses || {};
    const label = r.measure === "capital_per_resident" ? r.label : labelFor(id);
    let twins = `<p>Ward 24 ${esc(r.area)}: <b>${esc(valueText(r, r.unit || ""))}</b> ${esc(perFor(id, r))}; similar places about ${esc(expText(r, r.expected))}
      (normal range ${esc(expText(r, (r.normal_range || [])[0]))} to ${esc(expText(r, (r.normal_range || [])[1]))}). Gap ${esc(fmt(r.gap, "pct"))}${r.gap > 2 ? ` (about ${timesNum(r.gap + 1)} times)` : ""}${r.value === 0 ? " (none in this area)" : ""}.</p>
      <p>Holds with 5, 10 and 20 twins: ${r.robust_5_10_20_twins ? "yes" : (r.robust_5_10_20_twins === false ? "no" : "n/a")}. Verdict: ${esc(r.verdict)}.</p>`;
    const c = L.city || {};
    let city = c.percentile_among_cells != null ? `<p>Higher than about ${esc(fmt(c.percentile_among_cells, "int"))}% of Toronto areas. City median ${esc(expText(r, c.city_median))}; city-wide rate ${esc(expText(r, c.city_total))}. Gap to the city rate ${esc(fmt(c.gap_vs_city_total, "pct"))}.</p>` : `<p>${esc(c.direction || "Not available")}.</p>`;
    const s = L.standard || {};
    let std = s.standard ? `<p>${esc(s.standard.text)}</p><p class="small">Applied as: ${esc(s.standard.applies_as)}${s.meets === true ? " <b>Meets.</b>" : s.meets === false ? " <b>Does not meet.</b>" : ""}</p>
      <p class="src">Standard: <a href="${esc(s.standard.url)}">${esc(s.standard.source)}</a></p>` : `<p>No official standard applies.</p>`;
    const t = L.trend || {};
    let trend = t.trend_periods ? `<p>${esc(t.trend_periods[0])}: ${esc(expText(r, t.early))}; ${esc(t.trend_periods[1])}: ${esc(expText(r, t.late))} (${esc(fmt(t.own_change, "pct"))}).</p>
      <p class="small">Gap to similar places: ${esc(t.gap_twins_trend)}. Gap to the city: ${esc(t.gap_city_trend)}.</p>` : `<p>${r.measure === "canopy_2018" ? "Only one comparable year (2018)." : "One year of data only, so no trend."}</p>`;
    const lim = (LIMIT_MAP[r.domain] || []).concat(["Population since 2021"]).map((d) => LIMITS.find((l) => l.domain === d)).filter(Boolean);
    $("#panel-body").innerHTML = `
      <div class="meta">${chip(cellClass(r) === "neutral" ? "similar" : cellClass(r) === "few" ? "similar" : cellClass(r), DIR_WORDS[r.agreement_direction] || "Similar")} <span class="chip est">Estimate</span></div>
      <h3 id="panel-title">${esc(label)} · ${esc(r.area)}</h3>
      <p class="small muted">${esc(r.data_period || "")}. Residents: ${esc(r.residents_source || "2021 Census")}. ${r.small_area ? "Small area (under 5,000 residents): read with care." : ""}</p>
      <p>${esc(r.note)}</p>
      <p class="small"><b>${esc(r.agreement_note || "")}</b> · Data quality: ${esc(r.data_quality)}</p>
      ${lensBlock("Twins: similar places", L.twins, twins)}
      ${lensBlock("City: all of Toronto", L.city, city)}
      ${lensBlock("Standard: official target", L.standard, std)}
      ${lensBlock("Trend: over time", L.trend, trend)}
      <h4 class="small">Limits</h4><ul class="small">${lim.map((l) => `<li>${esc((ED.limits_plain || {})[l.domain] || l.detail)}</li>`).join("")}</ul>
      <p class="src">Row source: ${srcLink(r.source)}</p>`;
    const p = $("#panel");
    p.classList.add("open"); p.setAttribute("aria-hidden", "false");
    $("#scrim").hidden = false;
    $(".panel-close").focus();
  }
  function closePanel() {
    $("#panel").classList.remove("open"); $("#panel").setAttribute("aria-hidden", "true"); $("#scrim").hidden = true;
  }

  // ---------- boot
  async function boot() {
    const get = (n) => fetch(`data/${n}.json`).then((r) => (r.ok ? r.json() : null));
    const [sc, fi, li, ed, ch] = await Promise.all(["scorecard", "findings", "limits", "editorial", "changes"].map(get));
    SCROWS = sc.rows; SCROWS.forEach((r) => (SC[r.id] = r));
    fi.rows.forEach((f) => (FIND[f.id] = f));
    LIMITS = li.rows; ED = ed; CHANGES = ch; META = sc.meta;
    $("#updated").textContent = META.generated;
    $("#edition").textContent = CHANGES && CHANGES.edition ? CHANGES.edition : 1;
    renderHeadline(); renderGrid(); renderFindings(); renderQuestions(); renderChanges(); renderLimits(); renderHow();
    $("#show-all").addEventListener("click", () => setFilter(filter));
    $(".panel-close").addEventListener("click", closePanel);
    $("#scrim").addEventListener("click", closePanel);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closePanel(); });
    renderMap().catch((e) => { $("#map").textContent = "Map could not load."; console.error(e); });
  }
  boot().catch((e) => {
    document.querySelector("main").insertAdjacentHTML("afterbegin",
      '<div class="card"><p><b>Data could not load.</b> Open this page through a local web server (see the project README), not as a file.</p></div>');
    console.error(e);
  });
})();

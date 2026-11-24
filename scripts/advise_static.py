# The advisor as one self-contained page that needs no Python: the study's curves are written into the file and the
# calculation runs in the browser, so the page can be hosted anywhere and opened by anyone with the link.
#   python scripts/advise_static.py                  # writes out/dome_advisor.html
# The local page with the same answers is scripts/advise_page.py; the calculation they share is backend/advisor.py.
import argparse
import json
from pathlib import Path

from backend.advisor import LAYOUTS, OLD_DOME_NODES, Advisor

# The calculation, the same steps as backend/advisor.py: bracket the beamwidth between two reference antennas of its
# family (single beams, or arrays with sidelobes), blend their error curves, and find from which node count each
# measure stays below its target; the answer is the largest of those counts. answer() is Advisor.answer
CORE_JS = r"""
function measures(s) { return s ? ["width", "point", "sll"] : ["width", "point"]; }
function bracket(D, hpbw, s) {
  const w = D.width, t = s ? D.arrays : D.types;
  let lo = t[0], hi = t[t.length - 1];
  for (const x of t) if (w[x] <= hpbw && w[x] >= w[lo]) lo = x;
  for (const x of [...t].reverse()) if (w[x] >= hpbw && w[x] <= w[hi]) hi = x;
  if (w[lo] > hpbw) lo = t[0];
  if (w[hi] < hpbw) hi = t[t.length - 1];
  const k = lo === hi ? 0 : (Math.log(hpbw) - Math.log(w[lo])) / (Math.log(w[hi]) - Math.log(w[lo]));
  return [lo, hi, k];
}
function curve(D, measure, method, cal, hpbw, s) {
  const [lo, hi, k] = bracket(D, hpbw, s), c = D.curves[measure][method];
  return D.nodes.map((_, i) => (1 - k) * c[lo][cal][i] + k * c[hi][cal][i]);
}
function reach(D, e, target) {
  let i = e.length;
  while (i > 0 && e[i - 1] < target) i--;   // from index i on, the curve stays below the target
  if (i === e.length) return null;
  if (i === 0) return D.nodes[0];
  const x0 = Math.log(D.nodes[i - 1]), x1 = Math.log(D.nodes[i]);
  return Math.round(Math.exp(x0 + (x1 - x0) * (e[i - 1] - target) / (e[i - 1] - e[i])));
}
function needed(D, method, cal, hpbw, T, s) {
  const counts = measures(s).map(k => reach(D, curve(D, k, method, cal, hpbw, s), T[k]));
  return counts.includes(null) ? null : Math.max(...counts);
}
function errorsAt(D, method, hpbw, n, s) {
  if (n === null) return null;
  const x = Math.log(Math.min(Math.max(n, D.nodes[0]), D.nodes[D.nodes.length - 1])), lx = D.nodes.map(Math.log);
  let j = lx.findIndex(v => v >= x); if (j <= 0) j = 1;
  const f = (x - lx[j - 1]) / (lx[j] - lx[j - 1]), out = {};
  for (const k of measures(s)) { const row = curve(D, k, method, 1, hpbw, s); out[k] = row[j - 1] + f * (row[j] - row[j - 1]); }
  return out;
}
function narrowest(D, method, nodes, T, s) {
  const t = s ? D.arrays : D.types, w1 = Math.log(D.width[t[t.length - 1]]), w0 = Math.log(D.width[t[0]]);
  let best = null;
  for (let i = 0; i < 120; i++) {
    const h = Math.exp(w1 + (w0 - w1) * i / 119), n = needed(D, method, 1, h, T, s);
    if (n === null || n > nodes) break;
    best = h;
  }
  return best;
}
function answer(D, hpbw, T, method, s) {
  const t = s ? D.arrays : D.types, n = needed(D, method, 1, hpbw, T, s);
  return { nodes: n, uncalibrated: needed(D, method, 0, hpbw, T, s), errors: errorsAt(D, method, hpbw, n, s),
           narrower: hpbw < D.width[t[0]] - 0.5, wider: hpbw > 1.15 * D.width[t[t.length - 1]], maxNodes: D.nodes[D.nodes.length - 1] };
}
"""

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dome Advisor</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* layout: an instrument panel. Three inputs on a bench at the top, one large reading with its expected errors below, the guideline chart as the dial */
:root { --bg:#f3f7fa; --panel:#ffffff; --ink:#0c2340; --soft:#4d6074; --rule:#cfdae3; --cyan:#00a6d6; --navy:#0c2340; --orange:#d9541e; --warn:#b3401a;
  --display:"Barlow Condensed","Arial Narrow",sans-serif; --body:"IBM Plex Sans",system-ui,sans-serif; --data:"IBM Plex Mono",ui-monospace,monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#081424; --panel:#0f2238; --ink:#e6eef5; --soft:#9cb0c3; --rule:#264260; --cyan:#27b8e4; --navy:#8fd3ee; --orange:#f08a5d; --warn:#f08a5d; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#081424; --panel:#0f2238; --ink:#e6eef5; --soft:#9cb0c3; --rule:#264260; --cyan:#27b8e4; --navy:#8fd3ee; --orange:#f08a5d; --warn:#f08a5d; color-scheme:dark }
body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.55 var(--body); }
img { max-width:100%; }
.wrap { max-width:780px; margin:0 auto; padding:28px 16px 48px; display:flex; flex-direction:column; gap:22px; }
header { display:flex; align-items:center; gap:14px; padding-bottom:14px; border-bottom:3px solid var(--cyan); }
h1 { font:600 2.3rem/1 var(--display); letter-spacing:.02em; text-transform:uppercase; margin:0; }
header small { display:block; color:var(--soft); font-size:.85rem; margin-top:4px; }
h2 { font:600 1.1rem/1.3 var(--body); margin:0; text-wrap:balance; }
.lead { color:var(--soft); margin:4px 0 0; max-width:65ch; }
.bench { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:14px; background:var(--panel); border:1px solid var(--rule); padding:16px; }
.bench > div { min-width:0; }
fieldset { border:0; margin:0; padding:0; min-width:0; grid-column:span 2; } legend { padding:0; font-size:.74rem; letter-spacing:.07em; text-transform:uppercase; color:var(--soft); margin-bottom:5px; }
.seg { display:flex; border:1px solid var(--rule); border-radius:2px; overflow:hidden; }
.seg label { flex:1; margin:0; padding:9px 8px; text-align:center; font:500 .86rem var(--body); letter-spacing:0; text-transform:none; color:var(--ink); background:var(--bg); cursor:pointer; }
.seg label + input + label { border-left:1px solid var(--rule); }
.seg input { position:absolute; opacity:0; width:1px; height:1px; }
.seg input:checked + label { background:var(--navy); color:var(--panel); }
.seg input:focus-visible + label { outline:2px solid var(--cyan); outline-offset:-2px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:14px; }
.tiles div { background:var(--panel); border:1px solid var(--rule); padding:10px 14px; }
.tiles span { display:block; font-size:.74rem; letter-spacing:.07em; text-transform:uppercase; color:var(--soft); }
.tiles b { font:500 1.35rem var(--data); font-variant-numeric:tabular-nums; }
details { grid-column:1 / -1; } summary { cursor:pointer; color:var(--soft); font-size:.85rem; }
.more { display:grid; grid-template-columns:repeat(3, 1fr); gap:14px; align-items:end; }
h3 { font:600 .9rem var(--body); margin:16px 0 8px; padding-top:12px; border-top:1px solid var(--rule); }
@media (max-width:520px) { .more { grid-template-columns:1fr; } }
label { display:block; font-size:.74rem; letter-spacing:.07em; text-transform:uppercase; color:var(--soft); margin-bottom:5px; }
input, select { width:100%; box-sizing:border-box; font:500 1.05rem var(--data); padding:9px 10px; border:1px solid var(--rule); border-radius:2px; background:var(--bg); color:var(--ink); }
input:focus-visible, select:focus-visible { outline:2px solid var(--cyan); outline-offset:1px; }
.reading { border-left:5px solid var(--cyan); padding:4px 0 4px 18px; }
.reading p { margin:0; max-width:65ch; }
.reading .big { font:600 clamp(2.6rem, 9vw, 4.2rem)/1.05 var(--display); letter-spacing:.01em; margin:6px 0; font-variant-numeric:tabular-nums; }
.reading .sub { color:var(--soft); font-size:.92rem; }
.reading.problem { border-left-color:var(--warn); } .reading.problem .big { font-size:1.5rem; color:var(--warn); }
strong.warn { color:var(--warn); }
ul { margin:0; padding-left:20px; display:flex; flex-direction:column; gap:5px; max-width:68ch; }
figure { margin:0; background:var(--panel); border:1px solid var(--rule); padding:12px 8px 6px; }
figure svg { display:block; width:100%; height:auto; }
.legend { display:flex; flex-wrap:wrap; gap:6px 18px; padding:0 8px 8px; font:.8rem var(--data); color:var(--soft); }
.legend span { display:inline-flex; align-items:center; gap:7px; } .legend i { width:22px; height:3px; display:inline-block; }
.legend b { width:11px; height:11px; border-radius:50%; background:var(--ink); display:inline-block; }
figure text { font-family:var(--data); font-size:11px; fill:var(--soft); }
figure .axis-title { font-family:var(--body); font-size:12px; fill:var(--ink); }
.fine { color:var(--soft); font-size:.86rem; max-width:70ch; margin:0; }
footer { border-top:1px solid var(--rule); padding-top:12px; color:var(--soft); font-size:.84rem; }
</style></head><body>
<div class="wrap">
<header>
<div><h1>Dome Advisor</h1><small>Wireless Reconfigurable Antenna Dome</small></div>
</header>
<div><h2>How many nodes does the dome need?</h2>
<p class="lead">Choose the kind of antenna under test and enter its size. The answer updates as you type.</p></div>
<div class="bench">
<fieldset><legend>Kind of antenna</legend><div class="seg">
<input type="radio" name="kind" id="kind_array" value="array" checked><label for="kind_array">Array with sidelobes</label>
<input type="radio" name="kind" id="kind_single" value="single"><label for="kind_single">Single beam</label>
</div></fieldset>
<div><label for="size_cm">Antenna size (cm)</label><input id="size_cm" title="The width of the radiating part (the aperture), not the circuit board" inputmode="decimal" value="3"></div>
<div><label for="freq_ghz">Frequency (GHz)</label><input id="freq_ghz" inputmode="decimal" value="28"></div>
<details><summary>More options</summary>
<h3>Errors you accept</h3><div class="more">
<div><label for="width">Beamwidth (%)</label><input id="width" inputmode="decimal" value="10"></div>
<div><label for="point">Direction (% of beamwidth)</label><input id="point" inputmode="decimal" value="10"></div>
<div id="sll_box"><label for="sll">Sidelobe level (dB)</label><input id="sll" inputmode="decimal" value="2"></div>
</div>
<h3>Measurement</h3><div class="more">
<div><label for="distance_cm">Distance to nodes (cm)</label><input id="distance_cm" inputmode="decimal" value="77"></div>
<div><label for="layout">Node layout</label><select id="layout"></select></div>
<div><label for="method">Method</label><select id="method"></select></div>
</div></details>
</div>
<div class="reading" id="reading" role="status" aria-live="polite"></div>
<div class="tiles" id="tiles"></div>
<ul id="notes"></ul>
<figure><div class="legend" id="legend" aria-hidden="true"></div>
<svg id="chart" viewBox="0 0 720 430" role="img" aria-label="Nodes needed against antenna beamwidth, for a single beam and for an array with sidelobes, with this antenna marked on the line of its kind"></svg></figure>
<p class="fine" id="fine"></p>
<footer>Dome Advisor, subgroup 3 (backend) of the bachelor graduation project Wireless Reconfigurable Antenna Dome, TU Delft, 2026. A student project page, made by Sihan Chen and Tytus Glab.</footer>
</div>
<script>
const ALL = __DATA__;
let D = ALL.dome;   // the study of the chosen node layout
__CORE__
const LIMITS = { size_cm: [0.01, 1000, "Antenna size"], freq_ghz: [0.1, 300, "Frequency"], width: [1, 100, "Beamwidth error"], point: [1, 100, "Beam direction error"], sll: [0.1, 20, "Sidelobe level error"], distance_cm: [1, 10000, "Distance to the nodes"] };
const $ = id => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
function el(name, attrs, text) { const e = document.createElementNS(SVG, name); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text !== undefined) e.textContent = text; return e; }

function drawChart(method, targets, mark, array) {
  const svg = $("chart"); svg.replaceChildren();
  const L = 62, R = 16, T = 44, B = 46, W = 720, H = 430;
  const w0 = Math.min(D.width[D.types[0]], ...D.arrays.map(t => D.width[t])), w1 = D.width[D.types[D.types.length - 1]], n0 = D.nodes[0], n1 = D.nodes[D.nodes.length - 1];
  const x = h => L + (W - L - R) * (Math.log(h) - Math.log(w0)) / (Math.log(w1) - Math.log(w0));
  const y = n => H - B - (H - B - T) * (Math.log(n) - Math.log(n0)) / (Math.log(n1) - Math.log(n0));
  for (const n of D.nodes) {
    svg.append(el("line", { x1: L, x2: W - R, y1: y(n), y2: y(n), stroke: "var(--rule)", "stroke-width": 1 }));
    svg.append(el("text", { x: L - 8, y: y(n) + 4, "text-anchor": "end" }, n));
  }
  for (const h of [8, 10, 15, 20, 30, 45, 60, 90, 140]) if (h >= w0 && h <= w1) {
    svg.append(el("line", { x1: x(h), x2: x(h), y1: H - B, y2: H - B + 5, stroke: "var(--soft)", "stroke-width": 1 }));
    svg.append(el("text", { x: x(h), y: H - B + 18, "text-anchor": "middle" }, h));
  }
  for (const a of [7, 5, 4, 3, 2, 1.5, 1, 0.5]) { const h = 60 / a; if (h >= w0 && h <= w1) {
    svg.append(el("line", { x1: x(h), x2: x(h), y1: T, y2: T - 5, stroke: "var(--soft)", "stroke-width": 1 }));
    svg.append(el("text", { x: x(h), y: T - 9, "text-anchor": "middle" }, a)); } }
  svg.append(el("rect", { x: L, y: T, width: W - L - R, height: H - B - T, fill: "none", stroke: "var(--soft)", "stroke-width": 1 }));
  svg.append(el("text", { x: (L + W - R) / 2, y: H - 8, "text-anchor": "middle", class: "axis-title" }, "Half-power beamwidth of the antenna (degrees)"));
  svg.append(el("text", { x: (L + W - R) / 2, y: 14, "text-anchor": "middle", class: "axis-title" }, "Antenna aperture (wavelengths)"));
  svg.append(el("text", { x: 14, y: (T + H - B) / 2, "text-anchor": "middle", class: "axis-title", transform: `rotate(-90 14 ${(T + H - B) / 2})` }, "Evenly spread nodes needed"));
  svg.append(el("line", { x1: L, x2: W - R, y1: y(D.oldDomeNodes), y2: y(D.oldDomeNodes), stroke: "var(--soft)", "stroke-width": 1.2, "stroke-dasharray": "5 4" }));
  svg.append(el("text", { x: W - R - 6, y: y(D.oldDomeNodes) - 5, "text-anchor": "end" }, "previous dome, " + D.oldDomeNodes + " nodes"));
  const series = [[D.types, false, "var(--cyan)", "single beam"], [D.arrays, true, "var(--orange)", "array with sidelobes"]];
  series.sort((a, b) => (a[1] === array) - (b[1] === array));   // the chosen kind last, so it is drawn on top
  const legend = $("legend"); legend.replaceChildren();
  series.forEach(([family, s, color, name]) => {
    const chosen = s === array, item = document.createElement("span"), line = document.createElement("i");
    line.style.background = chosen ? color : "var(--rule)"; item.append(line, name + (chosen ? "" : ", for comparison")); legend.prepend(item);
    if (!family.length) return;
    const a = Math.log(D.width[family[0]]), b = Math.log(D.width[family[family.length - 1]]);
    let d = "", pen = false;
    for (let i = 0; i < 80; i++) {
      const h = Math.exp(a + (b - a) * i / 79), n = needed(D, method, 1, h, targets, s);
      if (n === null) { pen = false; continue; }
      d += (pen ? "L" : "M") + x(h).toFixed(1) + " " + y(n).toFixed(1) + " "; pen = true;
    }
    svg.append(el("path", { d: d, fill: "none", stroke: chosen ? color : "var(--rule)", "stroke-width": chosen ? 2.8 : 1.6, "stroke-linejoin": "round" }));
  });
  const dot = document.createElement("span"); dot.append(document.createElement("b"), "your antenna"); legend.append(dot);
  if (mark && mark[1]) {
    const mx = x(Math.min(Math.max(mark[0], w0), w1)), my = y(mark[1]);
    svg.append(el("circle", { cx: mx, cy: my, r: 8, fill: "var(--ink)", stroke: "var(--panel)", "stroke-width": 2.5 }));
  }
}

function update() {
  D = ALL[$("layout").value];
  $("fine").textContent = `From a sampling study on antennas computed in MATLAB, measured in simulation, with ${D.nodes[0]} to ${D.nodes[D.nodes.length - 1]} nodes ${D.place}. Each node has a 2 dB gain error before calibration. Beamwidth is taken as 60 degrees divided by the antenna size in wavelengths.`;
  const reading = $("reading"), notes = $("notes"), tiles = $("tiles"), method = $("method").value, array = $("kind_array").checked, v = {};
  notes.replaceChildren(); tiles.replaceChildren(); reading.className = "reading"; $("sll_box").hidden = !array;
  for (const k in LIMITS) {
    const [lo, hi, name] = LIMITS[k], x = Number($(k).value.replace(",", "."));
    const problem = !isFinite(x) || $(k).value.trim() === "" ? name + " must be a number." : (x < lo || x > hi) ? `${name} must be between ${lo} and ${hi}.` : null;
    if (problem) { reading.className = "reading problem"; reading.innerHTML = '<p class="big"></p>'; reading.firstChild.textContent = problem; drawChart(method, { width: 10, point: 10, sll: 2 }, null, array); return; }
    v[k] = x;
  }
  const T = { width: v.width, point: v.point, sll: v.sll };
  const aperture = v.size_cm * v.freq_ghz / 29.9792458, hpbw = Math.min(60 / aperture, 180), a = answer(D, hpbw, T, method, array), top = a.maxNodes;
  const kind = array ? "an array with sidelobes" : "a single beam";
  reading.innerHTML = '<p></p><p class="big"></p><p class="sub"></p>';
  reading.children[0].textContent = `For ${kind}, ${hpbw.toFixed(0)} degrees wide (${(60 / hpbw).toFixed(1)} wavelengths across), use`;
  reading.children[1].textContent = a.nodes ? `about ${a.nodes} nodes` : `more than ${top} nodes`;
  reading.children[2].textContent = `${D.place[0].toUpperCase() + D.place.slice(1)}, with calibration, reconstructed with ${method}. Targets: beamwidth within ${v.width} %, beam direction within ${v.point} % of the beamwidth` + (array ? `, sidelobe level within ${v.sll} dB.` : ".");
  if (a.errors) {
    const shown = [["Beamwidth off by", `about ${a.errors.width.toFixed(0)} %`], ["Beam direction off by", `about ${(a.errors.point * hpbw / 100).toFixed(1)}\u00b0`]];
    if (array) shown.push(["Sidelobe level off by", `about ${a.errors.sll.toFixed(1)} dB`]);
    for (const [name, value] of shown) { const d = document.createElement("div"), l = document.createElement("span"), b = document.createElement("b"); l.textContent = name; b.textContent = value; d.append(l, b); tiles.append(d); }
  }
  const far = 2 * v.size_cm * v.size_cm * v.freq_ghz / 29.9792458;
  if (far > v.distance_cm) { const li = document.createElement("li"), b = document.createElement("strong"); b.className = "warn"; b.textContent = "Too large for this dome. ";
    li.append(b, `The far field of this antenna starts at ${far.toFixed(0)} cm and the nodes are at ${v.distance_cm} cm. At this distance the largest antenna is ${Math.sqrt(v.distance_cm * 29.9792458 / v.freq_ghz / 2).toFixed(1)} cm. More nodes do not fix this.`); notes.append(li); }
  const lines = [`Without calibration: ${a.uncalibrated ? "about " + a.uncalibrated + " nodes" : "not reached with up to " + top + " nodes"}.`];
  if (a.narrower) lines.push(`This beam is narrower than any ${array ? "array" : "single-beam antenna"} in the study, so the answer is a lower bound.` + ($("layout").value === "dome" ? " The ideal layout, under More options, has narrower ones." : ""));
  if (a.wider) lines.push(`This beam is wider than any ${array ? "array" : "single-beam antenna"} in the study; the answer is that of the widest one.`);
  for (const t of lines) { const li = document.createElement("li"); li.textContent = t; notes.append(li); }
  drawChart(method, T, [hpbw, a.nodes], array);
}
for (const k in ALL) { const o = document.createElement("option"); o.value = k; o.textContent = ALL[k].name; $("layout").append(o); }
for (const m of D.methods) { const o = document.createElement("option"); o.textContent = m; o.selected = m === "RBF"; $("method").append(o); }
for (const id of ["kind_array", "kind_single", "size_cm", "freq_ghz", "width", "point", "sll", "distance_cm", "layout", "method"]) $(id).addEventListener("input", update);
update();
</script>
</body></html>
"""


# The numbers the page needs: methods, node counts, the two families of reference types with their beamwidths, and per
# measure the error curves as [uncalibrated, calibrated]; the sidelobe level only for the arrays, which have one
def data(adv):
    kinds = adv.types + adv.arrays
    return {"name": adv.name, "place": adv.place, "methods": adv.methods, "nodes": adv.nodes, "types": adv.types, "arrays": adv.arrays, "oldDomeNodes": OLD_DOME_NODES,
            "width": {t: float(adv.width[t]) for t in kinds},  # full precision, so the page and backend/advisor.py agree to the node
            "curves": {k: {m: {t: [[adv.lookup[(k, m, t, n, c)] for n in adv.nodes] for c in ("0", "1")] for t in (adv.arrays if k == "sll" else kinds)}
                           for m in adv.methods} for k in ("width", "point", "sll")}}


# advs: one Advisor per node layout, the first one shown when the page opens
def build(advs):
    return PAGE.replace("__DATA__", json.dumps({k: data(a) for k, a in advs.items()}, separators=(",", ":"))).replace("__CORE__", CORE_JS)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("out/dome_advisor.html"))
    args = p.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build({k: Advisor(k) for k in LAYOUTS}))
    print(f"wrote {args.out}")

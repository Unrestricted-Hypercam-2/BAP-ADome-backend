# The advisor as one self-contained page that needs no Python: the study's curves are written into the file and the
# calculation runs in the browser, so the page can be hosted anywhere and opened by anyone with the link.
#   python scripts/advise_static.py                  # writes out/dome_advisor.html
# The local page with the same answers is scripts/advise_page.py; the calculation they share is backend/advisor.py.
import argparse
import json
from pathlib import Path

from backend.advisor import Advisor

# The calculation, the same steps as backend/advisor.py: bracket the beamwidth between two reference antennas,
# blend their error curves, find where the blend drops below the target
CORE_JS = r"""
function bracket(D, hpbw) {
  const w = D.width, t = D.types;
  let lo = t[0], hi = t[t.length - 1];
  for (const x of t) if (w[x] <= hpbw && w[x] >= w[lo]) lo = x;
  for (const x of [...t].reverse()) if (w[x] >= hpbw && w[x] <= w[hi]) hi = x;
  if (w[lo] > hpbw) lo = t[0];
  if (w[hi] < hpbw) hi = t[t.length - 1];
  const k = lo === hi ? 0 : (Math.log(hpbw) - Math.log(w[lo])) / (Math.log(w[hi]) - Math.log(w[lo]));
  return [lo, hi, k];
}
function needed(D, method, cal, hpbw, error) {
  const [lo, hi, k] = bracket(D, hpbw), c = D.curves[method], n = D.nodes;
  const e = n.map((_, i) => (1 - k) * c[lo][cal][i] + k * c[hi][cal][i]);
  const i = e.findIndex(v => v < error);
  if (i < 0) return null;
  if (i === 0) return n[0];
  const x0 = Math.log(n[i - 1]), x1 = Math.log(n[i]);
  return Math.round(Math.exp(x0 + (x1 - x0) * (e[i - 1] - error) / (e[i - 1] - e[i])));
}
function advise(D, hpbw, error, method) {
  const reach = {};
  for (const m of D.methods) reach[m] = needed(D, m, 1, hpbw, error);
  let best = null;
  for (const m of D.methods) if (reach[m] && (best === null || reach[m] < reach[best])) best = m;
  if (!(best && best !== method && reach[best] < (reach[method] || Infinity))) best = null;
  let array = null;
  if (hpbw < D.width.horn) {
    const i = D.curves[method].array[1].findIndex(v => v < error);
    array = i < 0 ? false : D.nodes[i];
  }
  return { calibrated: reach[method], uncalibrated: needed(D, method, 0, hpbw, error),
           lowerBound: hpbw < D.width[D.types[0]] - 0.5, best: best, bestNodes: best ? reach[best] : null,
           array: array, maxNodes: D.nodes[D.nodes.length - 1] };
}
"""

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dome Advisor</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* layout: an instrument panel. Inputs on a bench at the top, one large reading below, the guideline chart as the dial */
:root { --bg:#f3f7fa; --panel:#ffffff; --ink:#0c2340; --soft:#4d6074; --rule:#cfdae3; --cyan:#00a6d6; --navy:#0c2340; --orange:#d9541e; --warn:#b3401a;
  --display:"Barlow Condensed","Arial Narrow",sans-serif; --body:"IBM Plex Sans",system-ui,sans-serif; --data:"IBM Plex Mono",ui-monospace,monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#081424; --panel:#0f2238; --ink:#e6eef5; --soft:#9cb0c3; --rule:#264260; --cyan:#27b8e4; --navy:#8fd3ee; --orange:#f08a5d; --warn:#f08a5d; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#081424; --panel:#0f2238; --ink:#e6eef5; --soft:#9cb0c3; --rule:#264260; --cyan:#27b8e4; --navy:#8fd3ee; --orange:#f08a5d; --warn:#f08a5d; color-scheme:dark }
body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.55 var(--body); }
img { max-width:100%; }
.wrap { max-width:780px; margin:0 auto; padding:28px 16px 48px; display:flex; flex-direction:column; gap:22px; }
header { display:flex; align-items:center; gap:14px; padding-bottom:14px; border-bottom:3px solid var(--cyan); }
header svg { flex:none; }
h1 { font:600 2.3rem/1 var(--display); letter-spacing:.02em; text-transform:uppercase; margin:0; }
header small { display:block; color:var(--soft); font-size:.85rem; margin-top:4px; }
h2 { font:600 1.1rem/1.3 var(--body); margin:0; text-wrap:balance; }
.lead { color:var(--soft); margin:4px 0 0; max-width:65ch; }
.bench { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:14px; background:var(--panel); border:1px solid var(--rule); padding:16px; }
.bench > div { min-width:0; }
label { display:block; font-size:.74rem; letter-spacing:.07em; text-transform:uppercase; color:var(--soft); margin-bottom:5px; }
input, select { width:100%; box-sizing:border-box; font:500 1.05rem var(--data); padding:9px 10px; border:1px solid var(--rule); border-radius:2px; background:var(--bg); color:var(--ink); }
input:focus-visible, select:focus-visible { outline:2px solid var(--cyan); outline-offset:1px; }
.reading { border-left:5px solid var(--cyan); padding:4px 0 4px 18px; }
.reading p { margin:0; max-width:65ch; }
.reading .big { font:600 clamp(2.6rem, 9vw, 4.2rem)/1.05 var(--display); letter-spacing:.01em; margin:6px 0; font-variant-numeric:tabular-nums; }
.reading .sub { color:var(--soft); font-size:.92rem; }
.reading.problem { border-left-color:var(--warn); } .reading.problem .big { font-size:1.5rem; color:var(--warn); }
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
<svg width="60" height="40" viewBox="0 0 52 34" role="img" aria-label="Dome with nodes">
<path d="M3 31 A23 23 0 0 1 49 31 Z" fill="none" stroke="var(--ink)" stroke-width="2.2"/>
<g fill="var(--cyan)"><circle cx="26" cy="8" r="2.6"/><circle cx="15" cy="13" r="2.6"/><circle cx="37" cy="13" r="2.6"/><circle cx="8" cy="23" r="2.6"/><circle cx="44" cy="23" r="2.6"/><circle cx="26" cy="20" r="2.6"/></g></svg>
<div><h1>Dome Advisor</h1><small>Wireless Reconfigurable Antenna Dome</small></div>
</header>
<div><h2>How many nodes does the dome need?</h2>
<p class="lead">Enter the antenna under test and the error you accept in its main beam. The answer updates as you type.</p></div>
<div class="bench">
<div><label for="size_cm">Antenna size (cm)</label><input id="size_cm" inputmode="decimal" value="3"></div>
<div><label for="freq_ghz">Frequency (GHz)</label><input id="freq_ghz" inputmode="decimal" value="28"></div>
<div><label for="error">Acceptable error (dB)</label><input id="error" inputmode="decimal" value="1"></div>
<div><label for="method">Interpolation method</label><select id="method"></select></div>
</div>
<div class="reading" id="reading" role="status" aria-live="polite"></div>
<ul id="notes"></ul>
<figure><div class="legend" aria-hidden="true"><span><i style="background:var(--navy)"></i>error below 0.5 dB</span><span><i style="background:var(--cyan)"></i>error below 1 dB</span><span><i style="background:var(--orange)"></i>error below 2 dB</span><span><b></b>your antenna</span></div>
<svg id="chart" viewBox="0 0 720 430" role="img" aria-label="Nodes needed against antenna beamwidth for errors of 0.5, 1 and 2 dB, with this antenna marked"></svg></figure>
<p class="fine">From a sampling study on synthetic antennas. Nodes are spread evenly down to 75 degrees from the top of the dome, and each node has a 2 dB gain error before calibration. Beamwidth is taken as 60 degrees divided by the antenna size in wavelengths. The numbers will change when the study is rerun on the real node positions.</p>
<footer>Dome Advisor, subgroup 3 (backend) of the bachelor graduation project Wireless Reconfigurable Antenna Dome, TU Delft, 2026. A student project page, made by Sihan Chen and Tytus Glab.</footer>
</div>
<script>
const D = __DATA__;
__CORE__
const LIMITS = { size_cm: [0.01, 1000, "Antenna size"], freq_ghz: [0.1, 300, "Frequency"], error: [0.05, 20, "Acceptable error"] };
const $ = id => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
function el(name, attrs, text) { const e = document.createElementNS(SVG, name); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text !== undefined) e.textContent = text; return e; }

function drawChart(method, mark) {
  const svg = $("chart"); svg.replaceChildren();
  const L = 62, R = 16, T = 44, B = 46, W = 720, H = 430;
  const w0 = D.width[D.types[0]], w1 = D.width[D.types[D.types.length - 1]], n0 = D.nodes[0], n1 = D.nodes[D.nodes.length - 1];
  const x = h => L + (W - L - R) * (Math.log(h) - Math.log(w0)) / (Math.log(w1) - Math.log(w0));
  const y = n => H - B - (H - B - T) * (Math.log(n) - Math.log(n0)) / (Math.log(n1) - Math.log(n0));
  for (const n of D.nodes) {
    svg.append(el("line", { x1: L, x2: W - R, y1: y(n), y2: y(n), stroke: "var(--rule)", "stroke-width": 1 }));
    svg.append(el("text", { x: L - 8, y: y(n) + 4, "text-anchor": "end" }, n));
  }
  for (const h of [20, 30, 45, 60, 90, 140]) if (h >= w0 && h <= w1) {
    svg.append(el("line", { x1: x(h), x2: x(h), y1: H - B, y2: H - B + 5, stroke: "var(--soft)", "stroke-width": 1 }));
    svg.append(el("text", { x: x(h), y: H - B + 18, "text-anchor": "middle" }, h));
  }
  for (const a of [3, 2, 1.5, 1, 0.5]) { const h = 60 / a; if (h >= w0 && h <= w1) {
    svg.append(el("line", { x1: x(h), x2: x(h), y1: T, y2: T - 5, stroke: "var(--soft)", "stroke-width": 1 }));
    svg.append(el("text", { x: x(h), y: T - 9, "text-anchor": "middle" }, a)); } }
  svg.append(el("rect", { x: L, y: T, width: W - L - R, height: H - B - T, fill: "none", stroke: "var(--soft)", "stroke-width": 1 }));
  svg.append(el("text", { x: (L + W - R) / 2, y: H - 8, "text-anchor": "middle", class: "axis-title" }, "Half-power beamwidth of the antenna (degrees)"));
  svg.append(el("text", { x: (L + W - R) / 2, y: 14, "text-anchor": "middle", class: "axis-title" }, "Antenna aperture (wavelengths)"));
  svg.append(el("text", { x: 14, y: (T + H - B) / 2, "text-anchor": "middle", class: "axis-title", transform: `rotate(-90 14 ${(T + H - B) / 2})` }, "Evenly spread nodes needed"));
  const series = [[0.5, "var(--navy)"], [1, "var(--cyan)"], [2, "var(--orange)"]];
  series.forEach(([err, color], s) => {
    let d = "", pen = false;
    for (let i = 0; i < 80; i++) {
      const h = Math.exp(Math.log(w0) + (Math.log(w1) - Math.log(w0)) * i / 79), n = needed(D, method, 1, h, err);
      if (n === null) { pen = false; continue; }
      d += (pen ? "L" : "M") + x(h).toFixed(1) + " " + y(n).toFixed(1) + " "; pen = true;
    }
    svg.append(el("path", { d: d, fill: "none", stroke: color, "stroke-width": 2.6, "stroke-linejoin": "round" }));
  });
  if (mark && mark[1]) {
    const mx = x(Math.min(Math.max(mark[0], w0), w1)), my = y(mark[1]);
    svg.append(el("circle", { cx: mx, cy: my, r: 8, fill: "var(--ink)", stroke: "var(--panel)", "stroke-width": 2.5 }));
  }
}

function update() {
  const reading = $("reading"), notes = $("notes"), method = $("method").value, v = {};
  notes.replaceChildren(); reading.className = "reading";
  for (const k in LIMITS) {
    const [lo, hi, name] = LIMITS[k], x = Number($(k).value.replace(",", "."));
    const problem = !isFinite(x) || $(k).value.trim() === "" ? name + " must be a number." : (x < lo || x > hi) ? `${name} must be between ${lo} and ${hi}.` : null;
    if (problem) { reading.className = "reading problem"; reading.innerHTML = '<p class="big"></p>'; reading.firstChild.textContent = problem; drawChart(method, null); return; }
    v[k] = x;
  }
  const aperture = v.size_cm * v.freq_ghz / 29.9792458, hpbw = Math.min(60 / aperture, 180), a = advise(D, hpbw, v.error, method), top = a.maxNodes;
  const head = a.calibrated ? `${a.lowerBound ? "more than" : "about"} ${a.calibrated} nodes` : `not reached with ${top} nodes`;
  reading.innerHTML = '<p></p><p class="big"></p><p class="sub"></p>';
  reading.children[0].textContent = `To keep the interpolation error in the main beam below ${v.error} dB with ${method}, use`;
  reading.children[1].textContent = head;
  reading.children[2].textContent = `Spread evenly over the dome, with calibration. This antenna has a beamwidth of about ${hpbw.toFixed(0)} degrees and is ${(60 / hpbw).toFixed(1)} wavelengths across.`;
  const lines = [`Without calibration: ${a.uncalibrated ? "about " + a.uncalibrated + " nodes" : "not reached with up to " + top + " nodes"}.`];
  if (a.best) lines.push(`${a.best} needs the fewest nodes here, about ${a.bestNodes}` + (a.best === "Lobe+RBF" ? ", but it assumes the antenna has one clean beam." : "."));
  if (a.lowerBound) lines.push("This beam is narrower than any single-beam antenna in the study, so the number is a lower bound.");
  if (a.array !== null) lines.push("If the antenna is an array with sidelobes: " + (a.array ? `about ${a.array} nodes.` : `not reached with up to ${top} nodes. The dome can still find where such a beam points.`));
  for (const t of lines) { const li = document.createElement("li"); li.textContent = t; notes.append(li); }
  drawChart(method, [hpbw, a.calibrated]);
}
for (const m of D.methods) { const o = document.createElement("option"); o.textContent = m; o.selected = m === "RBF"; $("method").append(o); }
for (const id of ["size_cm", "freq_ghz", "error", "method"]) $(id).addEventListener("input", update);
update();
</script>
</body></html>
"""


# The numbers the page needs: methods, node counts, reference beamwidths and the error curves, [uncalibrated, calibrated]
def data(adv):
    kinds = adv.types + ["array"]
    return {"methods": adv.methods, "nodes": adv.nodes, "types": adv.types, "width": {t: float(adv.width[t]) for t in kinds},  # full precision, so the page and backend/advisor.py agree to the node
            "curves": {m: {t: [[adv.lookup[(m, t, n, c)] for n in adv.nodes] for c in ("0", "1")] for t in kinds} for m in adv.methods}}


def build(adv):
    return PAGE.replace("__DATA__", json.dumps(data(adv), separators=(",", ":"))).replace("__CORE__", CORE_JS)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("out/dome_advisor.html"))
    args = p.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build(Advisor()))
    print(f"wrote {args.out}")

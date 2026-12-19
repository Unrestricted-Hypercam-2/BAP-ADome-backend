# The advisor as a page with two tabs (the advisor and a user guide): fill in the antenna's size and the frequency, read how many nodes the dome needs and which
# slots to fill. Runs on the hub laptop without internet; the calculation is sampling_study/advisor.py.
#   python -m sampling_study.advisor_page            # opens http://localhost:8050
#   python -m sampling_study.advisor_page --port 8060 --no-open
import argparse
import csv
import html
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
from scipy.spatial import ConvexHull

from sampling_study.advisor import BEAMWIDTH, TOO_FEW, VERIFIED, DOME_RADIUS_CM, NAME, SLOTS, SPACING, TARGET, UNIT, advise, beamwidth, far_field_cm, rule, rule_range, slots_to_fill
from sampling_study.node_placements import largest_hole
from backend.geom import sph2cart

CSS = """
:root { --cyan:#00A6D6; --navy:#0C2340; --ink:#1d2b3a; --muted:#5b6b7b; --line:#dfe6ec; --bg:#f4f6f8; --red:#c3312d; --green:#237032; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 Roboto, Arial, Helvetica, sans-serif; }
header { background:var(--navy); color:#fff; }
.bar { max-width:1080px; margin:0 auto; padding:0 20px; display:flex; align-items:center; gap:24px; height:56px; }
.brand { font-weight:700; letter-spacing:.02em; } .brand b { color:var(--cyan); }
nav { margin-left:auto; display:flex; gap:4px; }
nav a { color:#cfd8e2; text-decoration:none; padding:17px 14px; border-bottom:3px solid transparent; }
nav a.on, nav a:hover { color:#fff; border-bottom-color:var(--cyan); }
main { max-width:1080px; margin:0 auto; padding:24px 20px 48px; }
h1 { font-size:1.6rem; margin:0 0 4px; color:var(--navy); } h2 { font-size:1.05rem; margin:0 0 12px; color:var(--navy); }
.lead { color:var(--muted); margin:0 0 20px; }
.grid { display:grid; grid-template-columns:320px 1fr; gap:20px; align-items:start; }
@media (max-width:820px) { .grid { grid-template-columns:1fr; } }
.card { background:#fff; border:1px solid var(--line); border-radius:6px; padding:20px; margin-bottom:20px; }
label { display:grid; grid-template-columns:1fr 92px 34px; align-items:center; gap:8px; margin:8px 0; }
input { font:inherit; padding:6px 8px; width:100%; border:1px solid #b8c4cf; border-radius:4px; }
input:focus { outline:2px solid var(--cyan); border-color:var(--cyan); }
.or { color:var(--muted); font-size:.85rem; margin:10px 0 2px; }
details summary { cursor:pointer; color:var(--navy); font-weight:600; margin:14px 0 4px; }
button, .btn { display:inline-block; font:inherit; font-weight:600; padding:9px 18px; margin-top:14px; background:var(--navy); color:#fff; border:0; border-radius:4px; cursor:pointer; text-decoration:none; }
button:hover, .btn:hover { background:#1a3a63; }
a:focus-visible, button:focus-visible, summary:focus-visible, canvas:focus-visible, input:focus-visible { outline:3px solid var(--cyan); outline-offset:2px; }
.grid > div:first-child { position:sticky; top:16px; }
.off { opacity:.5; }
@media (max-width:520px) { .bar { height:auto; flex-wrap:wrap; padding:8px 16px; } nav a { padding:8px 10px; } .grid > div:first-child { position:static; } }
.label { color:var(--muted); font-size:.85rem; text-transform:uppercase; letter-spacing:.06em; margin:0; }
.big { font-size:2.6rem; font-weight:700; color:var(--navy); margin:0; line-height:1.2; }
.big.warn { font-size:1.6rem; color:var(--red); }
.tag { display:inline-block; background:#e5f6fb; color:#00698a; border-radius:12px; padding:2px 10px; font-size:.85rem; margin:6px 0; }
.sub { color:var(--muted); margin:4px 0 0; }
table { border-collapse:collapse; width:100%; margin-top:6px; } td, th { padding:7px 8px; border-bottom:1px solid var(--line); text-align:left; white-space:nowrap; } th { color:var(--muted); font-weight:500; font-size:.85rem; }
.ok { color:var(--green); font-weight:600; } .no { color:var(--red); font-weight:600; }
.alert { border-left:4px solid var(--cyan); background:#f0f9fc; padding:8px 12px; margin:12px 0 0; font-size:.9rem; }
.alert.warn { border-color:var(--red); background:#fbefee; }
.small { color:var(--muted); font-size:.85rem; }
figure { margin:0; text-align:center; } figcaption { color:var(--muted); font-size:.85rem; } canvas { max-width:100%; cursor:grab; touch-action:none; }
.legend { color:var(--muted); font-size:.85rem; display:flex; flex-wrap:wrap; gap:6px 18px; justify-content:center; margin:6px 0 0; }
.guide { max-width:760px; } .guide h2 { margin-top:8px; } .guide ol, .guide ul { padding-left:20px; } .guide li { margin:4px 0; }
code { background:#eef2f5; padding:1px 5px; border-radius:3px; }
footer { color:var(--muted); font-size:.8rem; text-align:center; padding:0 20px 24px; }
"""


# The frame of every page: the bar with the two tabs, the page itself and a footer
def frame(body, tab):
    on = lambda t: " class=on" if t == tab else ""
    return (f"<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>Antenna Dome Advisor</title><style>{CSS}</style>"
            f"<header><div class=bar><span class=brand><b>TU Delft</b> &nbsp;Antenna Dome Advisor</span>"
            f"<nav><a href='/'{on('advisor')}>Advisor</a><a href='/guide'{on('guide')}>User Guide</a></nav></div></header>"
            f"<main>{body}</main><footer>Antenna Dome, Bachelor Graduation Project, Delft University of Technology</footer></html>")


# The advisor tab: the form on the left, the answer on the right
def advisor_page(shown, block):
    v = {k: html.escape(x) for k, x in shown.items()}
    field = lambda name, text, unit: f"<label><span>{text}</span><input name={name} value='{v[name]}' inputmode=decimal><span>{unit}</span></label>"
    form = ("<form method=get class=card><h2>Antenna</h2>" + field("size_cm", "Largest dimension", "cm") + field("freq_ghz", "Frequency", "GHz")
            + "<p class=or>or enter the beamwidth</p>" + field("width", "Beamwidth (HPBW)", "°")
            + "<details><summary>Accuracy targets</summary>" + field("width_pct", "Beamwidth within", "%") + field("peak_db", "Peak level within", "dB")
            + field("sidelobe_db", "Sidelobe level within", "dB") + "</details><button>Calculate</button></form>"
            + "<script>const W = document.querySelector('[name=width]'), dim = () => ['size_cm', 'freq_ghz'].forEach(n => document.querySelector(`[name=${n}]`).closest('label').classList.toggle('off', W.value.trim() !== '')); W.oninput = dim; dim();</script>")
    return ("<h1 style='margin-bottom:20px'>How many nodes does the antenna need?</h1>"
            f"<div class=grid><div>{form}</div><div>{block}</div></div>")


GUIDE = """<div class=guide><h1>User Guide</h1><p class=lead>What the advisor does, how to use it, and what its answer rests on.</p>
<div class=card><h2>Use</h2><ol>
<li>Enter the largest dimension of the antenna and the frequency. If the half-power beamwidth is known, enter it instead; it replaces the other two.</li>
<li>Open <i>Accuracy targets</i> to change what counts as accurate. The defaults are 10&nbsp;% for the beamwidth, 0.5&nbsp;dB for the peak level and 1.5&nbsp;dB for the first sidelobes.</li>
<li>Press <i>Calculate</i>.</li>
<li>Fill the highlighted slots in the 3D view, or save their list with <i>Download slot list</i> (pogo ID, &theta; and &phi; in degrees).</li></ol></div>
<div class=card><h2>Reading the answer</h2><ul>
<li><b>Checked in simulation</b>: the number was simulated for this test antenna, and a slightly lower number misses a target.</li>
<li><b>Checked: too few</b>: the simulated number misses a target, so the answer lies between it and the next tested number.</li>
<li><b>Interpolated</b>: the number lies between two simulated numbers; it can be off by about 10&nbsp;% either way.</li>
<li><b>Tested range</b>: the lower number misses a target, the upper one meets all of them.</li>
<li><b>Nine in ten</b>: the number for which nine in ten combinations of beam direction and antenna orientation meet the targets, not only the average.</li>
<li>The graph shows each error divided by its target; below the dashed line the target is met.</li></ul></div>
<div class=card><h2>Assumptions</h2><ul>
<li>Based on simulations of evenly fed square arrays with beams from 8.5&deg; to 34.9&deg;, steered up to 60&deg;, with assumed node errors. Real nodes have not been measured yet.</li>
<li>Nodes are placed farthest first in the 802 slots within 90&deg; of the top.</li>
<li>With every slot filled the beamwidth error stays near 5&nbsp;% and the peak error near 0.3&nbsp;dB, so stricter targets cannot be met.</li>
<li>The sidelobe target is for first sidelobes near &minus;13&nbsp;dB. Lower sidelobes, as of a tapered antenna, need more nodes.</li>
<li>The beamwidth from size and frequency assumes an evenly fed aperture; a tapered antenna has a wider beam.</li></ul></div>
<div class=card><h2>Starting the advisor</h2><p>On the hub laptop, from the project folder: <code>python -m sampling_study.advisor_page</code>. The page opens at <code>http://localhost:8050</code> and needs no internet.</p></div></div>"""


# The dome in 3D on the page, turned by dragging: the panels as grey shapes and every slot as a dot. What lies on the
# far side is drawn faint, as if seen through the dome. Plain canvas, so it works without internet
DOME_3D = """
const cv = document.getElementById('dome'), g = cv.getContext('2d'), R = 200;
let turn = -0.9, tilt = 0.45, last = null;
function spot(p) {  // where a point lands on the screen, and how far towards the viewer it is
  const x = p[0] * Math.cos(turn) - p[1] * Math.sin(turn), y = p[0] * Math.sin(turn) + p[1] * Math.cos(turn);
  return [cv.width / 2 + R * x, 245 - R * (p[2] * Math.cos(tilt) - y * Math.sin(tilt)), -y * Math.cos(tilt) + p[2] * Math.sin(tilt)];
}
function draw() {
  g.clearRect(0, 0, cv.width, cv.height);
  const shapes = PANELS.map(corners => corners.map(spot));
  const depth = shapes.map(c => c.reduce((sum, q) => sum + q[2], 0) / c.length);  // of the middle of each panel
  const order = shapes.map((c, i) => i).sort((a, b) => depth[a] - depth[b]);     // far panels first
  // a slot is on the near side when its panel is: so a panel never covers its own slots, and they change sides together
  for (const near of [false, true]) {
    if (near) ring();
    g.globalAlpha = near ? 0.92 : 0.25; g.fillStyle = '#eef1f4'; g.strokeStyle = '#8a97a3'; g.lineWidth = 1;
    for (const i of order) if ((depth[i] > 0) === near) {
      g.beginPath(); shapes[i].forEach((q, k) => k ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.closePath(); g.fill(); g.stroke();
    }
    g.globalAlpha = near ? 1 : 0.25;
    for (const p of SLOTS) if ((depth[p[4]] > 0) === near) {
      const s = spot(p); g.fillStyle = p[3] ? '#00A6D6' : '#999';
      g.beginPath(); g.arc(s[0], s[1], p[3] ? 4.5 : 1.6, 0, 7); g.fill();
    }
  }
  const top = spot([0, 0, 1]), above = spot([0, 0, 1.13]);  // the top of the dome, drawn last so it always shows
  g.globalAlpha = 1; g.strokeStyle = '#D55E00'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(top[0], top[1]); g.lineTo(above[0], above[1]); g.stroke();
  g.fillStyle = '#D55E00'; g.beginPath(); g.arc(top[0], top[1], 4, 0, 7); g.fill();
  g.font = 'bold 12px system-ui'; g.textAlign = 'center'; g.fillText('TOP', above[0], above[1] - 5);
}
function ring() {  // the antenna's plane, the antenna and the line to the top: drawn between the far side and the near side
  g.globalAlpha = 1; g.setLineDash([4, 4]); g.strokeStyle = '#000'; g.lineWidth = 0.8; g.beginPath();
  for (let a = 0; a <= 360; a += 3) { const s = spot([Math.cos(a * Math.PI / 180), Math.sin(a * Math.PI / 180), 0]); a ? g.lineTo(s[0], s[1]) : g.moveTo(s[0], s[1]); }
  g.stroke(); g.setLineDash([]);
  const o = spot([0, 0, 0]), top = spot([0, 0, 1]);
  g.strokeStyle = '#777'; g.beginPath(); g.moveTo(o[0], o[1]); g.lineTo(top[0], top[1]); g.stroke();
  g.fillStyle = '#D55E00'; g.fillRect(o[0] - 4, o[1] - 4, 8, 8);
  g.font = '11px system-ui'; g.textAlign = 'center'; g.fillText('antenna', o[0], o[1] + 17);
}
cv.onpointerdown = e => { last = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); };
cv.onpointerup = () => { last = null; };
cv.onpointermove = e => {
  if (!last) return;
  turn += (e.clientX - last[0]) * 0.005; tilt = Math.max(-0.6, Math.min(Math.PI / 2, tilt + (e.clientY - last[1]) * 0.005));  // half a degree of turning per 2 pixels
  last = [e.clientX, e.clientY]; draw();
};
cv.onkeydown = e => {  // the arrow keys turn the dome as well
  const k = {ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, -0.1], ArrowDown: [0, 0.1]}[e.key];
  if (!k) return;
  e.preventDefault(); turn += k[0]; tilt = Math.max(-0.6, Math.min(Math.PI / 2, tilt + k[1])); draw();
};
draw();
"""


E = "errors"


# The answer as a range of tested numbers of nodes, e.g. "150–200" (or "at most 36" when the fewest tested already suffice)
def span(a):
    return f"{a['below']}–{a['nodes']}" if a["below"] else f"at most {a['nodes']}"


DASH = {"width_pct": "", "peak_db": "7 4", "sidelobe_db": "2 3"}  # so that the lines differ by more than colour
COLOUR = {"width_pct": "#0072B2", "peak_db": "#E69F00", "sidelobe_db": "#009E73"}  # Okabe-Ito


# Each error divided by its target against the number of nodes (log axis), the target line at 1 and the tested range shaded
def curve_svg(a, targets, w=600, h=270, left=52, bottom=44):
    ns = sorted(a["curve"])
    x = lambda n: left + (np.log(n) - np.log(ns[0])) / (np.log(ns[-1]) - np.log(ns[0])) * (w - left - 14)
    top = 3.0  # error / target shown up to 3; higher is drawn at the top edge
    y = lambda v: 10 + (1 - min(v, top) / top) * (h - bottom - 10)
    out = [f"<svg viewBox='0 0 {w} {h}' width='100%' style='min-width:520px' role='img' aria-label='Expected errors against the number of nodes'>"]
    if a["nodes"]:
        x0 = x(a["below"]) if a["below"] else left
        out.append(f"<rect x='{x0:.1f}' y='10' width='{x(a['nodes']) - x0:.1f}' height='{h - bottom - 10}' fill='#e5f6fb'/>")
    for v in (0, 1, 2, 3):
        out.append(f"<text x='{left - 8}' y='{y(v) + 4:.1f}' font-size='12' text-anchor='end' fill='#5b6b7b'>{v}</text>")
    out.append(f"<line x1='{left}' x2='{w - 14}' y1='{y(1):.1f}' y2='{y(1):.1f}' stroke='#5b6b7b' stroke-dasharray='5 4'/>")
    for n in ns:
        out.append(f"<text x='{x(n):.1f}' y='{h - bottom + 18}' font-size='12' text-anchor='middle' fill='#5b6b7b'>{n}</text>")
    for k in TARGET:
        ok = [n for n in ns if np.isfinite(a["curve"][n][k])]  # the sidelobe error is missing where no first sidelobe is resolved
        pts = " ".join(f"{x(n):.1f},{y(a['curve'][n][k] / targets[k]):.1f}" for n in ok)
        out.append(f"<polyline points='{pts}' fill='none' stroke='{COLOUR[k]}' stroke-width='2.2' stroke-dasharray='{DASH[k]}'/>")
    out.append(f"<text x='{(left + w) / 2:.0f}' y='{h - 4}' font-size='13' text-anchor='middle' fill='#0c2340'>Number of nodes</text>")
    out.append(f"<text transform='translate(15 {(h - bottom) / 2:.0f}) rotate(-90)' font-size='13' text-anchor='middle' fill='#0c2340'>Error / target</text></svg>")
    key = "".join(f"<span><svg width=28 height=10 aria-hidden=true><line x1=0 x2=28 y1=5 y2=5 stroke='{COLOUR[k]}' stroke-width=2.2 stroke-dasharray='{DASH[k]}'/></svg> {NAME[k]}</span>" for k in TARGET)
    return ("<div style='overflow-x:auto'>" + "".join(out) + "</div><p class=legend>" + key
            + "<span><span style='display:inline-block;width:14px;height:10px;background:#e5f6fb;border:1px solid #bfe6f3'></span> tested range</span><span>- - target</span></p>")


# One row of the error table: the target, the expected error and whether it is met
def row(k, a, targets):
    ok = a["errors"][k] <= targets[k]
    return (f"<tr><td>{NAME[k].capitalize()}</td><td>{targets[k]:g} {UNIT[k]}</td><td>{a['errors'][k]:.1f} {UNIT[k]}</td>"
            f"<td class={'ok' if ok else 'no'}>{'&#10003; met' if ok else '&#10007; missed'}</td></tr>")


# The page's answer block for a beam of `width` degrees and the user's targets
def result(width, known, targets, far_cm=None):
    a = advise(width, targets)
    size = next((s for s, w in BEAMWIDTH.items() if abs(w - width) < 0.05), None)  # a test antenna itself
    checked, short = (VERIFIED.get(size), TOO_FEW.get(size)) if targets == TARGET else (None, None)
    beam = f"Beamwidth {'' if known else '&asymp; '}{width:.1f}&deg;"
    if a["nodes"]:
        share = "–".join(f"{100 * m / a['all_slots']:.0f}" for m in (a["below"], a["nodes"]) if m)
        n, big, tag = ((checked, str(checked), "Checked in simulation") if checked else
                       (a["nodes"], f"{short}–{a['nodes']}", f"{short} checked: too few") if short else
                       (a["estimate"], f"&asymp; {a['estimate']}", "Interpolated, about &plusmn;10 %") if a["estimate"] and a["below"] else (a["nodes"], span(a), "Tested"))
        main = (f"<p class=label>Nodes needed</p><p class=big>{big}</p><span class=tag>{tag}</span>"
                f"<p class=sub>{beam} &middot; tested range {span(a)} &middot; {share} % of the {a['all_slots']} slots</p>")
    else:
        n = a["all_slots"]
        main = f"<p class=label>Nodes needed</p><p class='big warn'>All {n} slots are too few</p><p class=sub>{beam} &middot; a dome with the slots closer together is needed.</p>"
    every = advise(width, targets, every_direction=True)  # nine in ten combinations of beam direction and turn of the antenna
    nine = f"{span(every)} nodes" if every["nodes"] else f"<span class=no>all {every['all_slots']} slots are too few</span>"
    at = a["nodes"] or a["all_slots"]  # the errors are known at the tested numbers
    out = (f"<div class=card>{main}<p class=sub>For nine in ten beam directions and orientations: <b>{nine}</b></p>"
           f"<table><tr><th>Expected error at {at} nodes{' (tested)' if at != n else ''}</th><th>Target</th><th>Expected</th><th>Result</th></tr>{''.join(row(k, a, targets) for k in TARGET)}</table>")
    if far_cm and far_cm > DOME_RADIUS_CM:  # near_vs_far_field.md: arrays up to twice too close changed by less than 0.4 % and 0.3 dB
        out += f"<p class=alert>The far field starts at about {far_cm:.0f} cm, beyond the nodes at {DOME_RADIUS_CM} cm. Beamwidth and sidelobes hardly change; the nulls fill in.</p>"
    if a["narrower"]:
        out += "<p class='alert warn'>Narrower than every test antenna (8.5&deg;): the number is a lower bound.</p>"
    if a["wider"]:
        out += "<p class=alert>Wider than every test antenna (34.9&deg;): the number is on the safe side.</p>"
    filled = slots_to_fill(n)
    hole = largest_hole(list(filled.values()))
    more = f"<p>About {100 * a['unresolved']:.0f} % of the first sidelobes are not resolved at {at} nodes. With the {n} slots below, no direction above the antenna's plane is more than {hole:.1f}&deg; from a node ({hole / width:.2f} beamwidths).</p>"
    if targets == TARGET:  # the spacing rule was found for the standard targets
        r, (few, many) = rule(width), rule_range(width)
        more += (f"<p>Spacing rule: about {r['width_pct']:.0f} nodes for the beamwidth ({SPACING['width_pct']} beamwidths apart; between {few:.0f} and {many:.0f} over the test antennas), "
                 f"about {r['sidelobe_db']:.0f} for the first sidelobes ({SPACING['sidelobe_db']} beamwidths apart).</p>")
    out += f"<details><summary>More numbers</summary><div class=small>{more}</div></details></div>"
    out += f"<div class=card><h2>Expected errors against the number of nodes</h2><figure>{curve_svg(a, targets)}</figure></div>"
    points, panels = dome(filled)
    return out + (f"<div class=card><h2>Where to place the {n} nodes</h2><figure><canvas id=dome width=640 height=460 tabindex=0 role=img aria-label='Dome with {n} of {a['all_slots']} slots filled; drag or use the arrow keys to turn'></canvas></figure>"
                  f"<p class=legend><span>Drag to turn &middot;</span><span><b style='color:#00A6D6'>&#9679;</b> node</span><span><b style='color:#999'>&#8226;</b> empty slot</span><span><b style='color:#D55E00'>&#9679;</b> top and antenna</span><span>- - antenna plane</span></p>"
                  f"<a class=btn href='/slots.csv?n={n}' download='slots_{n}.csv'>Download slot list</a></div><script>const SLOTS = {json.dumps(points)}, PANELS = {json.dumps(panels)};{DOME_3D}</script>")


# The dome for the 3D view: every slot as [x, y, z, 1 if it gets a node, number of its panel] on the unit sphere (z up), and the outline of
# every panel as a list of [x, y, z]: the hull of its slots seen from straight above the panel, drawn a little larger
def dome(filled, path=SLOTS):
    rows = list(csv.DictReader(open(path)))
    xyz = {int(r["pogo_id"]): np.array(sph2cart(float(r["theta_deg"]), float(r["phi_deg"]))) for r in rows}
    names = list(dict.fromkeys(r["panel"] for r in rows))
    points = [[*(round(float(c), 4) for c in xyz[int(r["pogo_id"])]), int(int(r["pogo_id"]) in filled), names.index(r["panel"])] for r in rows]
    panels = []
    for name in names:
        pts = np.array([xyz[int(r["pogo_id"])] for r in rows if r["panel"] == name])
        centre = pts.mean(axis=0)
        u = np.cross(centre, [0, 0, 1] if abs(centre[2]) < 0.9 * np.linalg.norm(centre) else [1, 0, 0]); u /= np.linalg.norm(u)
        v = np.cross(centre, u); v /= np.linalg.norm(v)  # u and v span the plane the panel is seen flat in
        corners = centre + 1.12 * (pts[ConvexHull(np.column_stack([pts @ u, pts @ v])).vertices] - centre)
        panels.append([[round(float(c), 4) for c in corner] for corner in corners])
    return points, panels


# One request: the list of slots as a CSV, or the page with the answer for the numbers in the address
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path); q = {k: v[0].strip().replace(",", ".") for k, v in parse_qs(url.query).items()}
        if url.path == "/slots.csv":
            body = "pogo_id,theta_deg,phi_deg\n" + "".join(f"{k},{t},{p}\n" for k, (t, p) in slots_to_fill(min(802, max(4, int(q.get("n", 100))))).items())
            return self.reply(body, "text/csv")
        if url.path == "/guide":
            return self.reply(frame(GUIDE, "guide"), "text/html")
        shown = {"size_cm": q.get("size_cm", "3"), "freq_ghz": q.get("freq_ghz", "28"), "width": q.get("width", ""), **{k: q.get(k, f"{v:g}") for k, v in TARGET.items()}}
        try:
            known = bool(shown["width"])
            width = float(shown["width"]) if known else beamwidth(float(shown["size_cm"]), float(shown["freq_ghz"]))
            targets = {k: float(shown[k]) for k in TARGET}
            if not 1 <= width <= 180 or min(targets.values()) <= 0:
                raise ValueError
            block = result(width, known, targets, None if known else far_field_cm(float(shown["size_cm"]), float(shown["freq_ghz"])))
        except (ValueError, ZeroDivisionError):
            block = "<div class=card><p class='alert warn'>Fill in a size and a frequency above zero, or a beamwidth between 1 and 180 degrees, and targets above zero.</p></div>"
        self.reply(frame(advisor_page(shown, block), "advisor"), "text/html")

    def reply(self, body, kind):
        data = body.encode()
        self.send_response(200); self.send_header("Content-Type", f"{kind}; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):  # keep the terminal quiet
        pass


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8050)
    p.add_argument("--no-open", action="store_true")
    args = p.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), Handler)  # this laptop only
    print(f"Dome Advisor on http://localhost:{args.port}  (Ctrl-C to stop)")
    if not args.no_open:
        webbrowser.open(f"http://localhost:{args.port}")
    server.serve_forever()

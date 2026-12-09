# The advisor as one page: fill in the antenna's size and the frequency, read how many nodes the dome needs and which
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

from sampling_study.advisor import BEAMWIDTH, VERIFIED, DOME_RADIUS_CM, NAME, SLOTS, SPACING, TARGET, UNIT, advise, beamwidth, far_field_cm, rule, rule_range, slots_to_fill
from sampling_study.node_placements import largest_hole
from backend.geom import sph2cart

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dome Advisor</title>
<style>
body {{ margin:0; background:#f6f9fb; color:#0c2340; font:16px/1.5 system-ui, sans-serif; }}
main {{ max-width:720px; margin:0 auto; padding:24px 16px 48px; }}
h1 {{ font-size:1.5rem; margin:0; }} p.lead {{ color:#4f6072; margin:0 0 16px; }}
section {{ background:#fff; border:1px solid #d3dde5; border-radius:8px; padding:16px; margin-bottom:16px; }}
label {{ display:flex; align-items:center; gap:8px; margin:8px 0; }} label span {{ width:160px; }}
input {{ font:inherit; padding:4px 8px; width:90px; border:1px solid #9db0c2; border-radius:4px; }}
button {{ font:inherit; padding:6px 16px; background:#0c2340; color:#fff; border:0; border-radius:4px; cursor:pointer; }}
.big {{ font-size:2rem; font-weight:600; }} .warn {{ color:#b3401a; }} small {{ color:#4f6072; }}
table {{ border-collapse:collapse; }} td {{ padding:2px 16px 2px 0; }} img {{ max-width:100%; }}
figure {{ margin:0; text-align:center; }}
figcaption {{ color:#4f6072; font-size:.85rem; }} canvas {{ max-width:100%; cursor:grab; touch-action:none; }}
</style><main>
<h1>Dome Advisor</h1><p class="lead">How many nodes does your antenna need?</p>
<section><form method="get">
<label><span>Antenna size</span><input name="size_cm" value="{size_cm}" inputmode="decimal"> cm <small>(its largest dimension)</small></label>
<label><span>Frequency</span><input name="freq_ghz" value="{freq_ghz}" inputmode="decimal"> GHz</label>
<label><span>Beamwidth</span><input name="width" value="{width}" inputmode="decimal"> degrees <small>(only if you know it; replaces the two above)</small></label>
<p style="margin:14px 0 2px"><b>What counts as accurate</b> <small>(our own choice; change it to your own need)</small></p>
<label><span>Beamwidth within</span><input name="width_pct" value="{width_pct}" inputmode="decimal"> %</label>
<label><span>Peak level within</span><input name="peak_db" value="{peak_db}" inputmode="decimal"> dB</label>
<label><span>Sidelobe level within</span><input name="sidelobe_db" value="{sidelobe_db}" inputmode="decimal"> dB</label>
<button>Calculate</button></form></section>
{result}
<p><small>Based on simulations of square arrays on the dome's 802 slots above the antenna's plane, with assumed node errors; the errors are averages over beam directions, turns of the antenna and random node errors.
The sidelobe figure is for the first sidelobes of an evenly fed array (around -13 dB); with sidelobes at -20 dB or lower, a fifth to a third of the first sidelobes are not resolved even with every slot filled. With every slot filled the beamwidth error stays
near 5 % and the peak error near 0.3 dB, so stricter targets than that cannot be met.</small></p>
</main></html>"""


# The dome in 3D on the page, turned by dragging: the panels as grey shapes and every slot as a dot. What lies on the
# far side is drawn faint, as if seen through the dome. Plain canvas, so it works without internet
DOME_3D = """
const cv = document.getElementById('dome'), g = cv.getContext('2d'), R = 215;
let turn = -0.9, tilt = 0.45, last = null;
function spot(p) {  // where a point lands on the screen, and how far towards the viewer it is
  const x = p[0] * Math.cos(turn) - p[1] * Math.sin(turn), y = p[0] * Math.sin(turn) + p[1] * Math.cos(turn);
  return [cv.width / 2 + R * x, 300 - R * (p[2] * Math.cos(tilt) - y * Math.sin(tilt)), -y * Math.cos(tilt) + p[2] * Math.sin(tilt)];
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
      const s = spot(p); g.fillStyle = p[3] ? '#0072B2' : '#999';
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
draw();
"""


# One cell of the answer: by how much a measure misses its target
def no(k, a):
    return f"<span class=warn>no, about {a['errors'][k]:.1f} {UNIT[k]}</span>"


E = "errors"


# The answer as a range of tested numbers of nodes, e.g. "150–200" (or "at most 36" when the fewest tested already suffice)
def span(a):
    return f"{a['below']}–{a['nodes']}" if a["below"] else f"at most {a['nodes']}"


# Each error divided by its target against the number of nodes (log axis), the target line at 1 and the answer's range shaded
def curve_svg(a, targets, w=600, h=280, left=48, bottom=60):
    ns = sorted(a["curve"])
    x = lambda n: left + (np.log(n) - np.log(ns[0])) / (np.log(ns[-1]) - np.log(ns[0])) * (w - left - 12)
    top = 3.0  # error / target shown up to 3; higher is drawn at the top edge
    y = lambda v: 10 + (1 - min(v, top) / top) * (h - bottom - 10)
    out = [f"<svg viewBox='0 0 {w} {h}' width='100%' role='img' aria-label='Expected errors against the number of nodes'>"]
    if a["nodes"]:
        x0 = x(a["below"]) if a["below"] else left
        out.append(f"<rect x='{x0:.1f}' y='10' width='{x(a['nodes']) - x0:.1f}' height='{h - bottom - 10}' fill='#e8eef4'/>")
    for v in (0, 1, 2, 3):
        out.append(f"<text x='{left - 6}' y='{y(v) + 4:.1f}' font-size='11' text-anchor='end' fill='#4f6072'>{v}</text>")
    out.append(f"<line x1='{left}' x2='{w - 12}' y1='{y(1):.1f}' y2='{y(1):.1f}' stroke='#4f6072' stroke-dasharray='5 4'/>")
    for n in ns:
        out.append(f"<text x='{x(n):.1f}' y='{h - bottom + 16}' font-size='10' text-anchor='middle' fill='#4f6072'>{n}</text>")
    for i, (k, colour) in enumerate(zip(TARGET, ("#0072B2", "#E69F00", "#009E73"))):
        ok = [n for n in ns if np.isfinite(a["curve"][n][k])]  # the sidelobe error is missing where no first sidelobe is resolved
        pts = " ".join(f"{x(n):.1f},{y(a['curve'][n][k] / targets[k]):.1f}" for n in ok)
        out.append(f"<polyline points='{pts}' fill='none' stroke='{colour}' stroke-width='2'/>")
        out.append(f"<text x='{left + 150 * i}' y='{h - 2}' font-size='12' fill='#0c2340'><tspan fill='{colour}'>&#9644;</tspan> {NAME[k]}</text>")
    out.append(f"<text x='{(left + w) / 2:.0f}' y='{h - 24}' font-size='12' text-anchor='middle' fill='#0c2340'>Number of nodes (tested numbers)</text>")
    out.append(f"<text transform='translate(13 {(h - bottom) / 2:.0f}) rotate(-90)' font-size='12' text-anchor='middle' fill='#0c2340'>Expected error / target</text></svg>")
    return "".join(out)


# The page's answer block for a beam of `width` degrees and the user's targets
def result(width, known, targets, far_cm=None):
    a = advise(width, targets)
    n = a["nodes"] or a["all_slots"]
    rows = "".join(f"<tr><td>{NAME[k]}</td><td>within {targets[k]:g} {UNIT[k]}</td><td>{f'yes, about {a[E][k]:.1f} {UNIT[k]}' if a['errors'][k] <= targets[k] else no(k, a)}</td></tr>" for k in TARGET)
    out = f"<section><p>Beamwidth of this antenna: <b>{'' if known else 'about '}{width:.1f}°</b></p>"
    if a["nodes"]:
        share = "–".join(f"{100 * m / a['all_slots']:.0f}" for m in (a["below"], a["nodes"]) if m)
        size = next((s for s, w in BEAMWIDTH.items() if abs(w - width) < 0.05), None)  # a test antenna itself
        checked = VERIFIED.get(size) if targets == TARGET else None
        out += (f"<p>Nodes needed</p><p class=big>{span(a)}</p>"
                + (f"<p>About <b>{checked}</b>, checked in simulation for this test antenna.</p>" if checked else
                   f"<p>About <b>{a['estimate']}</b> by interpolation between the tested numbers; this estimate can be off by about 10 % either way, so check it in simulation near the edge of the tested range.</p>" if a["estimate"] else "")
                + f"<p>That is {share} % of the {a['all_slots']} slots within 90° of the top. "
                + (f"Only some numbers of nodes were tested, so the requirement lies in this range: {a['below']} nodes are not enough for every target, {a['nodes']} are.</p>" if a["below"] else "</p>")
                + f"<p>With {a['nodes']} nodes:</p><table>{rows}</table>")
    else:
        out += (f"<p class='big warn'>All {a['all_slots']} slots are too few</p><p>With every slot filled:</p><table>{rows}</table>"
                + "<p>A dome with the slots closer together would be needed.</p>")
    out += f"<figure>{curve_svg(a, targets)}<figcaption>Expected errors of this antenna, each divided by its target, against the number of nodes. Below the dashed line a target is met; the shaded band is the range above.</figcaption></figure>"
    out += f"<p><small>The sidelobe figure is the mean over the first sidelobes that are resolved; about {100 * a['unresolved']:.0f} % of them are not resolved with this number of nodes.</small></p>"
    every = advise(width, targets, every_direction=True)  # the same question for nine in ten combinations of beam direction and turn of the antenna
    worst = ", ".join(f"{NAME[k]} {every[E][k]:.1f} {UNIT[k]}" for k in TARGET if every[E][k] > targets[k])
    out += (f"<p>The range above holds on average over beams steered up to 60° and over how the antenna is turned in the dome. For nine in ten of these combinations: "
            + (f"<b>{span(every)} nodes</b>.</p>" if every["nodes"] else f"<span class=warn>all {every['all_slots']} slots are too few</span> (in the worst tenth: {worst}).</p>"))
    if targets == TARGET:  # the spacing rule was found for the standard targets
        r, (few, many) = rule(width), rule_range(width)
        out += (f"<p><small>By the spacing rule: about {r['width_pct']:.0f} nodes for the beamwidth alone (nodes {SPACING['width_pct']} beamwidths apart; between {few:.0f} and {many:.0f} over the ten test antennas), "
                f"about {r['sidelobe_db']:.0f} for the first sidelobes as well ({SPACING['sidelobe_db']} beamwidths apart; found for beams of 11° and wider).</small></p>")
    if far_cm and far_cm > DOME_RADIUS_CM:  # near_vs_far_field.md: arrays up to twice too close changed by less than 0.4 % and 0.3 dB
        out += (f"<p class=warn>The nodes sit {DOME_RADIUS_CM} cm from the antenna; the far field of this antenna starts at about {far_cm:.0f} cm. "
                f"The beamwidth and the sidelobe level are hardly changed by that (checked up to a far-field distance of 154 cm), but the nulls are filled in.</p>")
    if a["narrower"]:
        out += "<p class=warn>This beam is narrower than any antenna in the study (8.5°), so the answer is a lower bound.</p>"
    if a["wider"]:
        out += "<p><small>This beam is wider than any antenna in the study (34.9°). The number is that of the widest one, so it is on the safe side.</small></p>"
    filled = slots_to_fill(n)
    hole = largest_hole(list(filled.values()))
    out += f"<p><small>With these {n} slots, no direction above the antenna's plane is more than {hole:.1f}° from a node ({hole / width:.2f} beamwidths).</small></p>"
    points, panels = dome(filled)
    return out + (f"<p>Where to place {'them' if a['nodes'] else 'the nodes'}:</p>"
                  f"<figure><canvas id=dome width=640 height=540></canvas><figcaption>Drag to turn the dome; drag down to look from the top</figcaption></figure>"
                  f"<p><small><b style='color:#0072B2'>&#9679;</b> slot with a node &nbsp; <b style='color:#999'>&#8226;</b> empty slot &nbsp; grey shapes: the panels &nbsp; <b style='color:#D55E00'>&#9679;</b> top of the dome and antenna &nbsp; - - antenna's plane (90° from the top)</small></p>"
                  f"<p><a href='/slots.csv?n={n}'>Save the list of slots</a></p></section><script>const SLOTS = {json.dumps(points)}, PANELS = {json.dumps(panels)};{DOME_3D}</script>")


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
        shown = {"size_cm": q.get("size_cm", "3"), "freq_ghz": q.get("freq_ghz", "28"), "width": q.get("width", ""), **{k: q.get(k, f"{v:g}") for k, v in TARGET.items()}}
        try:
            known = bool(shown["width"])
            width = float(shown["width"]) if known else beamwidth(float(shown["size_cm"]), float(shown["freq_ghz"]))
            targets = {k: float(shown[k]) for k in TARGET}
            if not 1 <= width <= 180 or min(targets.values()) <= 0:
                raise ValueError
            block = result(width, known, targets, None if known else far_field_cm(float(shown["size_cm"]), float(shown["freq_ghz"])))
        except (ValueError, ZeroDivisionError):
            block = "<section><p class=warn>Fill in a size and a frequency above zero, or a beamwidth between 1 and 180 degrees, and targets above zero.</p></section>"
        self.reply(PAGE.format(result=block, **{k: html.escape(v) for k, v in shown.items()}), "text/html")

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

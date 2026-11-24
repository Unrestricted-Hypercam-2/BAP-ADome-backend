# The advisor as a page: choose the kind of antenna (array with sidelobes or single beam), fill in its size and the
# frequency, read the number of nodes; the errors you accept and the node layout (the new dome's real slots, or the
# ideal even layout) are under More options.
# Runs on the hub laptop, no internet needed. The calculation is backend/advisor.py.
#   python scripts/advise_page.py            # opens http://localhost:8050 in the browser
#   python scripts/advise_page.py --port 8060 --no-open
import argparse
import base64
import html
import io
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from backend.advisor import CM_PER_GHZ, LAYOUTS, Advisor, beamwidth_from, far_field_cm

DEFAULTS = {"kind": "array", "size_cm": "3", "freq_ghz": "28", "width": "10", "point": "10", "sll": "2", "distance_cm": "77", "method": "RBF", "layout": "dome"}
LIMITS = {"size_cm": (0.01, 1000, "Antenna size"), "freq_ghz": (0.1, 300, "Frequency"), "width": (1, 100, "Beamwidth error"),
          "point": (1, 100, "Beam direction error"), "sll": (0.1, 20, "Sidelobe level error"), "distance_cm": (1, 10000, "Distance to the nodes")}

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dome Advisor</title>
<style>
:root {{ --bg:#f6f9fb; --fg:#0c2340; --muted:#4f6072; --card:#ffffff; --line:#d3dde5; --accent:#0c2340; --mark:#00a6d6; --warn:#b3401a; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#0a1626; --fg:#e8eef4; --muted:#9db0c2; --card:#11233a; --line:#25405d; --accent:#00a6d6; --mark:#00a6d6; --warn:#f08a5d; }} }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.5 system-ui, sans-serif; }}
main {{ max-width:760px; margin:0 auto; padding:24px 16px 48px; }}
header {{ display:flex; align-items:center; gap:12px; border-bottom:3px solid var(--mark); padding-bottom:12px; margin-bottom:16px; }}
header small {{ display:block; color:var(--muted); font-size:.85rem; }}
h1 {{ font-size:1.6rem; margin:0; letter-spacing:.01em; }} h2 {{ font-size:1.1rem; margin:0 0 4px; }} p.lead {{ color:var(--muted); margin:0 0 16px; }}
footer {{ margin-top:32px; padding-top:12px; border-top:1px solid var(--line); color:var(--muted); font-size:.85rem; }}
form {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; align-items:end;
       background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }}
fieldset {{ border:0; margin:0; padding:0; min-width:0; grid-column:span 2; }} legend {{ padding:0; font-size:.85rem; color:var(--muted); margin-bottom:4px; }}
.seg {{ display:flex; border:1px solid var(--line); border-radius:6px; overflow:hidden; }}
.seg label {{ flex:1; margin:0; padding:8px; text-align:center; color:var(--fg); background:var(--bg); cursor:pointer; font-size:.95rem; }}
.seg input {{ position:absolute; opacity:0; width:1px; height:1px; }} .seg input:checked + label {{ background:var(--accent); color:var(--bg); font-weight:600; }}
.seg input:focus-visible + label {{ outline:2px solid var(--mark); outline-offset:-2px; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; margin:12px 0; }}
.tiles div {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:10px 14px; }}
.tiles span {{ display:block; font-size:.85rem; color:var(--muted); }} .tiles b {{ font-size:1.25rem; }}
details {{ grid-column:1 / -1; }} summary {{ cursor:pointer; color:var(--muted); font-size:.85rem; }}
.more {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:12px; align-items:end; }}
h3 {{ font-size:.95rem; margin:14px 0 8px; padding-top:12px; border-top:1px solid var(--line); }}
@media (max-width:520px) {{ .more {{ grid-template-columns:1fr; }} }}
label {{ display:block; font-size:.85rem; color:var(--muted); margin-bottom:4px; }}
input, select, button {{ width:100%; box-sizing:border-box; font:inherit; padding:8px 10px; border-radius:6px; border:1px solid var(--line);
       background:var(--bg); color:var(--fg); }}
button {{ background:var(--accent); color:var(--bg); border-color:var(--accent); font-weight:600; cursor:pointer; }}
.answer {{ margin:20px 0 8px; padding:16px; border-left:4px solid var(--mark); background:var(--card); border-radius:0 10px 10px 0; }}
.answer strong {{ font-size:1.9rem; color:var(--accent); }} strong.warn {{ color:var(--warn); }} .problem {{ border-left-color:var(--warn); }} .problem strong {{ color:var(--warn); font-size:1.1rem; }}
ul {{ padding-left:20px; }} li {{ margin:4px 0; }} .muted {{ color:var(--muted); font-size:.9rem; }}
img {{ max-width:100%; height:auto; background:#fff; border-radius:10px; border:1px solid var(--line); margin-top:12px; }}
</style><main>
<header>
<div><h1>Dome Advisor</h1><small>Wireless Reconfigurable Antenna Dome</small></div>
</header>
<h2>How many nodes does the dome need?</h2>
<p class="lead">Choose the kind of antenna under test, fill in its size and press Advise.</p>
<form method="get">
<fieldset><legend>Kind of antenna</legend><div class="seg">
<input type="radio" name="kind" id="kind_array" value="array"{array_checked}><label for="kind_array">Array with sidelobes</label>
<input type="radio" name="kind" id="kind_single" value="single"{single_checked}><label for="kind_single">Single beam</label>
</div></fieldset>
<div><label for="size_cm">Antenna size (cm)</label><input id="size_cm" title="The width of the radiating part (the aperture), not the circuit board" name="size_cm" inputmode="decimal" value="{size_cm}" required></div>
<div><label for="freq_ghz">Frequency (GHz)</label><input id="freq_ghz" name="freq_ghz" inputmode="decimal" value="{freq_ghz}" required></div>
<div><button type="submit">Advise</button></div>
<details><summary>More options</summary>
<h3>Errors you accept</h3><div class="more">
<div><label for="width">Beamwidth (%)</label><input id="width" name="width" inputmode="decimal" value="{width}" required></div>
<div><label for="point">Direction (% of beamwidth)</label><input id="point" name="point" inputmode="decimal" value="{point}" required></div>
<div><label for="sll">Sidelobe level (dB), arrays only</label><input id="sll" name="sll" inputmode="decimal" value="{sll}" required></div>
</div>
<h3>Measurement</h3><div class="more">
<div><label for="distance_cm">Distance to nodes (cm)</label><input id="distance_cm" name="distance_cm" inputmode="decimal" value="{distance_cm}" required></div>
<div><label for="layout">Node layout</label><select id="layout" name="layout">{layouts}</select></div>
<div><label for="method">Method</label><select id="method" name="method">{options}</select></div>
</div></details>
</form>
{result}
<footer>Dome Advisor, subgroup 3 (backend) of the bachelor graduation project Wireless Reconfigurable Antenna Dome, TU Delft, 2026.
Made by Sihan Chen and Tytus Glab.</footer>
</main></html>"""


# Parse the numbers; returns (values, None) or (None, message for the user)
def read_inputs(q):
    values = {}
    for key, (lo, hi, name) in LIMITS.items():
        try:
            v = float(q.get(key, DEFAULTS[key]).replace(",", "."))
        except ValueError:
            return None, f"{name} must be a number."
        if not lo <= v <= hi:
            return None, f"{name} must be between {lo:g} and {hi:g}."
        values[key] = v
    return values, None


# The whole page for one query (a dict of strings), as HTML; advs is one Advisor per layout
def render(q, advs):
    q = {**DEFAULTS, **q}
    layout = q["layout"] if q["layout"] in advs else "dome"
    adv = advs[layout]
    layouts = "".join(f'<option value="{k}"{" selected" if k == layout else ""}>{html.escape(a.name)}</option>' for k, a in advs.items())
    method = q["method"] if q["method"] in adv.methods else "RBF"
    array = q["kind"] != "single"  # an array with sidelobes unless the single beam is chosen
    options = "".join(f'<option{" selected" if m == method else ""}>{html.escape(m)}</option>' for m in adv.methods)
    values, problem = read_inputs(q)
    if problem:
        result = f'<div class="answer problem" role="alert"><strong>{html.escape(problem)}</strong></div>'
    else:
        hpbw = beamwidth_from(size_cm=values["size_cm"], freq_ghz=values["freq_ghz"])
        if hpbw > 180:
            hpbw = 180.0  # smaller than a third of a wavelength: as wide as a pattern gets
        targets = {k: values[k] for k in ("width", "point", "sll")}
        a = adv.answer(hpbw, targets, method, array)
        n, top, family = a["nodes"], a["max_nodes"], "array" if array else "single-beam antenna"
        head = f"<strong>about {n} nodes</strong>" if n else f"<strong>more than {top} nodes</strong>"
        tiles = ""
        if a["errors"]:
            shown = [("Beamwidth off by", f'about {a["errors"]["width"]:.0f} %'), ("Beam direction off by", f'about {a["errors"]["point"] * hpbw / 100:.1f}&deg;')]
            if array:
                shown.append(("Sidelobe level off by", f'about {a["errors"]["sll"]:.1f} dB'))
            tiles = '<div class="tiles">' + "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in shown) + "</div>"
        notes = [f'Without calibration: {"about " + str(a["uncalibrated"]) + " nodes" if a["uncalibrated"] else f"not reached with up to {top} nodes"}.']
        far = far_field_cm(values["size_cm"], values["freq_ghz"])
        if far > values["distance_cm"]:
            biggest = (values["distance_cm"] * CM_PER_GHZ / values["freq_ghz"] / 2) ** 0.5
            notes.insert(0, f'<strong class="warn">Too large for this dome.</strong> The far field of this antenna starts at {far:.0f} cm and the nodes are at '
                            f'{values["distance_cm"]:g} cm. At this distance the largest antenna is {biggest:.1f} cm. More nodes do not fix this.')
        if a["narrower"]:
            notes.append(f"This beam is narrower than any {family} in the study, so the answer is a lower bound."
                         + (" The ideal layout, under More options, has narrower ones." if layout == "dome" else ""))
        if a["wider"]:
            notes.append(f"This beam is wider than any {family} in the study; the answer is that of the widest one.")
        png = io.BytesIO()
        adv.chart(png, method, targets, mark=(hpbw, n), sidelobes=array)
        result = (f'<div class="answer" role="status">For {"an array with sidelobes" if array else "a single beam"}, {hpbw:.0f} degrees wide ({60.0 / hpbw:.1f} wavelengths across), use<br>{head}'
                  f'<br><span class="muted">{html.escape(adv.place, quote=False)}, with calibration, reconstructed with {html.escape(method)}. Targets: beamwidth within {targets["width"]:g} %, '
                  f'beam direction within {targets["point"]:g} % of the beamwidth' + (f', sidelobe level within {targets["sll"]:g} dB' if array else "") + f'.</span></div>{tiles}<ul>'
                  + "".join(f"<li>{x}</li>" for x in notes) + "</ul>"
                  f'<img alt="Chart of nodes needed against antenna beamwidth, for a single beam and for an array with sidelobes, with this antenna marked on the line of its kind" '
                  f'src="data:image/png;base64,{base64.b64encode(png.getvalue()).decode()}">'
                  f'<p class="muted">From the sampling study on antennas computed in MATLAB, measured in simulation: nodes {html.escape(adv.place, quote=False)}, {adv.nodes[0]} to {adv.nodes[-1]} nodes, '
                  '2 dB gain error per node before calibration. Beamwidth is taken as 60 degrees divided by the antenna size in wavelengths.</p>')
    return PAGE.format(options=options, layouts=layouts, result=result, array_checked=" checked" if array else "", single_checked="" if array else " checked", **{k: html.escape(str(q[k])) for k in ("size_cm", "freq_ghz", "width", "point", "sll", "distance_cm")})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8050)
    p.add_argument("--host", default="127.0.0.1", help="127.0.0.1 = this computer only; 0.0.0.0 to let others on the network open it")
    p.add_argument("--no-open", action="store_true", help="do not open the browser")
    args = p.parse_args()
    advisors = {k: Advisor(k) for k in LAYOUTS}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/":
                self.send_error(404)
                return
            body = render({k: v[0] for k, v in parse_qs(url.query).items()}, advisors).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):  # keep the terminal quiet
            pass

    url = f"http://localhost:{args.port}"  # localhost is the name of this computer, the same place as 127.0.0.1
    print(f"Dome Advisor on {url}  (Ctrl+C to stop)")
    server = HTTPServer((args.host, args.port), Handler)
    if not args.no_open:
        webbrowser.open(url)
    server.serve_forever()

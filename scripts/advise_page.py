# The advisor as a page: fill in the antenna size, the frequency and the errors you accept in the beamwidth, the beam
# direction and the sidelobe level, read the number of nodes.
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

from backend.advisor import CM_PER_GHZ, Advisor, beamwidth_from, far_field_cm

DEFAULTS = {"size_cm": "3", "freq_ghz": "28", "width": "10", "point": "10", "sll": "2", "distance_cm": "53", "method": "RBF"}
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
details {{ grid-column:1 / -1; }} summary {{ cursor:pointer; color:var(--muted); font-size:.85rem; }}
.more {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; margin-top:10px; }}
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
<p class="lead">Fill in the antenna under test and the errors you accept in its beamwidth, beam direction and sidelobe level.</p>
<form method="get">
<div><label for="size_cm">Antenna size (aperture width, cm)</label><input id="size_cm" name="size_cm" inputmode="decimal" value="{size_cm}" required></div>
<div><label for="freq_ghz">Frequency (GHz)</label><input id="freq_ghz" name="freq_ghz" inputmode="decimal" value="{freq_ghz}" required></div>
<div><label for="width">Beamwidth error (%)</label><input id="width" name="width" inputmode="decimal" value="{width}" required></div>
<div><label for="point">Beam direction error (% of beamwidth)</label><input id="point" name="point" inputmode="decimal" value="{point}" required></div>
<div><label for="sll">Sidelobe level error (dB)</label><input id="sll" name="sll" inputmode="decimal" value="{sll}" required></div>
<div><button type="submit">Advise</button></div>
<details><summary>More options</summary><div class="more">
<div><label for="distance_cm">Antenna to nodes (cm)</label><input id="distance_cm" name="distance_cm" inputmode="decimal" value="{distance_cm}" required></div>
<div><label for="method">Interpolation method</label><select id="method" name="method">{options}</select></div>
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


# The whole page for one query (a dict of strings), as HTML
def render(q, adv):
    q = {**DEFAULTS, **q}
    method = q["method"] if q["method"] in adv.methods else "RBF"
    options = "".join(f'<option{" selected" if m == method else ""}>{html.escape(m)}</option>' for m in adv.methods)
    values, problem = read_inputs(q)
    if problem:
        result = f'<div class="answer problem" role="alert"><strong>{html.escape(problem)}</strong></div>'
    else:
        hpbw = beamwidth_from(size_cm=values["size_cm"], freq_ghz=values["freq_ghz"])
        if hpbw > 180:
            hpbw = 180.0  # smaller than a third of a wavelength: as wide as a pattern gets
        targets = {k: values[k] for k in ("width", "point", "sll")}
        a = adv.advise(hpbw, targets, method)
        n, top, s = a["calibrated"], a["max_nodes"], a["sidelobes"]
        head = (f'<strong>{"more than" if a["lower_bound"] else "about"} {n} nodes</strong>' if n
                else f'<strong>not reached with up to {top} nodes</strong>')
        notes = [f'Without calibration: {"about " + str(a["uncalibrated"]) + " nodes" if a["uncalibrated"] else f"not reached with up to {top} nodes"}.']
        if s:
            notes.insert(0, "If the antenna has sidelobes: " + (f'{"more than" if s["lower_bound"] else "about"} {s["nodes"]} nodes; the sidelobe level is then off by about {s["errors"]["sll"]:.1f} dB.'
                                                                if s["nodes"] else f"not reached with up to {top} nodes."))
        if a["errors"]:
            notes.append(f'At that number of nodes the beamwidth is off by about {a["errors"]["width"]:.0f} % and the beam direction by about {a["errors"]["point"] * hpbw / 100:.1f} degrees.')
        far = far_field_cm(values["size_cm"], values["freq_ghz"])
        if far > values["distance_cm"]:
            biggest = (values["distance_cm"] * CM_PER_GHZ / values["freq_ghz"] / 2) ** 0.5
            notes.insert(0, f'<strong class="warn">Too large for this dome.</strong> The far field of this antenna starts at {far:.0f} cm and the nodes are at '
                            f'{values["distance_cm"]:g} cm. At this distance the largest antenna is {biggest:.1f} cm. More nodes do not fix this.')
        if a["lower_bound"]:
            notes.append("This beam is narrower than any single-beam antenna in the study, so the number is a lower bound.")
        png = io.BytesIO()
        adv.chart(png, method, targets, mark=(hpbw, n))
        result = (f'<div class="answer" role="status">To get the beamwidth within {targets["width"]:g} % and the beam direction within {targets["point"]:g} % of the beamwidth '
                  f'with {html.escape(method)}, use<br>{head}'
                  f'<br><span class="muted">spread evenly over the dome, with calibration. Beamwidth of this antenna: about {hpbw:.0f} degrees '
                  f'({60.0 / hpbw:.1f} wavelengths across).</span></div><ul>' + "".join(f"<li>{x}</li>" for x in notes) + "</ul>"
                  f'<img alt="Chart of nodes needed against antenna beamwidth, for a single beam and for an array with sidelobes, with this antenna marked" '
                  f'src="data:image/png;base64,{base64.b64encode(png.getvalue()).decode()}">'
                  '<p class="muted">From the sampling study on synthetic antennas: nodes spread evenly down to 75 degrees from the top, '
                  '2 dB gain error per node before calibration. Beamwidth is taken as 60 degrees divided by the antenna size in wavelengths.</p>')
    return PAGE.format(options=options, result=result, **{k: html.escape(str(q[k])) for k in ("size_cm", "freq_ghz", "width", "point", "sll", "distance_cm")})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8050)
    p.add_argument("--host", default="127.0.0.1", help="127.0.0.1 = this computer only; 0.0.0.0 to let others on the network open it")
    p.add_argument("--no-open", action="store_true", help="do not open the browser")
    args = p.parse_args()
    advisor = Advisor()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/":
                self.send_error(404)
                return
            body = render({k: v[0] for k, v in parse_qs(url.query).items()}, advisor).encode()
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

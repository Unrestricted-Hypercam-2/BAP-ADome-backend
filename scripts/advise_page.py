# The advisor as a page: fill in the antenna size, the frequency and the error you accept, read the number of nodes.
# Runs on the hub laptop, no internet needed. The calculation is backend/advisor.py.
#   python scripts/advise_page.py            # then open http://127.0.0.1:8050
#   python scripts/advise_page.py --port 8060
import argparse
import base64
import html
import io
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from backend.advisor import Advisor, beamwidth_from

DEFAULTS = {"size_cm": "3", "freq_ghz": "28", "error": "1", "method": "RBF"}
LIMITS = {"size_cm": (0.01, 1000, "Antenna size"), "freq_ghz": (0.1, 300, "Frequency"), "error": (0.05, 20, "Acceptable error")}

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Antenna dome: how many nodes</title>
<style>
:root {{ --bg:#fafaf7; --fg:#1c1c1a; --muted:#5d5d58; --card:#ffffff; --line:#d9d9d2; --accent:#12785a; --warn:#8a4b00; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#181816; --fg:#ecece6; --muted:#a5a59c; --card:#232320; --line:#3a3a35; --accent:#5fd0aa; --warn:#f0b35a; }} }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.5 system-ui, sans-serif; }}
main {{ max-width:760px; margin:0 auto; padding:24px 16px 48px; }}
h1 {{ font-size:1.5rem; margin:0 0 4px; }} p.lead {{ color:var(--muted); margin:0 0 20px; }}
form {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; align-items:end;
       background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }}
label {{ display:block; font-size:.85rem; color:var(--muted); margin-bottom:4px; }}
input, select, button {{ width:100%; box-sizing:border-box; font:inherit; padding:8px 10px; border-radius:6px; border:1px solid var(--line);
       background:var(--bg); color:var(--fg); }}
button {{ background:var(--accent); color:var(--bg); border-color:var(--accent); font-weight:600; cursor:pointer; }}
.answer {{ margin:20px 0 8px; padding:16px; border-left:4px solid var(--accent); background:var(--card); border-radius:0 10px 10px 0; }}
.answer strong {{ font-size:1.9rem; color:var(--accent); }} .problem {{ border-left-color:var(--warn); }} .problem strong {{ color:var(--warn); font-size:1.1rem; }}
ul {{ padding-left:20px; }} li {{ margin:4px 0; }} .muted {{ color:var(--muted); font-size:.9rem; }}
img {{ max-width:100%; height:auto; background:#fff; border-radius:10px; border:1px solid var(--line); margin-top:12px; }}
</style><main>
<h1>How many nodes does the dome need?</h1>
<p class="lead">Fill in the antenna under test and the error you accept in its main beam.</p>
<form method="get">
<div><label for="size_cm">Antenna size (cm)</label><input id="size_cm" name="size_cm" inputmode="decimal" value="{size_cm}" required></div>
<div><label for="freq_ghz">Frequency (GHz)</label><input id="freq_ghz" name="freq_ghz" inputmode="decimal" value="{freq_ghz}" required></div>
<div><label for="error">Acceptable error (dB)</label><input id="error" name="error" inputmode="decimal" value="{error}" required></div>
<div><label for="method">Interpolation method</label><select id="method" name="method">{options}</select></div>
<div><button type="submit">Advise</button></div>
</form>
{result}
</main></html>"""


# Parse the three numbers; returns (values, None) or (None, message for the user)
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
        a = adv.advise(hpbw, values["error"], method)
        n, top = a["calibrated"], a["max_nodes"]
        head = (f'<strong>{"more than" if a["lower_bound"] else "about"} {n} nodes</strong>' if n
                else f'<strong>not reached with up to {top} nodes</strong>')
        notes = [f'Without calibration: {"about " + str(a["uncalibrated"]) + " nodes" if a["uncalibrated"] else f"not reached with up to {top} nodes"}.']
        if a["best"]:
            notes.append(f'{html.escape(a["best"])} needs the fewest nodes here, about {a["best_nodes"]}'
                         + (", but it assumes the antenna has one clean beam." if a["best"] == "Lobe+RBF" else "."))
        if a["lower_bound"]:
            notes.append("This beam is narrower than any single-beam antenna in the study, so the number is a lower bound.")
        if a["array"] is not None:
            notes.append("If the antenna is an array with sidelobes: " + (f'about {a["array"]} nodes.' if a["array"] else f"not reached with up to {top} nodes. The dome can still find where such a beam points."))
        png = io.BytesIO()
        adv.chart(png, method, mark=(hpbw, n))
        result = (f'<div class="answer" role="status">To keep the interpolation error in the main beam below {values["error"]:g} dB with {html.escape(method)}, use<br>{head}'
                  f'<br><span class="muted">spread evenly over the dome, with calibration. Beamwidth of this antenna: about {hpbw:.0f} degrees '
                  f'({60.0 / hpbw:.1f} wavelengths across).</span></div><ul>' + "".join(f"<li>{x}</li>" for x in notes) + "</ul>"
                  f'<img alt="Chart of nodes needed against antenna beamwidth for errors of 0.5, 1 and 2 dB, with this antenna marked" '
                  f'src="data:image/png;base64,{base64.b64encode(png.getvalue()).decode()}">'
                  '<p class="muted">From the sampling study on synthetic antennas: nodes spread evenly down to 75 degrees from the top, '
                  '2 dB gain error per node before calibration. Beamwidth is taken as 60 degrees divided by the antenna size in wavelengths.</p>')
    return PAGE.format(options=options, result=result, **{k: html.escape(str(q[k])) for k in ("size_cm", "freq_ghz", "error")})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8050)
    p.add_argument("--host", default="127.0.0.1", help="127.0.0.1 = this computer only; 0.0.0.0 to let others on the network open it")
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

    print(f"advisor page on http://{args.host}:{args.port}  (Ctrl+C to stop)")
    HTTPServer((args.host, args.port), Handler).serve_forever()

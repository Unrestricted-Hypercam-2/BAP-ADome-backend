# The advisor: how many evenly spread nodes the dome needs for an antenna of a given beamwidth (or aperture) to reach
# a given main-lobe accuracy, read off the curves of the sampling study (experiments/sweep_nodes.py). E.g.
#   python hub/advise.py --beamwidth 30 --error 1
#   python hub/advise.py --aperture 4 --error 0.5 --method "Lobe+RBF"
# Beamwidth from aperture: HPBW ~ 60 degrees x wavelength / aperture, the textbook rule for a uniform aperture.
import argparse
import csv
from pathlib import Path

import numpy as np

from dome.metrics import beamwidth_deg, hemisphere_grid
from dome.synthetic import ANTENNAS

p = argparse.ArgumentParser()
p.add_argument("--beamwidth", type=float, help="half-power beamwidth of the antenna under test, degrees")
p.add_argument("--aperture", type=float, help="aperture size in wavelengths, used as 60 / aperture degrees of beamwidth")
p.add_argument("--error", type=float, default=1.0, help="acceptable main-lobe RMS error, dB")
p.add_argument("--method", default="RBF")
p.add_argument("--curves", type=Path, default=Path("docs/figures/nodes_sweep.csv"), help="output of experiments/sweep_nodes.py")
args = p.parse_args()
if (args.beamwidth is None) == (args.aperture is None):
    p.error("give exactly one of --beamwidth or --aperture")
hpbw = args.beamwidth if args.beamwidth else 60.0 / args.aperture

rows = [r for r in csv.DictReader(open(args.curves)) if r["method"] == args.method]
if not rows:
    raise SystemExit(f"no curves for method {args.method!r} in {args.curves}")
gt, gp = hemisphere_grid(2)
width = {t: beamwidth_deg(f(gt, gp, 0, 0), gt, gp) for t, f in ANTENNAS.items()}  # reference beamwidth of every type
types = sorted(width, key=width.get)
nodes = sorted({int(r["nodes"]) for r in rows})


def curve(t, calibrated):  # main-lobe error against nodes for one reference type
    return np.array([float(next(r["lobe_mean"] for r in rows if r["type"] == t and int(r["nodes"]) == n and r["calibrated"] == str(int(calibrated)))) for n in nodes])


# interpolate between the two reference types that bracket the beamwidth, linearly in log(beamwidth)
lo = max((t for t in types if width[t] <= hpbw), key=width.get, default=types[0])
hi = min((t for t in types if width[t] >= hpbw), key=width.get, default=types[-1])
w = 0.0 if lo == hi else (np.log(hpbw) - np.log(width[lo])) / (np.log(width[hi]) - np.log(width[lo]))


def needed(calibrated):  # smallest node count where the interpolated curve drops below the target, log-interpolated
    e = (1 - w) * curve(lo, calibrated) + w * curve(hi, calibrated)
    ok = np.where(e < args.error)[0]
    if not len(ok):
        return None
    i = ok[0]
    if i == 0:
        return nodes[0]
    x0, x1, e0, e1 = np.log(nodes[i - 1]), np.log(nodes[i]), e[i - 1], e[i]
    return int(round(np.exp(x0 + (x1 - x0) * (e0 - args.error) / (e0 - e1))))


print(f"antenna beamwidth {hpbw:.0f} deg, target main-lobe error {args.error:g} dB, method {args.method}")
print(f"reference types: {lo} ({width[lo]:.0f} deg)" + (f" and {hi} ({width[hi]:.0f} deg)" if hi != lo else ""))
for cal in (True, False):
    n = needed(cal)
    print(f"  {'calibrated  ' if cal else 'uncalibrated'}: " + (f"about {n} evenly spread nodes" if n else f"not reached with up to {nodes[-1]} nodes"))
if hpbw < width[types[0]] + 1e-9:
    print(f"  note: narrower than the narrowest reference ({types[0]}, {width[types[0]]:.0f} deg), which the study could not resolve; treat as not reachable")

# The advisor: how many evenly spread nodes the dome needs for an antenna of a given size (or beamwidth) to keep the
# interpolation error in the main lobe below a given level, read off the curves of the sampling study
# (scripts/sweep_nodes.py). E.g.
#   python scripts/advise.py --size-cm 5 --freq-ghz 28 --error 1
#   python scripts/advise.py --aperture 4 --error 0.5          # aperture in wavelengths
#   python scripts/advise.py --beamwidth 30 --error 1 --method "Lobe+RBF"
# Beamwidth from aperture: HPBW ~ 60 degrees x wavelength / aperture, the textbook rule for a uniform aperture.
import argparse
import csv
from pathlib import Path

import numpy as np

from backend.metrics import beamwidth_deg, hemisphere_grid
from backend.synthetic import ANTENNAS

p = argparse.ArgumentParser()
p.add_argument("--beamwidth", type=float, help="half-power beamwidth of the antenna under test, degrees")
p.add_argument("--aperture", type=float, help="aperture size in wavelengths, used as 60 / aperture degrees of beamwidth")
p.add_argument("--size-cm", type=float, help="aperture size in centimetres, needs --freq-ghz")
p.add_argument("--freq-ghz", type=float, help="measurement frequency, GHz")
p.add_argument("--error", type=float, default=1.0, help="acceptable main-lobe RMS error, dB")
p.add_argument("--method", default="RBF")
p.add_argument("--curves", type=Path, default=Path("docs/figures/nodes_sweep.csv"), help="output of scripts/sweep_nodes.py")
args = p.parse_args()
if sum(v is not None for v in (args.beamwidth, args.aperture, args.size_cm)) != 1:
    p.error("give exactly one of --beamwidth, --aperture or --size-cm")
if args.size_cm is not None:
    if not args.freq_ghz:
        p.error("--size-cm needs --freq-ghz")
    args.aperture = args.size_cm / (29.9792458 / args.freq_ghz)  # wavelength in cm = c / f
hpbw = args.beamwidth if args.beamwidth else 60.0 / args.aperture

rows = list(csv.DictReader(open(args.curves)))
methods = list(dict.fromkeys(r["method"] for r in rows))
if args.method not in methods:
    raise SystemExit(f"no curves for method {args.method!r} in {args.curves}; it has {', '.join(methods)}")
gt, gp = hemisphere_grid(0.5)  # fine enough to tell 20 degrees from 22
width = {t: beamwidth_deg(f(gt, gp, 0, 0), gt, gp) for t, f in ANTENNAS.items()}  # reference beamwidth of every type
types = sorted((t for t in width if t not in ("array", "fan")), key=width.get)  # the sidelobe-free references; a beamwidth says nothing about sidelobes
nodes = sorted({int(r["nodes"]) for r in rows})
lookup = {(r["method"], r["type"], int(r["nodes"]), r["calibrated"]): float(r["lobe_mean"]) for r in rows}


def curve(method, t, calibrated):  # main-lobe error against nodes for one reference type
    return np.array([lookup[(method, t, n, str(int(calibrated)))] for n in nodes])


# interpolate between the two reference types that bracket the beamwidth, linearly in log(beamwidth)
lo = max((t for t in types if width[t] <= hpbw), key=width.get, default=types[0])
hi = min((t for t in types if width[t] >= hpbw), key=width.get, default=types[-1])
w = 0.0 if lo == hi else (np.log(hpbw) - np.log(width[lo])) / (np.log(width[hi]) - np.log(width[lo]))


def needed(method, calibrated):  # smallest node count where the interpolated curve drops below the target, log-interpolated
    e = (1 - w) * curve(method, lo, calibrated) + w * curve(method, hi, calibrated)
    ok = np.where(e < args.error)[0]
    if not len(ok):
        return None
    i = ok[0]
    if i == 0:
        return nodes[0]
    x0, x1, e0, e1 = np.log(nodes[i - 1]), np.log(nodes[i]), e[i - 1], e[i]
    return int(round(np.exp(x0 + (x1 - x0) * (e0 - args.error) / (e0 - e1))))


size = f"aperture {args.aperture:.1f} wavelengths, " if args.aperture else ""
print(f"antenna: {size}beamwidth {hpbw:.0f} deg; target: main-lobe interpolation error below {args.error:g} dB; method {args.method}")
print(f"reference types: {lo} ({width[lo]:.0f} deg)" + (f" and {hi} ({width[hi]:.0f} deg)" if hi != lo else ""))
for cal in (True, False):
    n = needed(args.method, cal)
    print(f"  {'calibrated  ' if cal else 'uncalibrated'}: " + (f"use {'more than' if hpbw < width[types[0]] - 0.5 else 'about'} {n} nodes" if n else f"not reached with up to {nodes[-1]} nodes"))
reach = {m: needed(m, True) for m in methods}
best = min((m for m in methods if reach[m]), key=lambda m: reach[m], default=None)
if best and best != args.method and reach[best] < (reach[args.method] or np.inf):
    print(f"  fewest nodes: {best} reaches the target with about {reach[best]} (it assumes one clean beam)" if best == "Lobe+RBF"
          else f"  fewest nodes: {best} reaches the target with about {reach[best]}")
print("  valid for nodes spread evenly over the dome down to 75 degrees from the top")
if hpbw < width[types[0]] - 0.5:
    print(f"  note: narrower than the narrowest reference ({types[0]}, {width[types[0]]:.0f} deg), so the count is a lower bound; not covered by the study")
if hpbw < width["horn"]:
    n = min((n for n in nodes if lookup[(args.method, "array", n, "1")] < args.error), default=None)
    print(f"  if the antenna is an array with sidelobes ({width['array']:.0f} deg in the study): " + (f"about {n} nodes" if n else f"not reached with up to {nodes[-1]} nodes"))

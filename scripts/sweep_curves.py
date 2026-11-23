# Error of the antenna measures against one condition that varies, as curves, for the methods the figures show:
# where the lines cross is the argument for one method over another. The other conditions stay at the sweep_methods defaults, e.g.
#   python scripts/sweep_curves.py --vary noise
#   python scripts/sweep_curves.py --vary missing --pattern airy --metrics "beamwidth err %" "sidelobe level err dB"
# --vary: noise (dB), missing (number of silent nodes, drawn at random per seed), elevation (beam theta0), width (cos^n exponent or Airy ka)
import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.evaluate import METRICS, case_errors
from backend.detector import total_power_db
from backend.synthetic import airy_db, beam_db, synthetic_frame
from backend.plot import METHOD_STYLE, SHOWN
from backend.positions import load_positions, locate
from backend.metrics import METHODS, hemisphere_grid

p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--vary", choices=["noise", "missing", "elevation", "width"], default="noise")
p.add_argument("--pattern", choices=["cos", "airy"], default="cos")
p.add_argument("--seeds", type=int, default=3)
p.add_argument("--save", help="write the figure to this file instead of opening a window")
p.add_argument("--step", type=float, default=3, help="evaluation grid step in degrees")
p.add_argument("--metrics", nargs="*", default=["beamwidth err %", "direction err deg"], choices=METRICS)
args = p.parse_args()

positions = load_positions(args.positions)
DRAWN = {m: f for m, f in METHODS.items() if m in SHOWN}
GT, GP = hemisphere_grid(args.step)
X = {"noise": [0, 0.25, 0.5, 1, 1.5, 2], "missing": [0, 2, 4, 6, 8, 10], "elevation": [0, 15, 30, 45, 60, 75],
     "width": [3, 5, 10, 20, 40, 80] if args.pattern == "cos" else [3, 4, 6, 8, 10, 14]}[args.vary]
shape = beam_db if args.pattern == "cos" else airy_db  # both: (theta, phi, theta0, phi0, n or ka)
all_dirs = [(0, 0)] + [(t, f) for t in (15, 30, 45, 60) for f in range(0, 360, 45)]


# Every case for one value of the varied condition: (pattern, noise, missing, seed)
def cases(x):
    noise = x if args.vary == "noise" else 0.3
    width = x if args.vary == "width" else (20 if args.pattern == "cos" else 10)
    dirs = [(x, f) for f in range(0, 360, 45)] if args.vary == "elevation" else all_dirs
    for (t0, p0) in dirs:
        for seed in range(args.seeds):
            missing = np.random.default_rng(seed).choice(list(positions), x, replace=False).tolist() if args.vary == "missing" else ()
            yield (lambda t, p, t0=t0, p0=p0: shape(t, p, t0, p0, width)), noise, missing, seed


res = {m: {k: np.zeros((len(X), 2)) for k in args.metrics} for m in DRAWN}  # (mean, std) per x
for i, x in enumerate(X):
    acc = {m: {k: [] for k in args.metrics} for m in DRAWN}
    for pattern, noise, missing, seed in cases(x):
        located, _ = locate(synthetic_frame(positions, noise_db=noise, missing=missing, seed=seed, pattern=pattern), positions)
        th = [r["theta_deg"] for r in located]
        ph = [r["phi_deg"] for r in located]
        vals = total_power_db(located)
        truth = pattern(GT, GP)
        for m, f in DRAWN.items():
            _, e = case_errors(f, th, ph, vals, truth, GT, GP)
            for k in args.metrics:
                acc[m][k].append(e[k])
    for m in DRAWN:
        for k in args.metrics:
            res[m][k][i] = np.nanmean(acc[m][k]), np.nanstd(acc[m][k])
    print(f"{args.vary} = {x:>5}: " + "  ".join(f"{m} {res[m][args.metrics[0]][i, 0]:.2f}" for m in DRAWN) + f"   ({args.metrics[0]})")

XLABEL = {"noise": "Noise per reading (dB)", "missing": "Number of silent nodes out of 36", "elevation": "Elevation of the beam (degrees from the top)",
          "width": "Beam exponent n of the cos^n pattern" if args.pattern == "cos" else "Airy aperture size ka"}
YLABEL = {"RMS dB <=60": "RMS error where the dome has nodes (dB)", "LOO dB": "Leave-one-out error at the nodes (dB)", "peak off deg": "Error of the beam direction (degrees)",
          "HPBW err deg": "Beamwidth error (degrees)", "sidelobe dB": "Sidelobe level error (dB)", "beamwidth err %": "Error of the half-power beamwidth (%)",
          "direction err deg": "Error of the beam direction (degrees)", "sidelobe level err dB": "Error of the sidelobe level (dB)"}
WHAT = {"noise": "noise", "missing": "silent nodes", "elevation": "beam elevation", "width": "beam width"}
fig, axes = plt.subplots(1, len(args.metrics), figsize=(5.5 * len(args.metrics), 4.2), squeeze=False, layout="constrained")
for ax, k in zip(axes[0], args.metrics):
    for m in DRAWN:
        mean, std = res[m][k].T
        color, marker = METHOD_STYLE[m]
        ax.plot(X, mean, color=color, marker=marker, lw=1.8, ms=5, label=m)
    ax.set_xlabel(XLABEL[args.vary]); ax.set_ylabel(YLABEL.get(k, k)); ax.set_ylim(0, None); ax.grid(alpha=0.25)
axes[0, 0].legend(fontsize=9, frameon=False)
fig.suptitle(f"Error against {WHAT[args.vary]}", fontsize=12)
fig.savefig(args.save, dpi=130) if args.save else plt.show()

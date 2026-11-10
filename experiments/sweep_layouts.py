# Reconstruction error against number of active nodes, for uniform and beam-centred non-uniform layouts
# drawn from a 200-slot test grid, with the old 36 positions as a separate reference. E.g.
#   python experiments/sweep_layouts.py --n 20
import argparse

import matplotlib.pyplot as plt
import numpy as np

from dome.detector import total_power_db
from dome.synthetic import beam_db, synthetic_frame
from dome.layouts import candidate_grid, nonuniform_subset, uniform_subset
from dome.positions import load_positions, locate
from dome.reconstruct import METHODS, hemisphere_grid, rms_error_db, sh_fit

p = argparse.ArgumentParser()
p.add_argument("--n", type=float, default=20, help="beam sharpness (cos^n)")
p.add_argument("--noise", type=float, default=0.3)
p.add_argument("--counts", type=int, nargs="*", default=[8, 16, 36, 64, 100, 150, 200])
p.add_argument("--step", type=float, default=3, help="evaluation grid step in degrees")
p.add_argument("--sh-ring", choices=["on", "off"], default="off",
               help="-46 dB horizon ring for the SH fit; off is better once slots reach the horizon")
args = p.parse_args()
SH_PAD = -46 if args.sh_ring == "on" else None

GT, GP = hemisphere_grid(args.step)
grid = candidate_grid(200)
old36 = load_positions("slot_tables/slots_old36.csv")
directions = [(0, 0)] + [(t, f) for t in (30, 60) for f in (0, 120, 240)]


# Spherical-harmonic degree that N points can support, capped
def sh_degree(n_active):
    return max(2, min(int(np.sqrt(n_active)) - 1, 14))


# Mean RMS error (theta <= 60 and whole dome) of each method over all beam directions
def evaluate(positions, active_for):
    err = {m: [[], []] for m in METHODS}
    for t0, p0 in directions:
        active = active_for(t0, p0)
        data = synthetic_frame(positions, t0, p0, args.n, noise_db=args.noise, active=active)
        located, _ = locate(data, positions)
        th = [r["theta_deg"] for r in located]
        ph = [r["phi_deg"] for r in located]
        vals = total_power_db(located)
        truth = beam_db(GT, GP, t0, p0, args.n)
        ests = {m: f(th, ph, vals, GT, GP) for m, f in METHODS.items()}
        ests["SH fit"] = sh_fit(th, ph, vals, GT, GP, L=sh_degree(len(active)), pad_db=SH_PAD)  # degree grows with the node count
        for m, est in ests.items():
            err[m][0].append(rms_error_db(est, truth, GT, theta_max=60))
            err[m][1].append(rms_error_db(est, truth, GT))
    return {m: (np.mean(e[0]), np.mean(e[1])) for m, e in err.items()}


results = {"uniform": {}, "nonuniform": {}}
for k in args.counts:
    results["uniform"][k] = evaluate(grid, lambda t0, p0: uniform_subset(grid, k))
    results["nonuniform"][k] = evaluate(grid, lambda t0, p0: nonuniform_subset(grid, k, t0, p0))
results["old36"] = evaluate(old36, lambda t0, p0: set(old36))

print(f"beam n={args.n}, noise {args.noise} dB, {len(directions)} directions, SH ring {args.sh_ring}; "
      f"RMS error in dB as theta<=60 / whole dome")
print(f"{'layout':>12} {'nodes':>5} {'SH L':>4} | " + " ".join(f"{m:>13}" for m in METHODS))
for layout in ("uniform", "nonuniform"):
    for k, r in results[layout].items():
        print(f"{layout:>12} {k:>5} {sh_degree(k):>4} | " + " ".join(f"{r[m][0]:5.2f} / {r[m][1]:5.2f}" for m in METHODS))
r = results["old36"]
print(f"{'old36':>12} {36:>5} {sh_degree(36):>4} | " + " ".join(f"{r[m][0]:5.2f} / {r[m][1]:5.2f}" for m in METHODS))

fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
for ax, layout in zip(axes, ("uniform", "nonuniform")):
    ks = list(results[layout])
    for m in METHODS:
        ax.plot(ks, [results[layout][k][m][1] for k in ks], "o-", label=m)
    ax.set(xscale="log", xlabel="active nodes", title=f"{layout} layout")
    ax.grid(True, which="both", alpha=0.3)
axes[0].set_ylabel("RMS error, whole dome (dB)")
axes[0].legend()
fig.suptitle(f"Reconstruction error vs node count, cos^{args.n:g} beam, {len(directions)} directions")
plt.show()

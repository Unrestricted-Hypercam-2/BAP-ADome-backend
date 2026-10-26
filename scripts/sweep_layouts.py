import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.fake import beam_db, fake_measurement, total_power_db
from backend.layouts import candidate_grid, nonuniform_subset, uniform_subset
from backend.positions import load_positions, locate
from backend.reconstruct import cubic_old, hemisphere_grid, rbf, rms_error_db, sh_fit

# Reconstruction error against number of active nodes, for uniform and beam-centred non-uniform layouts
# drawn from a 200-slot test grid, with the old 36 positions as a separate reference. E.g.
#   python scripts/sweep_layouts.py --n 20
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
old36 = load_positions("config/slots_old36.csv")
directions = [(0, 0)] + [(t, f) for t in (30, 60) for f in (0, 120, 240)]


# Spherical-harmonic degree that N points can support, capped
def sh_degree(n_active):
    return max(2, min(int(np.sqrt(n_active)) - 1, 14))


# Mean RMS error (theta <= 60 and whole dome) of each method over all beam directions
def evaluate(positions, active_for):
    err = {m: [[], []] for m in ("cubic", "rbf", "sh")}
    for t0, p0 in directions:
        active = active_for(t0, p0)
        data = fake_measurement(positions, t0, p0, args.n, noise_db=args.noise, active=active)
        located, _ = locate(data, positions)
        th = [r["theta_deg"] for r in located]
        ph = [r["phi_deg"] for r in located]
        vals = total_power_db(located)
        truth = beam_db(GT, GP, t0, p0, args.n)
        ests = {"cubic": cubic_old(th, ph, vals, GT, GP),
                "rbf": rbf(th, ph, vals, GT, GP),
                "sh": sh_fit(th, ph, vals, GT, GP, L=sh_degree(len(active)), pad_db=SH_PAD)}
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
print(f"{'layout':>12} {'nodes':>5} {'SH L':>4} | {'cubic':>13} {'rbf':>13} {'sh fit':>13}")
for layout in ("uniform", "nonuniform"):
    for k, r in results[layout].items():
        print(f"{layout:>12} {k:>5} {sh_degree(k):>4} | " + " ".join(f"{r[m][0]:5.2f} / {r[m][1]:5.2f}" for m in ("cubic", "rbf", "sh")))
r = results["old36"]
print(f"{'old36':>12} {36:>5} {sh_degree(36):>4} | " + " ".join(f"{r[m][0]:5.2f} / {r[m][1]:5.2f}" for m in ("cubic", "rbf", "sh")))

fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
for ax, layout in zip(axes, ("uniform", "nonuniform")):
    ks = list(results[layout])
    for m, label in (("cubic", "Old cubic"), ("rbf", "RBF"), ("sh", "SH fit")):
        (line,) = ax.plot(ks, [results[layout][k][m][1] for k in ks], "o-", label=label)
        ax.plot(36, results["old36"][m][1], "*", color=line.get_color(), markersize=13, markeredgecolor="black")
    ax.plot([], [], "k*", markersize=10, label="old 36 positions (same method colour)")
    ax.set(xscale="log", xlabel="active nodes", title=f"{layout} layout")
    ax.grid(True, which="both", alpha=0.3)
axes[0].set_ylabel("RMS error, whole dome (dB)")
axes[0].legend()
fig.suptitle(f"Reconstruction error vs node count, cos^{args.n:g} beam, {len(directions)} directions")
plt.show()

# The sampling study: reconstruction error against the number of evenly spread nodes, per antenna type, for the four
# candidate methods, with every node carrying a random gain error, with and without relative calibration. One figure
# per antenna type and a CSV of every curve, which the advisor reads. E.g.
#   python experiments/sweep_nodes.py                       # all five types, ~5 minutes
#   python experiments/sweep_nodes.py --types horn --nodes 20 40 80 --seeds 1
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from dome.calibration import offsets_from_frame
from dome.detector import total_power_db
from dome.interpolation import cubic_old, lobe_rbf, rbf, slepian
from dome.metrics import beamwidth_deg, hemisphere_grid, peak_error, rms_error_db, rms_error_lin
from dome.positions import locate
from dome.plot import METHOD_STYLE
from dome.synthetic import ANTENNAS, candidate_grid, draw_node_errors, synthetic_frame, uniform_subset

CANDIDATES = {"Old cubic": cubic_old, "RBF": rbf, "Slepian": slepian, "Lobe+RBF": lobe_rbf}
DIRECTIONS = [(0, 0), (20, 45), (20, 225), (40, 100), (40, 280), (55, 160)]  # where the beam points

p = argparse.ArgumentParser()
p.add_argument("--types", nargs="*", default=list(ANTENNAS), choices=list(ANTENNAS))
p.add_argument("--nodes", type=int, nargs="*", default=[10, 15, 20, 30, 40, 60, 80, 120, 160, 200])
p.add_argument("--seeds", type=int, default=2, help="random draws of node errors and noise per direction")
p.add_argument("--noise", type=float, default=0.3, help="noise per reading, dB")
p.add_argument("--node-db", type=float, default=2.0, help="std of the gain error per node, dB")
p.add_argument("--channel-db", type=float, default=0.5, help="std of the extra error per channel, dB")
p.add_argument("--step", type=float, default=3, help="evaluation grid step, degrees")
p.add_argument("--theta-max", type=float, default=75, help="outermost slot ring, degrees; errors are scored up to here")
p.add_argument("--out", type=Path, default=Path("docs/figures"))
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)

GT, GP = hemisphere_grid(args.step)
grid = candidate_grid(200, args.theta_max)
rows = []  # one per (type, nodes, method, calibrated): mean and std over directions x seeds
for name in args.types:
    pattern = ANTENNAS[name]
    for n in args.nodes:
        positions = {k: grid[k] for k in uniform_subset(grid, n)}
        err = {(m, cal): {"rms": [], "lobe": [], "level": [], "peak": [], "hpbw": []} for m in CANDIDATES for cal in (False, True)}
        L = min(12, int(np.sqrt(2 * n)) - 1)  # harmonic degree for the Slepian fit grows with the nodes: (L+1)^2 / 2 concentrated functions <= n
        for t0, p0 in DIRECTIONS:
            truth = pattern(GT, GP, t0, p0)
            expected = {k: float(pattern(t, f, t0, p0)) for k, (t, f) in positions.items()}  # true level at every node, for the calibration frame
            for seed in range(args.seeds):
                node_err, chan_err = draw_node_errors(positions, args.node_db, args.channel_db, seed)
                pat = lambda t, f: pattern(t, f, t0, p0)
                frame = synthetic_frame(positions, noise_db=args.noise, seed=seed, pattern=pat, node_offsets=node_err, channel_offsets=chan_err)
                cal_frame = synthetic_frame(positions, noise_db=args.noise, seed=seed + 1000, pattern=pat, node_offsets=node_err, channel_offsets=chan_err,
                                            pol_split=0.5)  # the calibration source is polarised differently from the antenna under test, so the channel error is only partly removed
                offsets = offsets_from_frame(cal_frame, expected)
                located, _ = locate(frame, positions)
                th, ph = [r["theta_deg"] for r in located], [r["phi_deg"] for r in located]
                raw = total_power_db(located)
                for m, f in CANDIDATES.items():
                    for cal in (False, True):
                        vals = raw - [offsets[r["pogo_ID"]] for r in located] if cal else raw  # same conversion as the pipeline, on this grid
                        est = f(th, ph, vals, GT, GP, L=L) if m == "Slepian" else f(th, ph, vals, GT, GP)
                        err[(m, cal)]["rms"].append(rms_error_db(est, truth, GT, theta_max=args.theta_max))
                        err[(m, cal)]["lobe"].append(rms_error_db(est, truth, GT, theta_max=args.theta_max, above_db=20))  # main lobe only
                        err[(m, cal)]["level"].append(10 * np.log10(rms_error_lin(est, truth, GT, theta_max=args.theta_max)))  # error level re peak, dB
                        err[(m, cal)]["peak"].append(peak_error(est, truth, GT, GP)[0])
                        err[(m, cal)]["hpbw"].append(beamwidth_deg(est, GT, GP) - beamwidth_deg(truth, GT, GP))
        for (m, cal), e in err.items():
            rows.append({"type": name, "nodes": n, "method": m, "calibrated": int(cal),
                         **{f"{k}_mean": float(np.mean(v)) for k, v in e.items()}, **{f"{k}_std": float(np.std(v)) for k, v in e.items()}})
        best = min((r for r in rows if r["type"] == name and r["nodes"] == n and r["calibrated"]), key=lambda r: r["lobe_mean"])
        print(f"{name:6} {n:4d} nodes: best main-lobe {best['method']:9} {best['lobe_mean']:.2f} dB; "
              + "  ".join(f"{m} {np.mean(err[(m, True)]['lobe']):.2f}/{np.mean(err[(m, False)]['lobe']):.2f}" for m in CANDIDATES))

with open(args.out / "nodes_sweep.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# one figure per type: RMS dB and peak error against nodes, solid = calibrated, dashed = uncalibrated
for name in args.types:
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.5), layout="constrained")
    for m in CANDIDATES:
        color, marker = METHOD_STYLE[m]
        for cal, ls in ((True, "-"), (False, "--")):
            sel = sorted((r for r in rows if r["type"] == name and r["method"] == m and r["calibrated"] == int(cal)), key=lambda r: r["nodes"])
            x = [r["nodes"] for r in sel]
            axes[0].plot(x, [r["lobe_mean"] for r in sel], ls, color=color, marker=marker, ms=5, lw=2, label=f"{m}{'' if cal else ' (uncalibrated)'}")
            axes[1].plot(x, [r["level_mean"] for r in sel], ls, color=color, marker=marker, ms=5, lw=2)
            axes[2].plot(x, [r["peak_mean"] for r in sel], ls, color=color, marker=marker, ms=5, lw=2)
    axes[0].set_ylabel("main-lobe RMS error, dB (truth within 20 dB of peak)"); axes[1].set_ylabel("error level re peak, dB"); axes[2].set_ylabel("peak direction error, deg")
    for ax in axes:
        ax.set_xlabel("nodes, evenly spread"); ax.set_xscale("log"); ax.set_xticks(args.nodes); ax.set_xticklabels(args.nodes); ax.grid(alpha=0.3)
    axes[0].axhline(1.0, color="k", lw=0.8, alpha=0.5)
    axes[0].legend(fontsize=8, ncol=2)
    fig.suptitle(f"{name}: node gain error {args.node_db} dB, channel error {args.channel_db} dB, noise {args.noise} dB; solid calibrated, dashed not")
    fig.savefig(args.out / f"nodes_{name}.png", dpi=120); plt.close(fig)

# the guideline table: smallest node count at which the calibrated error is below 1 dB, per type and method
for key, label in (("lobe_mean", "main-lobe RMS < 1 dB"), ("level_mean", "error level < -20 dB re peak")):
    print(f"\nnodes needed for {label}, calibrated (- = not reached):")
    print(f"{'type':8}" + "".join(f"{m:>11}" for m in CANDIDATES))
    for name in args.types:
        line = f"{name:8}"
        for m in CANDIDATES:
            ok = [r["nodes"] for r in rows if r["type"] == name and r["method"] == m and r["calibrated"] and r[key] < (1.0 if key == "lobe_mean" else -20.0)]
            line += f"{min(ok) if ok else '-':>11}"
        print(line)

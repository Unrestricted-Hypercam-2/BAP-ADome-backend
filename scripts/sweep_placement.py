# Two questions about where the nodes go, answered with the sampling study's own machinery (scripts/sweep_nodes.py,
# RBF, with calibration): is it better to spread the nodes evenly or to cluster part of them around the beam, and how
# much does it cost when nodes are mounted a little off their tabled position? Two figures and two CSVs. E.g.
#   python scripts/sweep_placement.py                 # about a minute
import argparse
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--types", nargs="*", default=["patch", "horn", "narrow_horn", "array"])
p.add_argument("--nodes", type=int, nargs="*", default=[20, 30, 40, 60, 80, 120])
p.add_argument("--focus", type=float, nargs="*", default=[0, 0.3, 0.6], help="fractions of the nodes clustered around the beam")
p.add_argument("--pos-deg", type=float, nargs="*", default=[0, 1, 2, 3, 5], help="RMS node position errors, degrees")
p.add_argument("--seeds", type=int, default=5)
p.add_argument("--out", type=Path, default=Path("docs/figures"))
args = p.parse_args()

NAME = {"patch": "Patch, 60° beam", "horn": "Horn, 30° beam", "narrow_horn": "Narrow horn, 20° beam", "array": "8 × 8 array, 13° beam with sidelobes"}
INK, COLORS = "#222222", ["#222222", "#2a78d6", "#e8590c", "#1baf7a", "#8e44ad"]


# One run of the sampling study with RBF only; the calibrated rows as {(type, nodes): row of floats}
def study(*extra):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--seeds", str(args.seeds), "--out", tmp,
               "--types", *args.types, "--nodes", *map(str, args.nodes), *map(str, extra)]
        subprocess.run(cmd, check=True, capture_output=True)
        rows = list(csv.DictReader(open(Path(tmp) / "rbf_sweep.csv")))
    return {(r["type"], int(r["nodes"])): {k: float(v) for k, v in r.items() if k not in ("type", "method")} for r in rows if r["calibrated"] == "1"}


# Write every curve of one experiment, so the figures can be checked against the numbers
def save(path, results, column):
    keys = ["lobe_mean", "lobe_std", "rms_mean", "rms_std", "peak_mean", "hpbw_mean"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow([column, "type", "nodes", *keys])
        for value, res in results.items():
            for (t, n), r in sorted(res.items()):
                w.writerow([value, t, n, *(f"{r[k]:.4f}" for k in keys)])


layout = {f: study("--focus", f) for f in args.focus}
position = {d: study("--pos-deg", d) for d in args.pos_deg}
args.out.mkdir(parents=True, exist_ok=True)
save(args.out / "placement_layout.csv", layout, "fraction_around_beam")
save(args.out / "placement_position.csv", position, "position_error_deg")

# Figure 1: evenly spread against clustered around the beam; top row the main beam, bottom row the whole dome
label = lambda f: "All nodes evenly spread" if f == 0 else f"{f:.0%} of the nodes clustered around the beam"
fig, axes = plt.subplots(2, len(args.types), figsize=(3.6 * len(args.types), 6.4), layout="constrained", sharex=True, squeeze=False)
for col, t in enumerate(args.types):
    for row, (key, what) in enumerate((("lobe", "Error in the main beam (dB)"), ("rms", "Error over the whole dome (dB)"))):
        ax = axes[row, col]
        for f, c in zip(args.focus, COLORS):
            ax.plot(args.nodes, [layout[f][(t, n)][f"{key}_mean"] for n in args.nodes], "-o", color=c, ms=4, lw=1.8, label=label(f))
        ax.set_xscale("log"); ax.set_xticks(args.nodes); ax.set_xticklabels(args.nodes); ax.minorticks_off(); ax.grid(alpha=0.25); ax.set_ylim(0, None)
        if row == 0:
            ax.set_title(NAME.get(t, t), fontsize=10)
            ax.axhline(1, color="gray", lw=0.8)
        if col == 0:
            ax.set_ylabel(what)
        if row == 1:
            ax.set_xlabel("Number of nodes")
axes[0, 0].legend(fontsize=8, frameon=False)
fig.suptitle("Node placement: evenly spread or clustered around the beam\n", fontsize=12)
fig.text(0.5, 0.955, "RBF interpolation with calibration, mean of 30 cases per point. Grey line: the 1 dB target", ha="center", fontsize=9, color="#555555")
fig.savefig(args.out / "placement_layout.png", dpi=130); plt.close(fig)

# Figure 2: error in the main beam against the node position error, one panel per number of nodes
smooth = [t for t in args.types if t != "array"]  # the array is not resolved at any position error, it would only stretch the scale
counts = [n for n in (20, 40, 80) if n in args.nodes] or args.nodes[:3]
fig, axes = plt.subplots(1, len(counts), figsize=(4.2 * len(counts), 4.0), layout="constrained", sharey=True, squeeze=False)
for ax, n in zip(axes[0], counts):
    for t, c in zip(smooth, COLORS[1:]):
        mean = [position[d][(t, n)]["lobe_mean"] for d in args.pos_deg]; std = [position[d][(t, n)]["lobe_std"] for d in args.pos_deg]
        ax.plot(args.pos_deg, mean, "-o", color=c, ms=4, lw=1.8, label=NAME.get(t, t))
        ax.fill_between(args.pos_deg, [m - s for m, s in zip(mean, std)], [m + s for m, s in zip(mean, std)], color=c, alpha=0.15, lw=0)
    ax.axhline(1, color="gray", lw=0.8); ax.grid(alpha=0.25); ax.set_ylim(0, None)
    ax.set_title(f"{n} nodes", fontsize=10); ax.set_xlabel("Node position error (degrees, RMS)")
axes[0, 0].set_ylabel("Error in the main beam (dB)"); axes[0, 0].legend(fontsize=8, frameon=False)
fig.suptitle("Effect of node position errors on the reconstructed main beam\n", fontsize=12)
fig.text(0.5, 0.925, "RBF interpolation with calibration. Bands: spread over beam directions and random draws. Grey line: the 1 dB target", ha="center", fontsize=9, color="#555555")
fig.savefig(args.out / "placement_position.png", dpi=130); plt.close(fig)

# The tables the write-up quotes
print("Error in the main beam / over the whole dome (dB), by placement:")
for t in args.types:
    for n in counts:
        print(f"  {t:12} {n:4d} nodes: " + "   ".join(f"{label(f).split(' of')[0] if f else 'even'} {layout[f][(t, n)]['lobe_mean']:.2f} / {layout[f][(t, n)]['rms_mean']:.2f}" for f in args.focus))
print("Error in the main beam (dB) and beam direction error (degrees), by node position error:")
for t in smooth:
    for n in counts:
        print(f"  {t:12} {n:4d} nodes: " + "   ".join(f"{d:g}°: {position[d][(t, n)]['lobe_mean']:.2f} dB, {position[d][(t, n)]['peak_mean']:.1f}°" for d in args.pos_deg))

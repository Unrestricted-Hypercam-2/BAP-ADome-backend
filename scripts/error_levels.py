# What the measurement errors cost on top of the spacing of the nodes: the errors of the reconstruction against the
# level of the measurement errors, from several runs of the node study that differ only in that level. Level 0 is no
# error at all, level 1 the study's own setting (2 dB gain error per node, 0.5 dB per channel, 0.3 dB noise), and the
# three are scaled together. One row of panels per measure, one column per antenna, one line per number of nodes;
# solid with the per-node calibration, dashed without. E.g.
#   python scripts/error_levels.py --runs 0=docs/figures/dome/level_0.csv 0.5=docs/figures/dome/level_0.5.csv 1=docs/figures/dome/level_1.csv 2=docs/figures/dome/level_2.csv
import argparse
import csv

import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--runs", nargs="+", required=True, metavar="LEVEL=TABLE", help="the sweep table of every error level")
p.add_argument("--types", nargs="*", default=["array_4x4", "array_6x6", "array"])
p.add_argument("--method", default="RBF")
p.add_argument("--node-db", type=float, default=2.0, help="gain error per node at level 1, dB: the scale of the x axis")
p.add_argument("--save", default="docs/figures/error_levels.png")
args = p.parse_args()

NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array"}
COLORS = ["#eda100", "#1f6fd1", "#1baf7a", "#7b4fc4", "#e4572e", "#555555"]
PANELS = [("lobe", "RMSE in the main lobe (dB)"), ("peak_db_std", "Spread of the peak power error (dB)"), ("sll", "Sidelobe level error (dB)")]
runs = {float(level): [r for r in csv.DictReader(open(path)) if r["method"] == args.method] for level, path in (x.split("=", 1) for x in args.runs)}
levels = sorted(runs)
nodes = sorted({int(r["nodes"]) for rows in runs.values() for r in rows})
value = lambda level, t, n, cal, k: next((float(r[k if k.endswith("_std") else f"{k}_mean"]) for r in runs[level] if r["type"] == t and int(r["nodes"]) == n and r["calibrated"] == cal), float("nan"))
fig, axes = plt.subplots(len(PANELS), len(args.types), figsize=(5.4 * len(args.types), 3.7 * len(PANELS)), layout="constrained", squeeze=False)
for col, t in enumerate(args.types):
    print(f"\n{NAME.get(t, t)}, {args.method}, calibrated: RMSE in the main lobe (dB) at a gain error per node of " + ", ".join(f"{args.node_db * l:g} dB" for l in levels))
    for n in nodes:
        print(f"  {n:4d} nodes: " + "  ".join(f"{value(l, t, n, '1', 'lobe'):.2f}" for l in levels))
    for row, (k, label) in enumerate(PANELS):
        ax = axes[row][col]
        for n, color in zip(nodes, COLORS):
            ax.plot([args.node_db * l for l in levels], [value(l, t, n, "1", k) for l in levels], "-o", color=color, ms=4, lw=1.8, label=f"{n} nodes")
            ax.plot([args.node_db * l for l in levels], [value(l, t, n, "0", k) for l in levels], "--", color=color, lw=1.0)
        ax.set_xlabel("Gain error per node before calibration (dB, 1 standard deviation)"); ax.set_ylabel(label); ax.set_ylim(0, None); ax.grid(alpha=0.25)
        if row == 0:
            ax.set_title(NAME.get(t, t), fontsize=11)
fig.legend(*axes[0][0].get_legend_handles_labels(), loc="outside lower center", ncol=len(nodes), fontsize=9, frameon=False)
fig.suptitle(f"Errors against the level of the measurement errors, {args.method}. Solid: with the per-node calibration. Dashed: without.\n"
             "At 0 dB only the spacing of the nodes is left; channel error and noise are scaled along with the gain error", fontsize=12)
fig.savefig(args.save, dpi=130); print(f"\nwrote {args.save}")

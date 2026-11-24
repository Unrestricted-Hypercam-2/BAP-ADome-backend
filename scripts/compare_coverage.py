# How far down the dome should the nodes go? The node study run on the dome's slots several times, with the nodes spread
# down to a different angle from the top each time and the errors always taken over the dome down to 75 degrees
# (scripts/sweep_nodes.py --positions config/slots_dome.csv --theta-max 60 ... 90 --score-max 75). Reads every table
# sweep_to_<angle>.csv in docs/figures/dome and draws the errors against that angle, one line per number of nodes. E.g.
#   python scripts/compare_coverage.py                            # docs/figures/coverage.png and a table
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--folder", type=Path, default=Path("docs/figures/dome"))
p.add_argument("--types", nargs="*", default=["array_4x4", "array_6x6", "horn"])
p.add_argument("--nodes", type=int, nargs="*", default=[40, 100, 200])
p.add_argument("--save", default="docs/figures/coverage.png")
args = p.parse_args()

COLORS = ["#e4572e", "#1f6fd1", "#1baf7a", "#eda100", "#7b4fc4"]
NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array", "fan": "8 x 2 fan beam", "horn": "horn", "patch": "patch"}
ROWS = [("rms", "RMS error over the dome\ndown to 75° (dB)"), ("width", "Error of the half-power\nbeamwidth (%)")]
data = {}  # (coverage angle, type, nodes) -> the row of RBF with calibration
for f in sorted(args.folder.glob("sweep_to_*.csv")):
    for r in csv.DictReader(open(f)):
        if r["method"] == "RBF" and r["calibrated"] == "1":
            data[(int(f.stem.split("_")[-1]), r["type"], int(r["nodes"]))] = r
angles = sorted({c for c, _, _ in data})
fig, axes = plt.subplots(len(ROWS), len(args.types), figsize=(5.4 * len(args.types), 3.6 * len(ROWS)), layout="constrained", squeeze=False, sharex=True)
for j, t in enumerate(args.types):
    for i, (k, label) in enumerate(ROWS):
        ax = axes[i][j]
        for n, color in zip(args.nodes, COLORS):
            have = [c for c in angles if (c, t, n) in data]
            ax.errorbar(have, [float(data[(c, t, n)][f"{k}_mean"]) for c in have], yerr=[float(data[(c, t, n)][f"{k}_std"]) for c in have],
                        color=color, marker="o", ms=4, lw=1.8, capsize=2, label=f"{n} nodes")
        ax.set_xticks(angles); ax.grid(alpha=0.25); ax.set_ylim(0, None)
        if j == 0:
            ax.set_ylabel(label)
        if i == 0:
            ax.set_title(NAME.get(t, t), fontsize=11)
        else:
            ax.set_xlabel("Nodes spread from the top down to (degrees)")
axes[0][0].legend(frameon=False, fontsize=9, title="Bars: spread (1 standard deviation)\nover beam directions and random draws", title_fontsize=8)
fig.suptitle("Coverage of the dome: errors for the same number of nodes, RBF, calibrated", fontsize=13)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
for k, label in ROWS:
    print(f"\n{' '.join(label.split())}, RBF, calibrated:\n{'antenna':16}{'nodes':>6}" + "".join(f"{'to ' + str(c):>8}" for c in angles))
    for t in args.types:
        for n in args.nodes:
            print(f"{NAME.get(t, t):16}{n:>6}" + "".join(f"{float(data[(c, t, n)][f'{k}_mean']):8.1f}" if (c, t, n) in data else f"{'-':>8}" for c in angles))

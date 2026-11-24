# How far down the dome should the nodes go? The node study run on the dome's slots three times, with the nodes spread
# down to 60, 75 and 90 degrees from the top and the errors always taken over the dome down to 75 degrees
# (scripts/sweep_nodes.py --positions config/slots_dome.csv --theta-max 60|75|90 --score-max 75). Reads the three tables
# in docs/figures/dome and draws the integrated error against the number of nodes, one line per coverage. E.g.
#   python scripts/compare_coverage.py                            # docs/figures/coverage.png and a table
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--folder", type=Path, default=Path("docs/figures/dome"))
p.add_argument("--types", nargs="*", default=["array_4x4", "array_6x6", "horn"])
p.add_argument("--save", default="docs/figures/coverage.png")
args = p.parse_args()

COVER = {60: "#e4572e", 75: "#1f6fd1", 90: "#1baf7a"}
NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array", "fan": "8 x 2 fan beam", "horn": "horn", "patch": "patch"}
data = {c: [r for r in csv.DictReader(open(args.folder / f"sweep_to_{c}.csv")) if r["method"] == "RBF" and r["calibrated"] == "1"] for c in COVER}
fig, axes = plt.subplots(1, len(args.types), figsize=(5.6 * len(args.types), 4.4), layout="constrained", squeeze=False)
for ax, t in zip(axes[0], args.types):
    for c, color in COVER.items():
        sel = sorted((int(r["nodes"]), float(r["rms_mean"]), float(r["rms_std"])) for r in data[c] if r["type"] == t)
        ax.errorbar([n for n, _, _ in sel], [e for _, e, _ in sel], yerr=[s for _, _, s in sel], color=color, marker="o", ms=4, lw=1.8, capsize=2, label=f"nodes down to {c}°")
    ax.set_xscale("log"); ticks = [n for n, _, _ in sel]; ax.set_xticks(ticks); ax.set_xticklabels(ticks); ax.minorticks_off(); ax.grid(alpha=0.25); ax.set_ylim(0, None)
    ax.set_xlabel("Number of nodes, chosen evenly from the dome's slots"); ax.set_ylabel("RMS error over the dome down to 75° (dB)"); ax.set_title(NAME.get(t, t), fontsize=11)
axes[0][0].legend(frameon=False, fontsize=9, title="Bars: spread (1 standard deviation)\nover beam directions and random draws", title_fontsize=8)
fig.suptitle("Coverage of the dome: integrated error for the same number of nodes, RBF, calibrated", fontsize=13)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
print(f"\nRMS error over the dome down to 75 degrees (dB), RBF, calibrated:\n{'antenna':16}{'nodes':>6}" + "".join(f"{'to ' + str(c):>8}" for c in COVER))
for t in args.types:
    for n in ("40", "60", "100", "200"):
        print(f"{NAME.get(t, t):16}{n:>6}" + "".join(f"{next(float(r['rms_mean']) for r in data[c] if r['type'] == t and r['nodes'] == n):8.1f}" for c in COVER))

# How far down the dome should the nodes go? The node study run on the dome's slots several times, with the nodes spread
# down to a different angle from the top each time and the errors always taken over the dome down to 75 degrees
# (scripts/sweep_nodes.py --positions config/slots_dome.csv --theta-max 60 ... 90 --score-max 75). Reads every table
# sweep_to_<angle>.csv in docs/figures/dome/coverage and draws the errors against that angle, one line per number of
# nodes. Where the folder also has own_to_<angle>.csv, the same run with the errors taken only as far down as the nodes
# go, that is drawn dashed: the gap between the two is what guessing the part below the nodes costs. E.g.
#   python scripts/compare_coverage.py                            # docs/figures/coverage.png and a table
#   python scripts/compare_coverage.py --steer 53.1 --rows lobe point width --save docs/figures/coverage_edge.png   # the beam at the edge of the scan range
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--folder", type=Path, default=Path("docs/figures/dome/coverage"))
p.add_argument("--types", nargs="*", default=["array_4x4", "array_6x6", "horn"])
p.add_argument("--nodes", type=int, nargs="*", default=[40, 100, 200])
p.add_argument("--rows", nargs="*", default=["rms", "width"], help="the errors to draw, one row of panels each: rms, lobe, nmse, peak_db, point, width, sll")
p.add_argument("--steer", help="only the beams steered this far from the top, degrees as in the tables (e.g. 53.1); all scan states by default")
p.add_argument("--save", default="docs/figures/coverage.png")
args = p.parse_args()

COLORS = ["#e4572e", "#1f6fd1", "#1baf7a", "#eda100", "#7b4fc4"]
NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array", "fan": "8 x 2 fan beam", "horn": "horn", "patch": "patch"}
LABEL = {"rms": "RMS error over the dome\ndown to 75° (dB)", "lobe": "RMS error in the\nmain lobe (dB)", "nmse": "Normalised MSE (dB)", "peak_db": "Peak power error (dB)",
         "point": "Error of the beam direction\n(degrees)", "width": "Error of the half-power\nbeamwidth (%)", "sll": "Error of the sidelobe\nlevel (dB)"}
ROWS = [(k, LABEL[k]) for k in args.rows]
stem, keep = ("steering_to", lambda r: r["steer_deg"] == args.steer) if args.steer else ("sweep_to", lambda r: True)  # the table per steering angle, or the one over all scan states
data = {}  # (coverage angle, type, nodes) -> the row of RBF with calibration
for f in sorted(args.folder.glob(f"{stem}_*.csv")):
    for r in csv.DictReader(open(f)):
        if r["method"] == "RBF" and r["calibrated"] == "1" and keep(r):
            data[(int(f.stem.split("_")[-1]), r["type"], int(r["nodes"]))] = r
angles = sorted({c for c, _, _ in data})
own = {(int(f.stem.split("_")[-1]), r["type"], int(r["nodes"])): r for f in sorted(args.folder.glob("own_to_*.csv")) for r in csv.DictReader(open(f))
       if r["method"] == "RBF" and r["calibrated"] == "1" and not args.steer}  # scored only where there are nodes
fig, axes = plt.subplots(len(ROWS), len(args.types), figsize=(5.4 * len(args.types), 3.6 * len(ROWS)), layout="constrained", squeeze=False, sharex=True)
for j, t in enumerate(args.types):
    for i, (k, label) in enumerate(ROWS):
        ax = axes[i][j]
        for n, color in zip(args.nodes, COLORS):
            have = [c for c in angles if (c, t, n) in data]
            ax.errorbar(have, [float(data[(c, t, n)][f"{k}_mean"]) for c in have], yerr=[float(data[(c, t, n)][f"{k}_std"]) for c in have],
                        color=color, marker="o", ms=4, lw=1.8, capsize=2, label=f"{n} nodes")
            inside = sorted(c for c in angles if (c, t, n) in own)
            if inside and k == "rms":  # joined to the solid line at 75 degrees, where the two are the same
                ax.plot(inside + [75], [float(own[(c, t, n)]["rms_mean"]) for c in inside] + [float(data[(75, t, n)]["rms_mean"])], "--", color=color, lw=1.2)
        ax.set_xticks(angles); ax.grid(alpha=0.25)
        if k not in ("nmse", "peak_db"):  # these two go below zero
            ax.set_ylim(0, None)
        if j == 0:
            ax.set_ylabel(label)
        if i == 0:
            ax.set_title(NAME.get(t, t), fontsize=11)
        if i == len(ROWS) - 1:
            ax.set_xlabel("Nodes spread from the top down to (degrees)")
axes[0][0].legend(frameon=False, fontsize=9, title="Bars: spread (1 standard deviation)\nover beam directions and random draws", title_fontsize=8)
fig.suptitle("Coverage of the dome: errors for the same number of nodes, RBF, calibrated" + (f", beam steered to {args.steer}° from the top" if args.steer else "")
             + ("\nSolid: errors taken down to 75°. Dashed: only as far down as the nodes go" if own else ""), fontsize=13)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
for k, label in ROWS:
    print(f"\n{' '.join(label.split())}, RBF, calibrated{', beam steered to ' + args.steer if args.steer else ''}:\n{'antenna':16}{'nodes':>6}" + "".join(f"{'to ' + str(c):>8}" for c in angles))
    for t in args.types:
        for n in args.nodes:
            print(f"{NAME.get(t, t):16}{n:>6}" + "".join(f"{float(data[(c, t, n)][f'{k}_mean']):8.1f}" if (c, t, n) in data else f"{'-':>8}" for c in angles))
if own:
    print(f"\nRMS error only as far down as the nodes go (dB), RBF, calibrated:\n{'antenna':16}{'nodes':>6}" + "".join(f"{'to ' + str(c):>8}" for c in sorted({c for c, _, _ in own})))
    for t in args.types:
        for n in args.nodes:
            print(f"{NAME.get(t, t):16}{n:>6}" + "".join(f"{float(own[(c, t, n)]['rms_mean']):8.1f}" for c in sorted({c for c, _, _ in own}) if (c, t, n) in own))

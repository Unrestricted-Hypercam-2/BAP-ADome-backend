# Does the reconstruction get worse when the beam is steered away from the top? Reads the errors per steering angle that
# the node study keeps (scripts/sweep_nodes.py --steer-u ..., docs/figures/dome/steering_to_75.csv) and draws them
# against the steering angle, one line per antenna, for one number of nodes. E.g.
#   python scripts/steering_errors.py                             # docs/figures/steering_errors.png and a table
#   python scripts/steering_errors.py --nodes 200 --types array array_6x6
import argparse
import csv

import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--table", default="docs/figures/dome/steering_to_75.csv")
p.add_argument("--types", nargs="*", default=["array_4x4", "array_5x5", "array_6x6", "horn", "patch"])
p.add_argument("--nodes", type=int, default=100)
p.add_argument("--save", default="docs/figures/steering_errors.png")
args = p.parse_args()

COLORS = ["#1f6fd1", "#e4572e", "#1baf7a", "#eda100", "#7b4fc4", "#555555", "#c2409f"]
NAME = {"array_3x3": "3 x 3 array", "array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array",
        "array_10x10": "10 x 10 array", "array_12x12": "12 x 12 array", "fan": "8 x 2 fan beam"}
PANELS = [("lobe", "RMS error in the main lobe (dB)"), ("width", "Error of the half-power beamwidth (%)"), ("point", "Error of the beam direction (degrees)"),
          ("sll", "Error of the sidelobe level (dB)")]
rows = [r for r in csv.DictReader(open(args.table)) if r["method"] == "RBF" and r["calibrated"] == "1" and int(r["nodes"]) == args.nodes]
fig, axes = plt.subplots(1, len(PANELS), figsize=(4.6 * len(PANELS), 4.3), layout="constrained")
for ax, (k, label) in zip(axes, PANELS):
    for t, color in zip(args.types, COLORS):
        sel = sorted((float(r["steer_deg"]), float(r[f"{k}_mean"])) for r in rows if r["type"] == t and r[f"{k}_mean"] != "nan")
        if len(sel) > 1:  # a single beam has a sidelobe level in at most a stray direction
            ax.plot([s for s, _ in sel], [e for _, e in sel], "-o", color=color, ms=4, lw=1.8, label=NAME.get(t, t.replace("_", " ")))
    ax.set_xlabel("Beam steered from the top (degrees)"); ax.set_ylabel(label); ax.set_ylim(0, None); ax.grid(alpha=0.25)
fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=len(args.types), fontsize=9, frameon=False)
fig.suptitle(f"Errors against steering angle: {args.nodes} nodes on the dome's slots, RBF, calibrated (steps of 0.2 in u = sin θ)", fontsize=13)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
angles = sorted({float(r["steer_deg"]) for r in rows})
for k, label in PANELS:
    print(f"\n{label}, {args.nodes} nodes:\n{'antenna':16}" + "".join(f"{a:>8.1f}" for a in angles))
    for t in args.types:
        at = {float(r["steer_deg"]): float(r[f"{k}_mean"]) for r in rows if r["type"] == t}
        print(f"{NAME.get(t, t.replace('_', ' ')):16}" + "".join(f"{at[a]:8.1f}" if a in at else f"{'-':>8}" for a in angles))

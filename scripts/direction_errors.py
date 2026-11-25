# Is the reconstruction worse for a beam pointing one way around the dome than another? Reads the errors per beam
# direction that the node study keeps (scripts/sweep_nodes.py --steer-u ..., docs/figures/dome/directions_to_75.csv)
# and draws the main-lobe error against the angle around the dome, one panel per antenna, one line per steering angle.
# A weak spot of the slot layout would show as a bump at the same angle on every line. E.g.
#   python scripts/direction_errors.py                            # docs/figures/direction_errors.png and a table
import argparse
import csv

import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--table", default="docs/figures/dome/directions_to_75.csv")
p.add_argument("--types", nargs="*", default=["array_4x4", "array_6x6", "horn"])
p.add_argument("--nodes", type=int, default=100)
p.add_argument("--save", default="docs/figures/direction_errors.png")
args = p.parse_args()

COLORS = ["#1f6fd1", "#e4572e", "#1baf7a", "#eda100", "#7b4fc4", "#555555"]
NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array"}
rows = [r for r in csv.DictReader(open(args.table)) if r["method"] == "RBF" and r["calibrated"] == "1" and int(r["nodes"]) == args.nodes]
fig, axes = plt.subplots(1, len(args.types), figsize=(5.4 * len(args.types), 4.3), layout="constrained", squeeze=False)
for ax, t in zip(axes[0], args.types):
    mine = [r for r in rows if r["type"] == t]
    rings = sorted({float(r["steer_deg"]) for r in mine} - {0.0})  # the top is one direction, drawn as a level
    top = [float(r["lobe_mean"]) for r in mine if float(r["steer_deg"]) == 0]
    if top:
        ax.axhline(top[0], color="black", ls="--", lw=1.2, label="beam at the top")
    print(f"\n{NAME.get(t, t)}, {args.nodes} nodes, RMS error in the main lobe (dB): mean ± spread over the draws, per direction")
    for s, color in zip(rings, COLORS):
        sel = sorted((float(r["around_deg"]), float(r["lobe_mean"]), float(r["lobe_std"])) for r in mine if float(r["steer_deg"]) == s)
        ax.errorbar([a for a, _, _ in sel], [e for _, e, _ in sel], yerr=[d for _, _, d in sel], color=color, marker="o", ms=4, lw=1.8, capsize=2,
                    label=f"steered {s:.1f}° from the top")
        print(f"  steered {s:4.1f}:  " + "  ".join(f"{a:.5g}: {e:.1f} ± {d:.1f}" for a, e, d in sel))
    ax.set_title(NAME.get(t, t), fontsize=11); ax.set_xlabel("Beam direction around the dome (degrees)"); ax.set_ylabel("RMS error in the main lobe (dB)")
    ax.set_xlim(0, 360); ax.set_xticks(range(0, 361, 45)); ax.set_ylim(0, None); ax.grid(alpha=0.25)
fig.legend(*axes[0][0].get_legend_handles_labels(), loc="outside lower center", ncol=5, fontsize=9, frameon=False)
cases = rows[0]["cases"] if rows else "?"
fig.suptitle(f"Errors against the direction around the dome: {args.nodes} nodes on the dome's slots, RBF, calibrated (bars: spread over {cases} draws)", fontsize=13)
fig.savefig(args.save, dpi=130); print(f"\nwrote {args.save}")

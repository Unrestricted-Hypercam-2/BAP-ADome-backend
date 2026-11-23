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

from backend.advisor import TARGETS, reach

p = argparse.ArgumentParser()
p.add_argument("--types", nargs="*", default=["patch", "horn", "small_horn", "array_4x4"])
p.add_argument("--nodes", type=int, nargs="*", default=[20, 30, 40, 60, 80, 120])
p.add_argument("--focus", type=float, nargs="*", default=[0, 0.3, 0.6], help="fractions of the nodes clustered around the beam")
p.add_argument("--pos-deg", type=float, nargs="*", default=[0, 1, 2, 3, 5], help="RMS node position errors, degrees")
p.add_argument("--seeds", type=int, default=5)
p.add_argument("--positions", help="slot table CSV to place the nodes on, passed to the sampling study; default its own 200 positions")
p.add_argument("--out", type=Path, default=Path("docs/figures"))
args = p.parse_args()

NAME = {"patch": "Patch, 60° beam", "horn": "Horn, 30° beam", "small_horn": "Small horn, 41° beam", "array_4x4": "4 × 4 array, 26° beam",
        "array": "8 × 8 array, 14° beam"}
MEASURES = (("width", "Error of the beamwidth (%)"), ("point", "Error of the beam direction (degrees)"))  # what the two rows of each figure show
INK, COLORS = "#222222", ["#222222", "#2a78d6", "#e8590c", "#1baf7a", "#8e44ad"]


# One run of the sampling study with RBF only; the calibrated rows as {(type, nodes): row of floats}
def study(*extra):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--seeds", str(args.seeds), "--out", tmp,
               "--types", *args.types, "--nodes", *map(str, args.nodes), *map(str, extra), *(["--positions", args.positions] if args.positions else [])]
        subprocess.run(cmd, check=True, capture_output=True)
        rows = list(csv.DictReader(open(Path(tmp) / "rbf_sweep.csv")))
    return {(r["type"], int(r["nodes"])): {k: float(v) for k, v in r.items() if k not in ("type", "method")} for r in rows if r["calibrated"] == "1"}


# Write every curve of one experiment, so the figures can be checked against the numbers
def save(path, results, column):
    keys = ["width_mean", "width_std", "point_mean", "point_std", "point_rel_mean", "sll_mean", "sll_std"]  # sll is nan for a type without sidelobes
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow([column, "type", "nodes", *keys])
        for value, res in results.items():
            for (t, n), r in sorted(res.items()):
                w.writerow([value, t, n, *(f"{r[k]:.4f}" for k in keys)])


layout = {f: study("--focus", f) for f in args.focus}
position = {d: study("--pos-deg", d) for d in args.pos_deg}
args.nodes = sorted({n for (_, n) in layout[args.focus[0]]})  # a slot table may supply fewer counts than asked for
args.out.mkdir(parents=True, exist_ok=True)
save(args.out / "placement_layout.csv", layout, "fraction_around_beam")
save(args.out / "placement_position.csv", position, "position_error_deg")

# Figure 1: evenly spread against clustered around the beam; top row the beamwidth, bottom row the beam direction
label = lambda f: "All nodes evenly spread" if f == 0 else f"{f:.0%} of the nodes clustered around the beam"
fig, axes = plt.subplots(2, len(args.types), figsize=(3.6 * len(args.types), 6.2), layout="constrained", sharex=True, squeeze=False)
for col, t in enumerate(args.types):
    for row, (key, what) in enumerate(MEASURES):
        ax = axes[row, col]
        for f, c in zip(args.focus, COLORS):
            ax.plot(args.nodes, [layout[f][(t, n)][f"{key}_mean"] for n in args.nodes], "-o", color=c, ms=4, lw=1.8, label=label(f))
        ax.set_xscale("log"); ax.set_xticks(args.nodes); ax.set_xticklabels(args.nodes); ax.minorticks_off(); ax.grid(alpha=0.25); ax.set_ylim(0, None)
        if row == 0:
            ax.set_title(NAME.get(t, t), fontsize=10)
        if col == 0:
            ax.set_ylabel(what)
        if row == 1:
            ax.set_xlabel("Number of nodes")
fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=4, fontsize=9, frameon=False, title="RBF, with calibration", title_fontsize=9)
fig.suptitle("Evenly spread or clustered around the beam", fontsize=12)
fig.savefig(args.out / "placement_layout.png", dpi=130); plt.close(fig)

# Figure 2: the same two measures against the node position error, one column per number of nodes
counts = [n for n in (20, 40, 80) if n in args.nodes] or args.nodes[:3]
fig, axes = plt.subplots(2, len(counts), figsize=(4.2 * len(counts), 6.2), layout="constrained", sharex=True, sharey="row", squeeze=False)
for col, n in enumerate(counts):
    for row, (key, what) in enumerate(MEASURES):
        ax = axes[row, col]
        for t, c in zip(args.types, COLORS[1:] + COLORS[:1]):
            ax.plot(args.pos_deg, [position[d][(t, n)][f"{key}_mean"] for d in args.pos_deg], "-o", color=c, ms=4, lw=1.8, label=NAME.get(t, t))
        ax.grid(alpha=0.25); ax.set_ylim(0, None)
        if row == 0:
            ax.set_title(f"{n} nodes", fontsize=10)
        if col == 0:
            ax.set_ylabel(what)
        if row == 1:
            ax.set_xlabel("Node position error (degrees, RMS)")
fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=4, fontsize=9, frameon=False, title="RBF, with calibration", title_fontsize=9)
fig.suptitle("Effect of node position errors", fontsize=12)
fig.savefig(args.out / "placement_position.png", dpi=130); plt.close(fig)

# The tables the write-up quotes
print("Error of the beamwidth (%) / of the beam direction (degrees), by placement:")
for t in args.types:
    for n in counts:
        print(f"  {t:12} {n:4d} nodes: " + "   ".join(f"{label(f).split(' of')[0] if f else 'even'} {layout[f][(t, n)]['width_mean']:.0f} / {layout[f][(t, n)]['point_mean']:.1f}" for f in args.focus))
print("Error of the beamwidth (%) / of the beam direction (degrees), by node position error:")
for t in args.types:
    for n in counts:
        print(f"  {t:12} {n:4d} nodes: " + "   ".join(f"{d:g}°: {position[d][(t, n)]['width_mean']:.0f} / {position[d][(t, n)]['point_mean']:.1f}" for d in args.pos_deg))
# From how many nodes every target is met, per placement: the answer to "do smart locations save nodes"
tested = args.nodes
print(f"nodes needed for beamwidth within {TARGETS['width']:g} %, direction within {TARGETS['point']:g} % of the beamwidth and, for arrays, sidelobe level within "
      f"{TARGETS['sll']:g} dB, by placement (- = not reached with {tested[-1]} nodes):")
for t in args.types:
    line = f"  {t:12}"
    for f in args.focus:
        curves = {k: [layout[f][(t, n)][c] for n in tested] for k, c in (("width", "width_mean"), ("point", "point_rel_mean"), ("sll", "sll_mean"))}
        counts = [reach(tested, e, TARGETS[k]) for k, e in curves.items() if not all(v != v for v in e)]  # a single beam has no sidelobe curve
        line += f"   {label(f).split(' of')[0] if f else 'even'} {'-' if None in counts else max(counts)}"
    print(line)

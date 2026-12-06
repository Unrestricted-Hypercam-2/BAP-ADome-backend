# Step 12: what limits the accuracy, the sampling or the nodes? The same run with the nodes' errors switched off, then
# switched on in steps (ERRORS in step4_run.py), for the arrays the dome can measure (4x4, 6x6, 8x8).
#   python -m analysis.step12_error_budget
# Writes analysis/figures/errors.png, table_errors.md
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analysis.advisor import BEAMWIDTH, TARGET
from analysis.step10_rule import spacing

OUT = Path("analysis/figures")
SIZES = [4, 6, 8]
SETTING = {"none": ("no errors: the sampling alone", "k", "-"), "noise": ("noise 0.3 dB", "#56B4E9", "-"),
           "channel": ("and 0.5 dB between a node's channels", "#009E73", "-"), "standard": ("and 2 dB between nodes (the tables)", "#D55E00", "-"),
           "double": ("all errors doubled", "#CC79A7", "--")}  # the run also has "uncorrected"; it is left out here, the correction is not what this project studies
KEYS = {"width_pct": ("Beamwidth error (%)", "%"), "sidelobe_db": ("Sidelobe level error (dB)", "dB"), "peak_db": ("Peak level error (dB)", "dB")}


# Mean errors {(setting, size, nodes): {...}}: the standard setting from the main run, the others from their own
def means():
    cases = {}
    for name in ("cases.csv", "cases_errors.csv"):
        for r in csv.DictReader(open(f"analysis/data/{name}")):
            if r["scheme"] == "slots" and r["size"].isdigit() and int(r["size"]) in SIZES:
                width = np.nanmean([float(r["width_along_pct"]), float(r["width_across_pct"])])
                cases.setdefault((r.get("errors") or "standard", int(r["size"]), int(r["nodes"])), []).append([width, float(r["sidelobe_db"]), abs(float(r["peak_db"]))])
    return {k: dict(zip(KEYS, np.nanmean(v, axis=0))) for k, v in cases.items()}


# Number of nodes at which the error comes under its target and stays there, read between the tested numbers
def crossing(m, setting, size, key):
    nodes = sorted(n for e, s, n in m if e == setting and s == size)
    e = np.array([m[(setting, size, n)][key] for n in nodes])
    above = np.where(e > TARGET[key])[0]
    if not len(above):
        return None  # met at the fewest nodes tested: no crossing to read
    i = above[-1] + 1
    if i == len(nodes):
        return float("inf")
    x0, x1 = np.log(nodes[i - 1]), np.log(nodes[i])
    return float(np.exp(x0 + (x1 - x0) * (e[i - 1] - TARGET[key]) / (e[i - 1] - e[i])))


if __name__ == "__main__":
    m = means()
    nodes = sorted({n for _, _, n in m})

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.6), sharex=True)
    for col, size in enumerate(SIZES):
        for row, key in enumerate(("width_pct", "sidelobe_db")):
            ax = axes[row, col]
            for name, (label, colour, style) in SETTING.items():
                ax.plot(nodes, [m[(name, size, n)][key] for n in nodes], style, color=colour, marker="o", ms=3.5, lw=2.2 if name in ("none", "standard") else 1.2, label=label)
            ax.axhline(TARGET[key], color="0.4", ls=":", lw=1)
            ax.set_ylim(0, 3 * TARGET[key]); ax.set_xticks([60, 200, 400, 747])
            if row == 0:
                ax.set_title(f"{size}x{size} array")
            else:
                ax.set_xlabel("Number of nodes")
            if col == 0:
                ax.set_ylabel(KEYS[key][0])
    fig.legend(*axes[0, 0].get_legend_handles_labels(), frameon=False, fontsize=9, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("The sampling alone, and what the nodes' errors add", y=0.98)
    fig.savefig(OUT / "errors.png"); plt.close(fig)

    lines = ["| Antenna | Nodes | Measure | " + " | ".join(v[0] for v in SETTING.values()) + " |", "|---|---|---|" + "---|" * len(SETTING)]
    for size in SIZES:
        for n in (200, 400, 747):
            for key, (_, unit) in KEYS.items():
                lines.append(f"| {size}x{size} | {n} | {key.split('_')[0]} | " + " | ".join(f"{m[(name, size, n)][key]:.2f} {unit}" for name in SETTING) + " |")
    lines += ["", "Node spacing over beamwidth at which the target is met (none: met already at the fewest nodes tested; inf: not met with 747):", "",
              "| Antenna | Measure | " + " | ".join(v[0] for v in SETTING.values()) + " |", "|---|---|" + "---|" * len(SETTING)]
    for size in SIZES:
        for key in ("width_pct", "sidelobe_db"):
            cells = []
            for name in SETTING:
                n = crossing(m, name, size, key)
                cells.append("none" if n is None else "inf" if np.isinf(n) else f"{spacing(n) / BEAMWIDTH[size]:.2f} ({n:.0f} nodes)")
            lines.append(f"| {size}x{size} | {key.split('_')[0]} | " + " | ".join(cells) + " |")
    (OUT / "table_errors.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

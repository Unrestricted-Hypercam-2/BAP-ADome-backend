# Step 10: the table as a rule. For every square array, the number of nodes at which an error crosses its target,
# turned into the distance between neighbouring nodes and divided by the antenna's beamwidth. If that ratio is the
# same for every array, the number of nodes follows from the beamwidth alone.
#   python -m analysis.step10_rule
# Writes analysis/figures/table_rule.md and rule.png
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analysis.advisor import BEAMWIDTH, TARGET

OUT = Path("analysis/figures")
DOME_SR = 2 * np.pi * (1 - np.cos(np.radians(116.75)))  # the part of the sphere the dome covers, steradians
NYQUIST = 1 / (2 * 0.886)  # spacing / beamwidth at the sampling limit of a power pattern: spacing wavelength / (2 L), beamwidth 0.886 wavelength / L


# Distance in degrees between neighbours when n nodes are spread evenly over the dome: the side of one node's share
def spacing(n):
    return float(np.degrees(np.sqrt(DOME_SR / n)))


# Mean errors {(size, nodes): {...}}: the dome's slots up to 747 nodes, and the denser dome (Fibonacci) beyond
def means():
    cases = {}
    for name, scheme in (("cases.csv", "slots"), ("cases_denser.csv", "fibonacci")):
        for r in csv.DictReader(open(f"analysis/data/{name}")):
            if r["scheme"] == scheme:
                width = np.nanmean([float(r["width_along_pct"]), float(r["width_across_pct"])])
                cases.setdefault((int(r["size"]), int(r["nodes"])), []).append([width, float(r["sidelobe_db"]), abs(float(r["peak_db"]))])
    return {k: dict(zip(("width_pct", "sidelobe_db", "peak_db"), np.nanmean(v, axis=0))) for k, v in cases.items()}


# Number of nodes at which the error of `key` comes under its target and stays there, read between the tested numbers
# (a straight line in the logarithm of the number of nodes); None if it never does, the smallest number if it always is
def crossing(m, size, key):
    nodes = sorted(n for s, n in m if s == size)
    e = np.array([m[(size, n)][key] for n in nodes])
    above = np.where(e > TARGET[key])[0]
    if not len(above):
        return nodes[0]
    i = above[-1] + 1
    if i == len(nodes):
        return None
    x0, x1 = np.log(nodes[i - 1]), np.log(nodes[i])
    return float(np.exp(x0 + (x1 - x0) * (e[i - 1] - TARGET[key]) / (e[i - 1] - e[i])))


if __name__ == "__main__":
    m = means()
    sizes = sorted(BEAMWIDTH)
    lines = ["| Antenna | Beamwidth | Nodes for the beamwidth | Spacing | Spacing / beamwidth | Nodes for the sidelobe level | Spacing | Spacing / beamwidth |", "|---|---|---|---|---|---|---|---|"]
    ratio = {"width_pct": {}, "sidelobe_db": {}}
    for size in sizes:
        cells = []
        for key in ratio:
            n = crossing(m, size, key)
            least = n == min(k for s, k in m if s == size)  # met already at the fewest nodes tested: only an upper bound
            if n is None or least:
                cells += ["more than tested" if n is None else f"{n:.0f} or fewer", "", ""]
            else:
                ratio[key][size] = spacing(n) / BEAMWIDTH[size]
                cells += [f"{n:.0f}", f"{spacing(n):.1f}°", f"{ratio[key][size]:.2f}"]
        lines.append(f"| {size}x{size} | {BEAMWIDTH[size]:.1f}° | " + " | ".join(cells) + " |")
    rule = {k: (float(np.mean(list(v.values()))), float(np.std(list(v.values())))) for k, v in ratio.items()}
    lines += ["", f"Mean spacing / beamwidth: {rule['width_pct'][0]:.2f} (spread {rule['width_pct'][1]:.2f}) for the beamwidth, "
                  f"{rule['sidelobe_db'][0]:.2f} (spread {rule['sidelobe_db'][1]:.2f}) for the sidelobe level; the sampling limit of a power pattern is {NYQUIST:.2f}."]
    (OUT / "table_rule.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    b = np.linspace(0, 38, 2)
    for key, colour, label in (("width_pct", "#0072B2", "beamwidth within 10 %"), ("sidelobe_db", "#D55E00", "sidelobe level within 1.5 dB")):
        ax.plot([BEAMWIDTH[s] for s in ratio[key]], [ratio[key][s] * BEAMWIDTH[s] for s in ratio[key]], "o", color=colour, label=label)
        ax.plot(b, rule[key][0] * b, "-", color=colour, lw=1)
        ax.text(36.5, rule[key][0] * 36.5, f" {rule[key][0]:.2f} x beamwidth", color=colour, va="center", fontsize=9)
    ax.plot(b, NYQUIST * b, "k:", lw=1); ax.text(36.5, NYQUIST * 36.5, f" sampling limit, {NYQUIST:.2f} x", va="center", fontsize=9)
    ax.axhline(spacing(747), color="0.5", ls="--", lw=1); ax.text(46, spacing(747), "this dome, all 747 slots", va="bottom", ha="right", fontsize=9, color="0.3")
    ax.set_xlabel("Half-power beamwidth of the antenna (degrees)"); ax.set_ylabel("Largest distance between nodes (degrees)")
    ax.set_xlim(0, 47); ax.set_ylim(0, 28); ax.legend(frameon=False, fontsize=9, loc="upper left", title="Nodes needed for")
    ax.set_title("Node spacing needed against beamwidth", fontsize=11)
    fig.savefig(OUT / "rule.png"); plt.close(fig)

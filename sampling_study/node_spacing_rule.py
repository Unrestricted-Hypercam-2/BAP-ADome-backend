# The bands of errors_vs_number_of_nodes.py as a rule. For every antenna and measure: the number of nodes from which the error
# stays within its target, as the node spacing sqrt(solid angle of the coverage / nodes) divided by the antenna's
# half-power beamwidth. Read twice: for the mean over all cases, and for nine in ten cells (one beam direction in one
# turn of the antenna), which is what a user can count on.
#   python -m sampling_study.node_spacing_rule       # writes sampling_study/results/node_spacing_rule.md
import csv
from pathlib import Path

import numpy as np

from sampling_study.advisor import BEAMWIDTH

OUT = Path("sampling_study/results")
MEASURES = {"cut_width_pct": ("Beamwidth within 10 %", 10), "peak_db": ("Peak level within 0.5 dB", 0.5), "power_db": ("Radiated power within 0.5 dB", 0.5),
            "first_db": ("First sidelobe level within 1.5 dB", 1.5)}


# Fewest nodes from which `errors` stays at or below `target`, read between two tested numbers on log scales. None when
# the target is met already at the fewest nodes tested, or not met at the most
def crossing(nodes, errors, target):
    nodes, errors = np.asarray(nodes, float), np.asarray(errors, float)
    i = next((k for k in range(len(nodes)) if (errors[k:] <= target).all()), None)
    if not i:
        return None
    f = (np.log(target) - np.log(errors[i - 1])) / (np.log(errors[i]) - np.log(errors[i - 1]))
    return float(np.exp(np.log(nodes[i - 1]) + f * (np.log(nodes[i]) - np.log(nodes[i - 1]))))


# Distance between neighbouring nodes in degrees when n nodes are spread evenly within `within` degrees of the top
def spacing_deg(n, within):
    return float(np.degrees(np.sqrt(2 * np.pi * (1 - np.cos(np.radians(within))) / n)))


if __name__ == "__main__":
    rows = [r for r in csv.DictReader(open(OUT / "errors_vs_number_of_nodes.csv")) if r["within"] == "90.0" and r["errors"] == "standard" and r["size"].isdigit()]
    sizes = sorted({int(r["size"]) for r in rows})
    lines = ["Node spacing over half-power beamwidth at which the error comes within its target and stays there (nodes within 90 degrees of the top, "
             "the assumed node errors, 9 beam directions, 16 turns of the antenna, 8 draws). In brackets the number of nodes. "
             "A dash: met with the fewest nodes tested (36). 'no': not met with all 802 slots.", ""]
    for stat, what in (("mean", "Mean over all cases"), ("high", "Nine in ten cells (one beam direction in one turn of the antenna)")):
        lines += [f"**{what}**", "", "| Measure | " + " | ".join(f"{z}x{z}" for z in sizes) + " | Mean | Lowest | Highest |", "|---|" + "---|" * (len(sizes) + 3)]
        for key, (name, target) in MEASURES.items():
            cells, ratios = [], []
            for z in sizes:
                mine = sorted((int(r["nodes"]), float(r[f"{key}_{stat}"])) for r in rows if int(r["size"]) == z)
                n = crossing([m[0] for m in mine], [m[1] for m in mine], target)
                if n is None:
                    cells.append("-" if mine[0][1] <= target else "no")
                else:
                    ratios.append(spacing_deg(n, 90) / BEAMWIDTH[z]); cells.append(f"{ratios[-1]:.2f} ({n:.0f})")
            lines.append(f"| {name} | " + " | ".join(cells) + f" | {np.mean(ratios):.2f} | {min(ratios):.2f} | {max(ratios):.2f} |")
        lines.append("")
    (OUT / "node_spacing_rule.md").write_text("\n".join(lines)); print("\n".join(lines))

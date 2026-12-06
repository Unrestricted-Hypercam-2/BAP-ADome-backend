# Step 7: does the number of nodes depend on the beamwidth only? The square arrays of step 4 next to four other
# antennas (step 3b): a 4 x 8 array, a tapered 8 x 8 array, a horn and a patch.
#   python -m analysis.step7_antennas
# Writes analysis/figures/table_antennas.md
import csv
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from analysis.measures import cut_beamwidth, cut_sidelobe_level, main_lobe
from analysis.step5_figures import TARGET

OUT = Path("analysis/figures")
ANGLE = np.arange(-90, 90.25, 0.25)
LABEL = {"3": "3x3 array", "4": "4x4 array", "5": "5x5 array", "6": "6x6 array", "7": "7x7 array", "8": "8x8 array", "10": "10x10 array", "12": "12x12 array", "rect4x8": "4x8 array",
         "taylor8x8_20": "8x8 array, tapered to -20 dB", "taylor8x8": "8x8 array, tapered to -25 dB", "taylor8x8_30": "8x8 array, tapered to -30 dB",
         "horn": "horn", "patch": "patch"}
SIDELOBE_FLOOR = -30  # dB below the peak: a sidelobe lower than this is not judged


# Mean errors per antenna and number of nodes, from the cases of the dome's own slots
def means():
    cases = {}
    for name in ("cases.csv", "cases_antennas.csv"):
        for r in csv.DictReader(open(f"analysis/data/{name}")):
            key = (r["size"].split(".")[0], int(float(r["nodes"])))
            width = np.nanmean([float(r["width_along_pct"]), float(r["width_across_pct"])])
            cases.setdefault(key, []).append([width, float(r["sidelobe_db"]), abs(float(r["peak_db"]))])
    with np.errstate(invalid="ignore"), __import__("warnings").catch_warnings():
        __import__("warnings").simplefilter("ignore")
        return {k: dict(zip(("width_pct", "sidelobe_db", "peak_db"), np.nanmean(v, axis=0))) for k, v in cases.items()}


# The true beam at the top of the dome: its two half-power widths and its sidelobe level (nan without sidelobes)
def true_beam(name):
    cuts = loadmat("analysis/data/true_patterns.mat")[f"cuts_{name}"][0]
    with __import__("warnings").catch_warnings():
        __import__("warnings").simplefilter("ignore")
        return sorted(cut_beamwidth(ANGLE, c) for c in cuts), float(np.nanmax([cut_sidelobe_level(ANGLE, c, main_lobe(ANGLE, c)) for c in cuts]))


# Fewest nodes that meet the targets `keys` (None if 747 are too few), and whether a larger number misses them again
def needed(m, name, keys):
    nodes = sorted(n for a, n in m if a == name)
    ok = [all(m[(name, n)][k] <= TARGET[k] for k in keys) for n in nodes]
    return (nodes[ok.index(True)], not all(ok[ok.index(True):])) if any(ok) else (None, False)


if __name__ == "__main__":
    m = means()
    say = lambda need: (str(need[0]) + (" *" if need[1] else "")) if need[0] else "more than 747"
    lines = ["| Antenna | Half-power beamwidth | Sidelobe level | Nodes for the beamwidth | for the peak level | for the sidelobe level | for all |", "|---|---|---|---|---|---|---|"]
    for name in LABEL:
        if not any(a == name for a, _ in m):
            continue
        widths, sidelobe = true_beam(name)
        judged = [k for k in TARGET if k != "sidelobe_db" or sidelobe > SIDELOBE_FLOOR]  # also False when there is no sidelobe (nan)
        every = needed(m, name, judged)
        lines.append(f"| {LABEL[name]} | {widths[0]:.1f}° x {widths[1]:.1f}° | {f'{sidelobe:.1f} dB' if sidelobe > SIDELOBE_FLOOR else 'none above -30 dB'} | "
                     f"{say(needed(m, name, ['width_pct']))} | {say(needed(m, name, ['peak_db']))} | "
                     f"{say(needed(m, name, ['sidelobe_db'])) if 'sidelobe_db' in judged else 'not judged'} | {say(every)} |")
    lines += ["", "\\* a larger number of nodes misses the target again, see the README"]
    (OUT / "table_antennas.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

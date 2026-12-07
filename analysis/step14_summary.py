# Step 14: the summary an antenna engineer reads: for every array and number of nodes, the error of each measure as
# the mean over all beam directions and as the mean of the worst beam direction, with the targets it is held against.
#   python -m analysis.step14_summary      # writes analysis/figures/table_summary.md and table_summary.csv
import csv
from pathlib import Path

import numpy as np

from analysis.advisor import BEAMWIDTH
from analysis.step5_figures import DIRECTION_TARGET, OUT, TARGET, load

FILES = ["analysis/data/cases.csv", "analysis/data/cases_36_150.csv", "analysis/data/cases_finer.csv"]  # the main run and the numbers of nodes added later
KEYS = {"width_pct": ("Beamwidth error (%)", TARGET["width_pct"], "{:.0f}"), "sidelobe_db": ("Sidelobe level error (dB)", TARGET["sidelobe_db"], "{:.1f}"),
        "peak_db": ("Peak error (dB)", TARGET["peak_db"], "{:.2f}"), "direction_pct": ("Beam direction error (% of the beamwidth)", DIRECTION_TARGET, "{:.0f}")}


# Per (array size, number of nodes) and per measure: (mean over all cases, mean of the beam direction that is worst)
def summary(c, keys=tuple(KEYS)):
    out = {}
    for size, n in sorted({(int(s), int(k)) for s, k in zip(c["size"], c["nodes"])}):
        here = (c["size"] == size) & (c["nodes"] == n)
        beams = sorted({(int(t), int(p)) for t, p in zip(c["theta0"][here], c["phi0"][here])})
        out[(size, n)] = {k: (float(np.nanmean(c[k][here])),
                              max(float(np.nanmean(c[k][here & (c["theta0"] == t) & (c["phi0"] == p)])) for t, p in beams)) for k in keys}
    return out


if __name__ == "__main__":
    parts = [load(f) for f in FILES if Path(f).exists()]
    s = summary({k: np.concatenate([p[k] for p in parts]) for k in parts[0]})
    sizes, nodes = sorted({z for z, _ in s}), sorted({n for _, n in s})
    lines = []
    for key, (name, target, fmt) in KEYS.items():
        lines += [f"**{name}, target {target:g}: mean over the 7 beam directions / worst beam direction. Bold: within the target for both.**", "",
                  "| Array | Beamwidth | " + " | ".join(f"{n} nodes" for n in nodes) + " |", "|---|---|" + "---|" * len(nodes)]
        for z in sizes:
            cells = [(f"**{fmt}** / **{fmt}**" if s[(z, n)][key][1] <= target else f"{fmt} / {fmt}").format(*s[(z, n)][key]) if (z, n) in s else "" for n in nodes]
            lines.append(f"| {z}x{z} | {BEAMWIDTH[z]:.1f}° | " + " | ".join(cells) + " |")
        lines.append("")
    (OUT / "table_summary.md").write_text("\n".join(lines))
    with open(OUT / "table_summary.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["size", "nodes", *(f"{k}_{what}" for k in KEYS for what in ("mean", "worst"))])
        w.writerows([z, n, *(f"{v:.3f}" for k in KEYS for v in s[(z, n)][k])] for z, n in sorted(s))
    print("\n".join(lines))

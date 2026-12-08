# Step 17: every error against the number of nodes, as the mean over all cases and as the spread over the turns of the
# antenna. How the antenna is turned in the dome is not given, and it changes the error more than the nodes' noise
# does, so the result is a band and not one number. A case in which a measure could not be read (no -3 dB point on a
# cut) counts as failed and its share is reported.
#   python -m analysis.step17_bands      # writes analysis/figures/table_bands.csv and bands.png
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

OUT = Path("analysis/figures")
FILES = ["analysis/data/cases_w90_even.csv", "analysis/data/cases_w90_odd.csv", "analysis/data/cases_w90_none.csv", "analysis/data/cases_w90_errors.csv",
         "analysis/data/cases_w60.csv", "analysis/data/cases_all.csv"]
# measure: (columns it is the mean of, whether the sign is dropped, unit, our own target or none)
KEYS = {"width_pct": (("width_along_pct", "width_across_pct"), False, "%", 10), "sidelobe_db": (("sidelobe_db",), False, "dB", 1.5),
        "peak_db": (("peak_db",), True, "dB", 0.5), "power_db": (("power_db",), True, "dB", None), "rmse_pct": (("rmse_pct",), False, "%", None),
        "rmse60_pct": (("rmse60_pct",), False, "%", None), "power60_db": (("power60_db",), True, "dB", None), "direction_deg": (("direction_deg",), False, "deg", None)}


# Per (antenna, nodes, coverage angle, error setting): mean over the cases that could be read, the 10 %, 50 % and 90 %
# points of the turns' own means, and the share of cases that could not be read
def bands(rows, key):
    columns, unsigned = KEYS[key][:2]
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        v = np.array([float(r[c]) for c in columns])
        groups[(r["size"], int(r["nodes"]), float(r["within"]), r["errors"])][r["turn"]].append(float("nan") if np.isnan(v).any() else float(np.abs(v).mean() if unsigned else v.mean()))
    out = {}
    for combo, turns in groups.items():
        every = np.array([v for t in turns.values() for v in t]); per_turn = [np.nanmean(t) for t in turns.values() if not np.isnan(t).all()]
        low, median, high = np.percentile(per_turn, [10, 50, 90]) if per_turn else (float("nan"),) * 3
        out[combo] = {"mean": float(np.nanmean(every)) if per_turn else float("nan"), "low": float(low), "median": float(median), "high": float(high),
                      "failed": float(np.isnan(every).mean()), "turns": len(turns), "cases": len(every)}
    return out


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [r for f in FILES if Path(f).exists() for r in csv.DictReader(open(f))]
    table = {k: bands(rows, k) for k in KEYS}
    with open(OUT / "table_bands.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["size", "nodes", "within", "errors", "turns", "cases", *(f"{k}_{s}" for k in KEYS for s in ("mean", "low", "median", "high", "failed"))])
        for combo in sorted(table["width_pct"], key=lambda c: (c[3], c[2], c[0].zfill(12), c[1])):
            first = table["width_pct"][combo]
            w.writerow([*combo, first["turns"], first["cases"], *(f"{table[k][combo][s]:.4g}" for k in KEYS for s in ("mean", "low", "median", "high", "failed"))])
    # the figure: five square arrays, nodes within 90 degrees, the errors of the tables
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})
    colour = {"4": "#0072B2", "6": "#E69F00", "8": "#009E73", "10": "#CC79A7", "12": "#D55E00"}  # Okabe-Ito
    panels = ["width_pct", "sidelobe_db", "peak_db", "power_db"]
    fig, axes = plt.subplots(1, len(panels), figsize=(4.2 * len(panels), 3.8))
    for ax, key, tag in zip(axes, panels, "abcd"):
        for size, col in colour.items():
            pts = sorted((n, b) for (s, n, within, e), b in table[key].items() if s == size and within == 90 and e == "standard")
            if pts:
                n = [p[0] for p in pts]
                ax.fill_between(n, [p[1]["low"] for p in pts], [p[1]["high"] for p in pts], color=col, alpha=0.2, linewidth=0)
                ax.plot(n, [p[1]["mean"] for p in pts], "-o", color=col, markersize=3, label=f"{size}x{size}")
        if KEYS[key][3]:
            ax.axhline(KEYS[key][3], color="k", linestyle=":", linewidth=1)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([36, 100, 200, 400, 802]); ax.set_xticklabels(["36", "100", "200", "400", "802"])
        ax.set_xlabel("Number of nodes"); ax.set_ylabel(f"({tag}) {key.split('_')[0].capitalize()} error ({KEYS[key][2]})")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.08))
    fig.savefig(OUT / "bands.png"); print("wrote", OUT / "table_bands.csv", "and", OUT / "bands.png")

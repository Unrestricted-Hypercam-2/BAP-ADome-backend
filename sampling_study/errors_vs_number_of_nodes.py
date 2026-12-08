# Every error against the number of nodes, as the mean over all cases and as the spread over the turns of the
# antenna. How the antenna is turned in the dome is not given, and it changes the error more than the nodes' noise
# does, so the result is a band and not one number. A case in which a measure could not be read (no -3 dB point on a
# cut) counts as failed and its share is reported.
#   python -m sampling_study.errors_vs_number_of_nodes      # writes sampling_study/results/errors_vs_number_of_nodes.csv and bands.png
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

OUT = Path("sampling_study/results")
FILES = ["sampling_study/data/cases_w90_even.csv", "sampling_study/data/cases_w90_odd.csv", "sampling_study/data/cases_w90_none.csv", "sampling_study/data/cases_w90_errors.csv",
         "sampling_study/data/cases_w60.csv", "sampling_study/data/cases_all.csv"]
# measure: (columns it is the mean of, whether the sign is dropped, unit, our own target or none)
KEYS = {"width_pct": (("width_along_pct", "width_across_pct"), False, "%", 10),  # the sidelobe figure of the cases files is not used any more, see beamwidth_and_sidelobes_per_case.py
        "peak_db": (("peak_db",), True, "dB", 0.5), "power_db": (("power_db",), True, "dB", None), "rmse_pct": (("rmse_pct",), False, "%", None),
        "rmse60_pct": (("rmse60_pct",), False, "%", None), "power60_db": (("power60_db",), True, "dB", None), "direction_deg": (("direction_deg",), False, "deg", None)}
# the same for the rows of beamwidth_and_sidelobes_per_case.py (one per cut): the highest sidelobe found by the peak search against the true one, the
# reconstruction's level where the true sidelobe is against the true level, and the level of its first null
# cut_width_pct: the beamwidth error per cut, where the true beam has a -3 dB point on that cut at all
NOT_JUDGED_DB = -30.0  # a true sidelobe lower than this is not judged; the first dome was designed for sidelobes down to 30 dB
# first_db: the first sidelobe on either side of the beam, matched by its place (failed: not resolved). lobe_db: the
# highest sidelobe anywhere on the cut, which may be another lobe than the true highest one
CUT_KEYS = {"cut_width_pct": (("cut_width_pct",), False, "%", 10), "first_db": (("first_db",), True, "dB", 1.5), "first_signed_db": (("first_db",), False, "dB", None),
            "lobe_db": (("lobe_db",), True, "dB", 1.5), "lobe_signed_db": (("lobe_db",), False, "dB", None), "null_db": (("null_db",), False, "dB", None)}
KEYS_ALL = {**KEYS, **CUT_KEYS}


# Per (antenna, nodes, coverage angle, error setting): mean over the cases that could be read, the 10 %, 50 % and 90 %
# points over the cells (one beam direction in one turn of the antenna, each cell its own mean over the draws): what
# one beam in one orientation gives. And the share of cases that could not be read
def bands(rows, key):
    columns, unsigned = KEYS_ALL[key][:2]
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if any(r[c] is None for c in columns):  # not judged for this row
            continue
        v = np.array([float(r[c]) for c in columns])
        groups[(r["size"], int(r["nodes"]), float(r["within"]), r["errors"])][(r.get("theta0"), r.get("phi0"), r["turn"])].append(float("nan") if np.isnan(v).any() else float(np.abs(v).mean() if unsigned else v.mean()))
    out = {}
    for combo, turns in groups.items():
        every = np.array([v for t in turns.values() for v in t]); per_turn = [np.nanmean(t) for t in turns.values() if not np.isnan(t).all()]
        low, median, high = np.percentile(per_turn, [10, 50, 90]) if per_turn else (float("nan"),) * 3
        out[combo] = {"mean": float(np.nanmean(every)) if per_turn else float("nan"), "low": float(low), "median": float(median), "high": float(high),
                      "failed": float(np.isnan(every).mean()), "turns": len({k[2] for k in turns}), "cases": len(every)}
    return out


# The rows of beamwidth_and_sidelobes_per_case.py with the errors of each cut. A cut whose true pattern shows no sidelobe is left out
def cut_errors(rows):
    out = []
    for r in rows:
        true, wide = float(r["true_sidelobe_db"]), float(r.get("true_width", "nan"))
        judged = not np.isnan(true) and true >= NOT_JUDGED_DB
        if judged or not np.isnan(wide):
            out.append({**r, "lobe_db": float(r["sidelobe_db"]) - true if judged else None, "null_db": r["null_db"] if judged else None, "first_db": None,
                        "cut_width_pct": None if np.isnan(wide) else 100 * abs(float(r["width"]) / wide - 1)})
        for side in "ab":  # one more row per first sidelobe of the true pattern that is judged
            first = float(r.get(f"true_first_{side}", "nan"))
            if first >= NOT_JUDGED_DB:
                out.append({**r, "first_db": float(r[f"first_{side}"]) - first, "lobe_db": None, "null_db": None, "cut_width_pct": None})
    return out


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [r for f in FILES if Path(f).exists() for r in csv.DictReader(open(f))]
    table = {k: bands(rows, k) for k in KEYS}
    cuts = cut_errors(csv.DictReader(open("sampling_study/data/cuts.csv"))) if Path("sampling_study/data/cuts.csv").exists() else []
    table.update({k: bands(cuts, k) for k in CUT_KEYS if cuts})
    KEYS = {k: KEYS_ALL[k] for k in table}
    with open(OUT / "errors_vs_number_of_nodes.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["size", "nodes", "within", "errors", "turns", "cases", *(f"{k}_{s}" for k in KEYS for s in ("mean", "low", "median", "high", "failed"))])
        for combo in sorted(table["width_pct"], key=lambda c: (c[3], c[2], c[0].zfill(12), c[1])):
            first = table["width_pct"][combo]
            blank = {"mean": float("nan"), "low": float("nan"), "median": float("nan"), "high": float("nan"), "failed": float("nan")}  # e.g. the patch has no sidelobe to judge
            w.writerow([*combo, first["turns"], first["cases"], *(f"{table[k].get(combo, blank)[s]:.4g}" for k in KEYS for s in ("mean", "low", "median", "high", "failed"))])
    # the figure: five square arrays, nodes within 90 degrees, the errors of the tables
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})
    LABEL = {"cut_width_pct": "Beamwidth", "first_db": "First sidelobe level", "peak_db": "Peak level", "power_db": "Radiated power"}
    colour = {"4": "#0072B2", "6": "#E69F00", "8": "#009E73", "10": "#CC79A7", "12": "#D55E00"}  # Okabe-Ito
    panels = ["cut_width_pct", "first_db", "peak_db", "power_db"]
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
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([36, 100, 200, 400, 802]); ax.set_xticklabels(["36", "100", "200", "400", "802"]); ax.minorticks_off(); ax.set_xticks([36, 100, 200, 400, 802])
        ax.set_xlabel("Number of nodes"); ax.set_ylabel(f"({tag}) {LABEL[key]} error ({KEYS[key][2]})")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.08))
    fig.savefig(OUT / "bands.png"); print("wrote", OUT / "errors_vs_number_of_nodes.csv", "and", OUT / "bands.png")

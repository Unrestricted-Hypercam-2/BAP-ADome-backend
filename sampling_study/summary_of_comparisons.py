# The comparisons on the final layout, all read with the measures of beamwidth_and_sidelobes_per_case.py and errors_vs_number_of_nodes.py: the three interpolation
# methods, the slots of the panels against free placements, the previous dome against the new one, the beam directions
# apart, the coverage angle of 60 degrees against 90, and the other antennas. One row per variant, antenna and number
# of nodes in sampling_study/results/summary_of_comparisons.csv. A set whose files are not there yet is left out.
#   python -m sampling_study.beamwidth_and_sidelobes_per_case sampling_study/data/cuts_fibonacci sampling_study/data/cuts_fibonacci.csv   # once per kept folder of cuts
#   python -m sampling_study.summary_of_comparisons
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from sampling_study.errors_vs_number_of_nodes import cut_errors

DATA, OUT = Path("sampling_study/data"), Path("sampling_study/results")
MEASURES = ["width_pct", "width_failed", "first_db", "unresolved", "peak_db", "rmse_pct", "rmse60_pct", "power_db", "power60_db"]


# Mean errors per group of cases (by default one antenna and one number of nodes). cases: rows of simulate_measurements.py, cuts: rows of
# beamwidth_and_sidelobes_per_case.py. The beamwidth error per cut and the error of each first sidelobe that is judged; a beamwidth that cannot be
# read and a first sidelobe that is not resolved are counted as shares (width_failed, unresolved) and left out of the means
def summary(cases, cuts, by=("size", "nodes")):
    groups = defaultdict(lambda: defaultdict(list))
    for r in cases:
        g = groups[tuple(r[k] for k in by)]
        g["peak_db"].append(abs(float(r["peak_db"])))
        for k in ("rmse_pct", "rmse60_pct", "power_db", "power60_db"):  # the two powers keep their sign
            if r.get(k) not in (None, ""):
                g[k].append(float(r[k]))
    for r in cut_errors(cuts):
        g = groups[tuple(r[k] for k in by)]
        if r["cut_width_pct"] is not None:
            g["width"].append(r["cut_width_pct"])
        if r["first_db"] is not None:
            g["first"].append(abs(r["first_db"]))
    mean = lambda v: float(np.nanmean(v)) if len(v) and not np.isnan(v).all() else float("nan")
    share = lambda v: float(np.isnan(v).mean()) if len(v) else float("nan")
    return {k: {"width_pct": mean(g["width"]), "width_failed": share(g["width"]), "first_db": mean(g["first"]), "unresolved": share(g["first"]), "cases": len(g["peak_db"]),
                **{m: mean(g[m]) for m in ("peak_db", "rmse_pct", "rmse60_pct", "power_db", "power60_db")}} for k, g in groups.items()}


def read(name, keep=lambda r: True):
    path = DATA / name
    return [r for r in csv.DictReader(open(path)) if keep(r)] if path.exists() else []


if __name__ == "__main__":
    standard = lambda r: r["errors"] == "standard" and float(r["within"]) == 90
    even = lambda r: standard(r) and float(r["turn"]) % 4.5 == 0  # every second turn of the antenna, as the comparisons were run
    main_cases, main_cuts = read("cases_w90_even.csv") + read("cases_w90_odd.csv"), read("cuts.csv", standard)
    rows = []

    def add(kind, variant, cases, cuts, by=("size", "nodes")):
        for key, s in summary(cases, cuts, by).items():
            rows.append([kind, variant if len(key) == 2 else f"{variant}{'_'.join(key[2:])}", key[0], key[1], s["cases"], *(f"{s[m]:.4g}" for m in MEASURES)])

    for name in ("rbf", "cubic", "harmonics", "harmonics_high"):
        add("methods", name, read("cases_final_methods.csv", lambda r: r["scheme"] == name), read(f"cuts_{name}.csv"))
    add("methods", "harmonics_power", read("cases_final_methods_harmonics_power.csv"), read("cuts_harmonics_power.csv"))
    add("antennas", "floor35", read("cases_final_floor35.csv"), read("cuts_floor35.csv"))  # a detector that reads nothing lower than 35 dB below the peak
    pick = lambda sizes, nodes: lambda r: even(r) and r["size"] in sizes and r["nodes"] in nodes
    add("placements", "slots", [r for r in main_cases if pick(("6", "8", "10"), ("100", "200", "400", "802"))(r)], [r for r in main_cuts if pick(("6", "8", "10"), ("100", "200", "400", "802"))(r)])
    for name in ("fibonacci", "spiral", "igloo"):
        add("placements", name, read(f"cases_final_{name}.csv"), read(f"cuts_{name}.csv"))
    near = lambda r: float(r["theta0"]) <= 30  # the beams within the reach of the previous dome's nodes (64 degrees), and those run for both coverage angles
    add("domes", "new", [r for r in main_cases if near(r) and pick(("3", "4", "5", "6"), ("36", "200"))(r)], [r for r in main_cuts if near(r) and pick(("3", "4", "5", "6"), ("36", "200"))(r)])
    for name in ("old", "newtop"):
        add("domes", name, read(f"cases_final_{name}.csv", near), read(f"cuts_{name}.csv", near))
    few = lambda r: r["nodes"] in ("400", "802")
    add("steering", "", [r for r in main_cases if few(r)], [r for r in main_cuts if few(r)], by=("size", "nodes", "theta0", "phi0"))
    add("coverage", "90", [r for r in main_cases if near(r) and even(r)], [])
    add("coverage", "60", read("cases_w60.csv", near), [])
    add("coverage", "all", read("cases_all.csv", near), [])
    add("antennas", "", main_cases, main_cuts)
    for name in ("double",):  # error settings that were run apart from the main ones
        add("errors", name, read(f"cases_final_{name}.csv"), read(f"cuts_{name}.csv"))
    with open(OUT / "summary_of_comparisons.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["kind", "variant", "size", "nodes", "cases", *MEASURES]); w.writerows(rows)
    print(f"wrote {OUT / 'summary_of_comparisons.csv'}: {len(rows)} rows of {sorted({r[0] for r in rows})}")

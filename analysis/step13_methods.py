# Step 13: three interpolation methods on the same node readings, scored with the same measures: our RBF, the previous
# dome's cubic interpolation on triangles, and a fit of spherical harmonics. (backend/interpolation has two more, a
# Slepian fit and a fitted beam shape with RBF on the rest; they are left out here.)
#   python -m analysis.step13_methods          # about 15 minutes; writes analysis/data/methods.csv
#   python -m analysis.step13_methods table    # analysis/figures/table_methods.md
import csv
import sys
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from analysis.step4_run import errors, node_values, setting, split
from backend.interpolation import cubic_old, rbf, sh_fit

SIZES, NODES, DRAWS = [4, 6, 8], [100, 200, 400, 747], 3
KEYS = ["rmse_pct", "width_pct", "sidelobe_db", "peak_db"]
NAMES = {"rbf": "RBF (ours)", "cubic": "Cubic on triangles (previous dome)", "harmonics": "Spherical harmonics fit"}


# The methods for n nodes: the harmonic fit takes as many shapes as n readings can fix, (L + 1)^2 / 2 <= n, at most
# degree 12, in its best setting of the earlier study (root of the amplitude, penalty 0.01)
def methods(n):
    L = min(12, int(np.sqrt(2 * n)) - 1)
    return {"rbf": rbf, "cubic": cubic_old, "harmonics": partial(sh_fit, L=L, domain="root_amplitude", reg=1e-2)}


def cases(job):
    size, n = job
    pts, rows = loadmat("analysis/data/points.mat"), []
    for d, (theta0, phi0) in enumerate(pts["directions"]):
        for t, turn in enumerate(pts["turns"].ravel()):
            s = setting(size, n, d, t)
            for draw in range(DRAWS):
                theta, phi, values = (np.array(a) for a in node_values(s, draw + 10000 * t))
                for name, f in methods(n).items():
                    rmse, along, across, sidelobe, peak, _ = errors(s, *split(s, np.ravel(f(theta, phi, values, s["q_theta"], s["q_phi"]))))
                    rows.append([name, size, n, int(theta0), int(phi0), turn, draw, rmse, float(np.nanmean([along, across])), sidelobe, abs(peak)])
    return rows


if __name__ == "__main__":
    if sys.argv[1:] != ["table"]:
        with Pool() as pool, open("analysis/data/methods.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["method", "size", "nodes", "theta0", "phi0", "turn", "draw", *KEYS])
            jobs = [(s, n) for n in sorted(NODES, reverse=True) for s in SIZES]
            for done, rows in enumerate(pool.imap_unordered(cases, jobs), start=1):
                w.writerows(rows); f.flush(); print(f"{done}/{len(jobs)}: {rows[0][1]}x{rows[0][1]}, {rows[0][2]} nodes", flush=True)
    rows = list(csv.DictReader(open("analysis/data/methods.csv")))
    mean = lambda m, s, n, k: float(np.nanmean([float(r[k]) for r in rows if r["method"] == m and int(r["size"]) == s and int(r["nodes"]) == n]))
    lines = ["| Antenna | Nodes | Measure | " + " | ".join(NAMES.values()) + " |", "|---|---|---|" + "---|" * len(NAMES)]
    for s in SIZES:
        for n in NODES:
            for k, unit in (("width_pct", "%"), ("sidelobe_db", "dB"), ("peak_db", "dB"), ("rmse_pct", "%")):
                lines.append(f"| {s}x{s} | {n} | {k.split('_')[0]} | " + " | ".join(f"{mean(m, s, n, k):.2f} {unit}" for m in NAMES) + " |")
    Path("analysis/figures/table_methods.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

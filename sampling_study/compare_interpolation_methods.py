# Three interpolation methods on the same node readings, scored with the same measures: our RBF, the previous
# dome's cubic interpolation on triangles, and a fit of spherical harmonics. (backend/interpolation has two more, a
# Slepian fit and a fitted beam shape with RBF on the rest; they are left out here.)
# Nodes within 90 degrees of the top on the final layout, every second turn of the antenna. The cuts of every case are
# kept per method (sampling_study/data/cuts_<method>), so that beamwidth_and_sidelobes_per_case.py reads the same measures from them as for the main run.
#   python -m sampling_study.compare_interpolation_methods          # writes sampling_study/data/cases_final_methods.csv; the tables are made by summary_of_comparisons.py
#   python -m sampling_study.compare_interpolation_methods harmonics_power    # only the methods named, into cases_final_methods_harmonics_power.csv
import csv
import sys
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from sampling_study.simulate_measurements import errors, node_values, setting, split
from backend.interpolation import cubic_old, rbf, sh_fit

SIZES, NODES, DRAWS, WITHIN = [4, 6, 8], [100, 200, 400, 802], 2, 90
COLUMNS = ["scheme", "size", "nodes", "theta0", "phi0", "turn", "draw", "rmse_pct", "width_along_pct", "width_across_pct", "peak_db", "errors", "within"]  # the method stands in the column of the scheme
NAMES = {"rbf": "RBF (ours)", "cubic": "Cubic on triangles (previous dome)", "harmonics": "Spherical harmonics fit, degree 12 at most", "harmonics_high": "Spherical harmonics fit, as many shapes as nodes",
         "harmonics_power": "Spherical harmonics fit of the power, as many shapes as nodes"}
ONLY = [a for a in sys.argv[1:] if a in NAMES] or list(NAMES)[:4]  # the fit of the power was added after the first run


# The methods for n nodes. The harmonic fit twice: in its best setting of the earlier study (degree 12 at most, root of
# the amplitude, penalty 0.01, a ring of low readings at the antenna's plane), and with the degree that gives as many
# shapes as there are nodes, (L + 1)^2 <= n, without the ring, which the nodes down to that plane make unnecessary
def methods(n):
    L = min(12, int(np.sqrt(2 * n)) - 1)
    return {"rbf": rbf, "cubic": cubic_old, "harmonics": partial(sh_fit, L=L, domain="root_amplitude", reg=1e-2),
            "harmonics_high": partial(sh_fit, L=int(np.sqrt(n)) - 1, domain="root_amplitude", reg=1e-2, pad_db=None),
            # the power is band-limited, its root is not: the same degree on the power itself, penalty 0.001
            "harmonics_power": partial(sh_fit, L=int(np.sqrt(n)) - 1, domain="power", reg=1e-3, pad_db=None)}


def cases(job):
    size, n = job
    pts, rows, kept = loadmat("sampling_study/data/points.mat"), [], {name: [] for name in ONLY}
    for d, (theta0, phi0) in enumerate(pts["directions"]):
        for t in range(0, pts["turns"].size, 2):
            s, turn = setting(size, n, d, t, within=WITHIN), float(pts["turns"].ravel()[t])
            for draw in range(DRAWS):
                theta, phi, values = (np.array(a) for a in node_values(s, draw + 10000 * t))
                for name, f in ((k, v) for k, v in methods(n).items() if k in ONLY):
                    est_even, est_cuts = split(s, np.ravel(f(theta, phi, values, s["q_theta"], s["q_phi"])))
                    rmse, along, across, _, peak, _ = errors(s, est_even, est_cuts)
                    rows.append([name, size, n, int(theta0), int(phi0), turn, draw, rmse, along, across, peak, "standard", WITHIN])
                    kept[name].append(est_cuts.astype(np.float32))
    for name in ONLY:  # the file name and its contents as simulate_measurements.py writes them (beamwidth_and_sidelobes_per_case.py reads the name up to its first underscore as the scheme)
        Path(f"sampling_study/data/cuts_{name}").mkdir(exist_ok=True)
        np.savez_compressed(f"sampling_study/data/cuts_{name}/{name.replace('_', '')}_{size}_{n}_{WITHIN}_standard_0.npz", cuts=np.array(kept[name]), rows=np.array([r[3:7] for r in rows if r[0] == name], float))
    return rows


if __name__ == "__main__":
    with Pool(3) as pool, open("sampling_study/data/cases_final_methods" + ("_" + "_".join(ONLY) if len(ONLY) < 4 else "") + ".csv", "w", newline="") as f:  # three at a time: the basis of the high degree takes 1 GB per process
        w = csv.writer(f); w.writerow(COLUMNS)
        jobs = [(s, n) for n in sorted(NODES, reverse=True) for s in SIZES]
        for done, rows in enumerate(pool.imap_unordered(cases, jobs), start=1):
            w.writerows(rows); f.flush(); print(f"{done}/{len(jobs)}: {rows[0][1]}x{rows[0][1]}, {rows[0][2]} nodes", flush=True)

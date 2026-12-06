# Step 11: two refinements of the processing, tried on a part of the cases of step 4.
#   smoothing     the spline may miss each node's reading by the error a node has left after its offset (0.5 dB),
#                 where the plain one passes through every reading (backend/interpolation/rbf.py, noise_db)
#   leave one out each node's reading predicted from all the others: an error the dome can compute by itself, without
#                 the true pattern. Does it follow the true error?
#   python -m analysis.step11_refinements          # about 15 minutes; writes analysis/data/refinements.csv
#   python -m analysis.step11_refinements table    # analysis/figures/table_smoothing.md, table_leave_one_out.md
import csv
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from analysis.step4_run import errors, node_values, setting, split
from backend.interpolation import rbf

SIZES, NODES, DRAWS = [4, 8, 12, "patch"], [100, 200, 400, 747], 3
NOISE_DB = 0.5  # what a node is assumed to be off by after its offset: the error between its two channels
KEYS = ["rmse_pct", "width_pct", "sidelobe_db", "peak_db"]
COLUMNS = ["size", "nodes", "theta0", "phi0", "turn", "draw", *KEYS, *(f"smooth_{k}" for k in KEYS), "loo_pct"]


# RMS over the nodes of (predicted from the others - read), in linear power as % of the strongest reading
def leave_one_out(theta, phi, values):
    theta, phi, values = np.array(theta), np.array(phi), np.array(values)
    miss = []
    for i in range(len(values)):
        keep = np.arange(len(values)) != i
        est = rbf(theta[keep], phi[keep], values[keep], theta[i:i + 1], phi[i:i + 1], noise_db=None)[0]
        miss.append(10 ** ((est - values.max()) / 10) - 10 ** ((values[i] - values.max()) / 10))
    return 100 * float(np.sqrt(np.mean(np.square(miss))))


# The four errors of a reconstruction, the beamwidth as the mean of the two cuts and the peak without its sign
def four(s, est):
    rmse, along, across, sidelobe, peak, _ = errors(s, *split(s, est))
    return [rmse, float(np.nanmean([along, across])), sidelobe, abs(peak)]


def cases(job):
    size, n = job
    pts, rows = loadmat("analysis/data/points.mat"), []
    for d, (theta0, phi0) in enumerate(pts["directions"]):
        for t, turn in enumerate(pts["turns"].ravel()):
            s = setting(size, n, d, t)
            for draw in range(DRAWS):
                theta, phi, values = node_values(s, draw + 10000 * t)
                plain = rbf(theta, phi, values, s["q_theta"], s["q_phi"], noise_db=None)
                smooth = rbf(theta, phi, values, s["q_theta"], s["q_phi"], noise_db=NOISE_DB)
                rows.append([size, n, int(theta0), int(phi0), turn, draw, *four(s, plain), *four(s, smooth), leave_one_out(theta, phi, values)])
    return rows


if __name__ == "__main__":
    if sys.argv[1:] != ["table"]:
        jobs = [(s, n) for n in sorted(NODES, reverse=True) for s in SIZES]
        with Pool() as pool, open("analysis/data/refinements.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(COLUMNS)
            for done, rows in enumerate(pool.imap_unordered(cases, jobs), start=1):
                w.writerows(rows); f.flush(); print(f"{done}/{len(jobs)}: {rows[0][0]}, {rows[0][1]} nodes", flush=True)
    rows = list(csv.DictReader(open("analysis/data/refinements.csv")))
    mean = lambda size, n, k: float(np.nanmean([float(r[k]) for r in rows if r["size"] == str(size) and int(r["nodes"]) == n]))
    name = lambda size: f"{size}x{size}" if str(size).isdigit() else size
    lines = ["| Antenna | Nodes | Beamwidth error, plain / smoothed | Sidelobe level error | Peak level error | RMSE |", "|---|---|---|---|---|---|"]
    for size in SIZES:
        for n in NODES:
            pair = lambda k, unit: f"{mean(size, n, k):.2f} / {mean(size, n, 'smooth_' + k):.2f} {unit}"
            lines.append(f"| {name(size)} | {n} | {pair('width_pct', '%')} | {pair('sidelobe_db', 'dB')} | {pair('peak_db', 'dB')} | {pair('rmse_pct', '%')} |")
    Path("analysis/figures/table_smoothing.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines), "\n")
    loo, true = np.array([float(r["loo_pct"]) for r in rows]), np.array([float(r["rmse_pct"]) for r in rows])
    lines = ["| Antenna | Nodes | Leave-one-out error | True RMSE |", "|---|---|---|---|"]
    lines += [f"| {name(size)} | {n} | {mean(size, n, 'loo_pct'):.2f} % | {mean(size, n, 'rmse_pct'):.2f} % |" for size in SIZES for n in NODES]
    lines += ["", f"Correlation between the two over all {len(rows)} cases: {np.corrcoef(loo, true)[0, 1]:.2f}; over the {len(SIZES) * len(NODES)} means above: "
                  f"{np.corrcoef([mean(s, n, 'loo_pct') for s in SIZES for n in NODES], [mean(s, n, 'rmse_pct') for s in SIZES for n in NODES])[0, 1]:.2f}."]
    Path("analysis/figures/table_leave_one_out.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

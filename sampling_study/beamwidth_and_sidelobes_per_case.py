# The measures read again from the reconstructed cuts that simulate_measurements.py kept (sampling_study/data/cuts), one row per case
# and cut. The sidelobe level is found by a peak search on the reconstruction itself (sampling_study/pattern_measures.py, lobes), so
# a main lobe that came out too wide is not counted as a sidelobe, and a case without a readable beamwidth or
# sidelobe is kept as such instead of being left out of a mean.
#   python -m sampling_study.beamwidth_and_sidelobes_per_case                    # writes sampling_study/data/cuts.csv
import csv
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from sampling_study.pattern_measures import cut_beamwidth, first_sidelobes, lobes
from sampling_study.simulate_measurements import ANGLE, _data

COLUMNS = ["scheme", "size", "nodes", "within", "errors", "theta0", "phi0", "turn", "draw", "cut", "true_width", "width", "true_sidelobe_db", "sidelobe_db",
           "at_true_sidelobe_db", "null_db", "true_first_a", "first_a", "true_first_b", "first_b"]


# One reconstructed cut against the true one: the beamwidths, the highest sidelobe of each (dB below its own peak, nan
# when there is none), the reconstruction's level where the true sidelobe is, how deep its first null is, and the first
# sidelobe on either side of the beam (true level, reconstructed level; nan when that side has none or it is not resolved)
def read_cut(est, truth):
    t, e = lobes(ANGLE, truth), lobes(ANGLE, est)
    at = float("nan") if np.isnan(t["sidelobe_at"]) else float(est[np.argmin(np.abs(ANGLE - t["sidelobe_at"]))] - np.nanmax(est))
    first = (first_sidelobes(ANGLE, truth, est) + [(float("nan"), float("nan"))] * 2)[:2]
    return [cut_beamwidth(ANGLE, truth), cut_beamwidth(ANGLE, est), t["sidelobe_db"], e["sidelobe_db"], at, e["null_db"], *first[0], *first[1]]


# All cases of one file of simulate_measurements.py
def one_file(path):
    pts, true = _data()
    scheme, rest = Path(path).stem.split("_", 1)
    size, n, within, name = re.fullmatch(r"(.+)_(\d+)_([\d.]+)_(.+)_\d+", rest).groups()  # sizes and error names can hold "_"
    z, rows = np.load(path), []
    for cuts, (theta0, phi0, turn, draw) in zip(z["cuts"].astype(float), z["rows"]):
        d = int(np.where((pts["directions"] == [theta0, phi0]).all(axis=1))[0][0])
        truth = np.where(np.isnan(cuts), np.nan, true[f"cuts_{size}"][d])  # scored where the reconstruction was
        rows += [[scheme, size, n, within, name, int(theta0), int(phi0), turn, int(draw), c, *read_cut(cuts[c], truth[c])] for c in (0, 1)]
    return rows


if __name__ == "__main__":
    folder, out = sys.argv[1:3] if len(sys.argv) > 2 else ("sampling_study/data/cuts", "sampling_study/data/cuts.csv")  # another folder and file can be given
    files = sorted(Path(folder).glob("*.npz"))
    with Pool() as pool, open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLUMNS)
        for rows in pool.imap_unordered(one_file, files):
            w.writerows(rows)
    print(f"{len(files)} files read, wrote {out}")

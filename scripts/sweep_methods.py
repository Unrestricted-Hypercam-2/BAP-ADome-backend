import argparse

import numpy as np

from backend.fake import beam_db, fake_measurement, total_power_db
from backend.positions import load_positions, locate
from backend.reconstruct import METHODS, PAD_DB, hemisphere_grid, rms_error_db

# Average the reconstruction error of every method over many beam directions and noise seeds, e.g.
#   python scripts/sweep_methods.py --noise 0.3 --seeds 3
p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--noise", type=float, default=0.3, help="noise in dB")
p.add_argument("--seeds", type=int, default=3)
p.add_argument("--missing", type=int, nargs="*", default=[])
p.add_argument("--step", type=float, default=3, help="evaluation grid step in degrees")
args = p.parse_args()

positions = load_positions(args.positions)
GT, GP = hemisphere_grid(args.step)
directions = [(0, 0)] + [(t, f) for t in (15, 30, 45, 60) for f in range(0, 360, 45)]  # beam pointing directions
REGIONS = {"theta<=60": 60, "theta<=90": 90}
names = list(METHODS)

print(f"{len(directions)} beam directions x {args.seeds} seeds, noise {args.noise} dB, missing {args.missing}")
print("RMS error in dB, mean +- std over all cases; 'best' = share of cases in which each method has the lowest error\n")
print(f"{'n':>3} {'pad':>5} {'region':>10} | " + " ".join(f"{m:>13}" for m in names) + " | " + " ".join(f"{m:>9}" for m in names))
for n in (5, 20, 60):
    for pad in (PAD_DB, None):
        err = {r: {m: [] for m in names} for r in REGIONS}
        for (t0, p0) in directions:
            truth = beam_db(GT, GP, t0, p0, n)
            for seed in range(args.seeds):
                data = fake_measurement(positions, t0, p0, n, noise_db=args.noise, missing=args.missing, seed=seed)
                located, _ = locate(data, positions)
                th = [r["theta_deg"] for r in located]
                ph = [r["phi_deg"] for r in located]
                vals = total_power_db(located)
                for m, f in METHODS.items():
                    est = f(th, ph, vals, GT, GP, pad_db=pad)
                    for r, tmax in REGIONS.items():
                        err[r][m].append(rms_error_db(est, truth, GT, theta_max=tmax))
        for r in REGIONS:
            e = np.array([err[r][m] for m in names])  # methods x cases
            best = np.bincount(e.argmin(axis=0), minlength=len(names)) / e.shape[1]
            print(f"{n:>3} {'-46' if pad else 'none':>5} {r:>10} | "
                  + " ".join(f"{row.mean():6.2f}+-{row.std():4.2f}" for row in e)
                  + " | " + " ".join(f"{b:9.0%}" for b in best))

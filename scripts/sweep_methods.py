# Average the reconstruction error of every method over many beam directions and noise seeds, in dB and linear, e.g.
#   python scripts/sweep_methods.py --noise 0.3 --seeds 3
import argparse

import numpy as np

from backend.fake import airy_db, beam_db, fake_measurement, total_power_db
from backend.positions import load_positions, locate
from backend.reconstruct import METHODS, PAD_DB, hemisphere_grid, peak_error, rms_error_db, rms_error_lin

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
SHAPES = {f"cos n={n}": (lambda n: lambda t, p, t0, p0: beam_db(t, p, t0, p0, n))(n) for n in (5, 20, 60)}
SHAPES.update({f"Airy ka={ka}": (lambda ka: lambda t, p, t0, p0: airy_db(t, p, t0, p0, ka))(ka) for ka in (6, 10)})
METRICS = ["RMS dB <=60", "RMS dB <=90", "RMS lin <=60", "RMS lin <=90", "peak off deg", "|peak dB|"]
names = list(METHODS)

print(f"{len(directions)} beam directions x {args.seeds} seeds, noise {args.noise} dB, missing {args.missing}")
print("mean +- std over all cases; 'best' = share of cases in which each method has the lowest value")
print("dB: clipped at -40 dB.  lin: linear power, peak = 1.  <=60: where the dome has points, <=90: whole dome")
for shape, pattern in SHAPES.items():
    for pad in (PAD_DB, None):
        err = {k: {m: [] for m in names} for k in METRICS}
        for (t0, p0) in directions:
            truth = pattern(GT, GP, t0, p0)
            for seed in range(args.seeds):
                data = fake_measurement(positions, noise_db=args.noise, missing=args.missing, seed=seed,
                                        pattern=lambda t, p: pattern(t, p, t0, p0))
                located, _ = locate(data, positions)
                th = [r["theta_deg"] for r in located]
                ph = [r["phi_deg"] for r in located]
                vals = total_power_db(located)
                for m, f in METHODS.items():
                    est = f(th, ph, vals, GT, GP, pad_db=pad)
                    angle, level = peak_error(est, truth, GT, GP)
                    for k, v in zip(METRICS, (rms_error_db(est, truth, GT, theta_max=60), rms_error_db(est, truth, GT),
                                              rms_error_lin(est, truth, GT, theta_max=60), rms_error_lin(est, truth, GT),
                                              angle, abs(level))):
                        err[k][m].append(v)
        print(f"\n{shape}, horizon ring {'-46 dB' if pad else 'off'}")
        print(f"{'':>13} | " + " ".join(f"{m:>15}" for m in names) + " | " + " ".join(f"{m:>9}" for m in names))
        for k in METRICS:
            e = np.array([err[k][m] for m in names])  # methods x cases
            best = np.bincount(e.argmin(axis=0), minlength=len(names)) / e.shape[1]
            print(f"{k:>13} | " + " ".join(f"{row.mean():7.3f}+-{row.std():6.3f}" for row in e)
                  + " | " + " ".join(f"{b:9.0%}" for b in best))

# Average the reconstruction error of every method over many beam directions and noise seeds, in dB and linear,
# with a paired comparison of every method against the best one, e.g.
#   python scripts/sweep_methods.py --noise 0.3 --seeds 3
import argparse

import numpy as np

from backend.evaluate import METRICS, case_errors
from backend.detector import total_power_db
from backend.synthetic import airy_db, beam_db, synthetic_frame
from backend.positions import load_positions, locate
from backend.metrics import METHODS, PAD_DB, hemisphere_grid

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
PRIMARY = "RMS dB <=60"
names = list(METHODS)

print(f"{len(directions)} beam directions x {args.seeds} seeds, noise {args.noise} dB, missing {args.missing}")
print("mean +- std over all cases; 'best' = share of cases in which each method has the lowest value")
print("dB: clipped at -40 dB.  lin: linear power, peak = 1.  <=60: where the dome has points, <=90: whole dome")
print("HPBW err: beamwidth estimate - truth.  sidelobe: highest level outside the true main lobe, estimate - truth.  LOO: leave-one-out RMS, no truth needed")
print(f"paired: mean +- std over cases of (method - best method) on {PRIMARY}; right block = share of cases in which the method beats the best one")
for shape, pattern in SHAPES.items():
    for pad in (PAD_DB, None):
        err = {k: {m: [] for m in names} for k in METRICS}
        for (t0, p0) in directions:
            truth = pattern(GT, GP, t0, p0)
            for seed in range(args.seeds):
                data = synthetic_frame(positions, noise_db=args.noise, missing=args.missing, seed=seed,
                                        pattern=lambda t, p: pattern(t, p, t0, p0))
                located, _ = locate(data, positions)
                th = [r["theta_deg"] for r in located]
                ph = [r["phi_deg"] for r in located]
                vals = total_power_db(located)
                for m, f in METHODS.items():
                    _, e = case_errors(f, th, ph, vals, truth, GT, GP, pad_db=pad)
                    for k in METRICS:
                        err[k][m].append(e[k])
        print(f"\n{shape}, horizon ring {'-46 dB' if pad else 'off'}")
        print(f"{'':>13} | " + " ".join(f"{m:>15}" for m in names) + " | " + " ".join(f"{m:>9}" for m in names))
        for k in METRICS:
            e = np.array([err[k][m] for m in names])  # methods x cases
            best = np.bincount(np.nan_to_num(np.abs(e), nan=np.inf).argmin(axis=0), minlength=len(names)) / e.shape[1]  # abs: HPBW and sidelobe are signed
            print(f"{k:>13} | " + " ".join(f"{np.nanmean(row):7.3f}+-{np.nanstd(row):6.3f}" for row in e)
                  + " | " + " ".join(f"{b:9.0%}" for b in best))
        e = np.array([err[PRIMARY][m] for m in names])
        ref = e.mean(axis=1).argmin()
        d = e - e[ref]  # paired per case: same truth, same noise for every method
        print(f"{'paired':>13} | " + " ".join(f"{row.mean():+7.3f}+-{row.std():6.3f}" for row in d)
              + " | " + " ".join(f"{(row < 0).mean():9.0%}" for row in d) + f"   vs {names[ref]}")

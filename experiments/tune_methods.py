# Tune each method's own knobs on a held-out set of beam directions (22 degrees in azimuth away from the directions
# sweep_methods and sweep_curves evaluate on), so every method is treated the same before they are compared, e.g.
#   python experiments/tune_methods.py --seeds 2
# Prints the best setting per method and the top three; copy the winners into the defaults in dome/reconstruct.py.
import argparse
import itertools

import numpy as np

from dome.detector import total_power_db
from dome.synthetic import airy_db, beam_db, synthetic_frame
from dome.positions import load_positions, locate
from dome.reconstruct import METHODS, hemisphere_grid, rms_error_db

p = argparse.ArgumentParser()
p.add_argument("--positions", default="slot_tables/slots_old36.csv")
p.add_argument("--noise", type=float, default=0.3, help="noise in dB")
p.add_argument("--seeds", type=int, default=2)
p.add_argument("--step", type=float, default=3, help="evaluation grid step in degrees")
args = p.parse_args()

GRIDS = {  # method name: knob -> values to try; Old cubic has no knobs
    "RBF": {"smoothing": [0, 0.1, 0.3, 1, 3]},
    "SH fit": {"L": [4, 5, 6, 7, 8], "reg": [1e-4, 1e-3, 1e-2, 1e-1]},
    "Slepian": {"L": [4, 5, 6, 7, 8], "reg": [1e-4, 1e-3, 1e-2, 1e-1]},
}
positions = load_positions(args.positions)
GT, GP = hemisphere_grid(args.step)
directions = [(t, f) for t in (10, 25, 40, 55) for f in range(22, 360, 45)]  # held out: between the evaluation directions
SHAPES = [lambda t, p, t0, p0, n=n: beam_db(t, p, t0, p0, n) for n in (5, 20, 60)]
SHAPES += [lambda t, p, t0, p0, ka=ka: airy_db(t, p, t0, p0, ka) for ka in (6, 10)]

cases = []  # (theta, phi, values, truth), generated once and shared by every method and setting
for shape in SHAPES:
    for (t0, p0) in directions:
        for seed in range(args.seeds):
            data = synthetic_frame(positions, noise_db=args.noise, seed=seed, pattern=lambda t, p: shape(t, p, t0, p0))
            located, _ = locate(data, positions)
            cases.append(([r["theta_deg"] for r in located], [r["phi_deg"] for r in located], total_power_db(located), shape(GT, GP, t0, p0)))
print(f"{len(cases)} held-out cases ({len(SHAPES)} shapes x {len(directions)} directions x {args.seeds} seeds), score = mean RMS dB over theta <= 60")

for name, grid in GRIDS.items():
    if name not in METHODS:
        continue
    f = METHODS[name]
    scores = []
    for combo in itertools.product(*grid.values()):
        kw = dict(zip(grid, combo))
        scores.append((np.mean([rms_error_db(f(th, ph, v, GT, GP, **kw), truth, GT, theta_max=60) for th, ph, v, truth in cases]), kw))
    scores.sort(key=lambda s: s[0])
    print(f"\n{name}: best {scores[0][1]}")
    for score, kw in scores[:3]:
        print(f"  {score:6.3f} dB  {kw}")

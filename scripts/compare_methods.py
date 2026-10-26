import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.fake import beam_db, fake_measurement, total_power_db
from backend.positions import load_positions, locate
from backend.reconstruct import PAD_DB, cubic_old, hemisphere_grid, rbf, rms_error_db

# Reconstruct a fake beam with the old cubic method and with RBF, plot both and print an error table, e.g.
#   python scripts/compare_methods.py --theta0 30 --phi0 45 --n 20 --missing 3 17
p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--theta0", type=float, default=30)
p.add_argument("--phi0", type=float, default=45)
p.add_argument("--n", type=float, default=20, help="beam sharpness (cos^n)")
p.add_argument("--noise", type=float, default=0.3, help="noise in dB")
p.add_argument("--missing", type=int, nargs="*", default=[])
p.add_argument("--smoothing", type=float, default=0.0, help="RBF smoothing")
p.add_argument("--nopad", action="store_true", help="skip the -46 dB horizon ring")
args = p.parse_args()

positions = load_positions(args.positions)
GT, GP = hemisphere_grid(2)
pad = None if args.nopad else PAD_DB


# Fake measurement -> (theta, phi, dB) of the readings that arrived
def measure(n):
    data = fake_measurement(positions, args.theta0, args.phi0, n, noise_db=args.noise, missing=args.missing)
    located, _ = locate(data, positions)
    return ([r["theta_deg"] for r in located], [r["phi_deg"] for r in located], total_power_db(located))


th, ph, vals = measure(args.n)
truth = beam_db(GT, GP, args.theta0, args.phi0, args.n)
results = {
    "True pattern": truth,
    "Old cubic method": cubic_old(th, ph, vals, GT, GP, pad_db=pad),
    "RBF (thin plate)": rbf(th, ph, vals, GT, GP, pad_db=pad, smoothing=args.smoothing),
}

fig = plt.figure(figsize=(15, 5))
for i, (name, z) in enumerate(results.items(), start=1):
    ax = fig.add_subplot(1, 3, i, projection="polar")
    ax.set_theta_zero_location("E")  # same orientation as the 3D plots
    mesh = ax.pcolormesh(np.radians(GP), GT, np.maximum(z, -40), vmin=-40, vmax=0, shading="auto")
    ax.scatter(np.radians(ph), th, c="white", edgecolor="black", s=25)  # measured points
    ax.set_rlim(0, 90)
    ax.set_rticks([30, 60, 90])  # fewer radius labels so they don't pile up
    ax.set_rlabel_position(200)
    err = "" if i == 1 else f"  RMS {rms_error_db(z, truth, GT):.2f} dB"
    ax.set_title(name + err)
fig.colorbar(mesh, ax=fig.axes, label="dB", shrink=0.7)
fig.suptitle(f"Beam at theta={args.theta0}, phi={args.phi0}, n={args.n}, {len(th)} points, horizon pad: {pad}")

print(f"RMS error in dB, noise {args.noise} dB, missing {args.missing}")
print(f"{'':>8} | {'theta<=60 (covered)':^27} | {'theta<=90 (whole dome)':^27}")
print(f"{'n':>8} | {'cubic':>8} {'rbf':>8} {'':>8} | {'cubic':>8} {'rbf':>8}")
for n in (5, 20, 60):
    th2, ph2, v2 = measure(n)
    t = beam_db(GT, GP, args.theta0, args.phi0, n)
    c = cubic_old(th2, ph2, v2, GT, GP, pad_db=pad)
    r = rbf(th2, ph2, v2, GT, GP, pad_db=pad, smoothing=args.smoothing)
    row = [rms_error_db(x, t, GT, theta_max=m) for m in (60, 90) for x in (c, r)]
    print(f"{n:>8} | {row[0]:8.2f} {row[1]:8.2f} {'':>8} | {row[2]:8.2f} {row[3]:8.2f}")
plt.show()

import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.fake import beam_db, fake_measurement, total_power_db
from backend.positions import load_positions, locate
from backend.reconstruct import METHODS, PAD_DB, hemisphere_grid, rms_error_db

# Reconstruct a fake beam with every method, plot them next to the truth and print an error table, e.g.
#   python scripts/compare_methods.py --theta0 30 --phi0 45 --n 20 --missing 3 17
p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--theta0", type=float, default=30)
p.add_argument("--phi0", type=float, default=45)
p.add_argument("--n", type=float, default=20, help="beam sharpness (cos^n)")
p.add_argument("--noise", type=float, default=0.3, help="noise in dB")
p.add_argument("--missing", type=int, nargs="*", default=[])
p.add_argument("--ring", choices=["default", "on", "off"], default="default",
               help="-46 dB horizon ring: each method's own default (cubic and SH on, RBF off), or forced on/off for all")
p.add_argument("--no-plot", action="store_true", help="only print the error table")
args = p.parse_args()

positions = load_positions(args.positions)
GT, GP = hemisphere_grid(2)
kw = {"default": {}, "on": {"pad_db": PAD_DB}, "off": {"pad_db": None}}[args.ring]  # extra arguments for every method


# Fake measurement -> (theta, phi, dB) of the readings that arrived
def measure(n):
    data = fake_measurement(positions, args.theta0, args.phi0, n, noise_db=args.noise, missing=args.missing)
    located, _ = locate(data, positions)
    return ([r["theta_deg"] for r in located], [r["phi_deg"] for r in located], total_power_db(located))


th, ph, vals = measure(args.n)
truth = beam_db(GT, GP, args.theta0, args.phi0, args.n)
panels = {"True pattern": truth}
panels.update({name: f(th, ph, vals, GT, GP, **kw) for name, f in METHODS.items()})

if not args.no_plot:
    fig = plt.figure(figsize=(5 * len(panels), 5))
    for i, (name, z) in enumerate(panels.items(), start=1):
        ax = fig.add_subplot(1, len(panels), i, projection="polar")
        ax.set_theta_zero_location("E")  # same orientation as the 3D plots
        mesh = ax.pcolormesh(np.radians(GP), GT, np.maximum(z, -40), vmin=-40, vmax=0, shading="auto")
        ax.scatter(np.radians(ph), th, c="white", edgecolor="black", s=25)  # measured points
        ax.set_rlim(0, 90)
        ax.set_rticks([30, 60, 90])  # fewer radius labels so they don't pile up
        ax.set_rlabel_position(200)
        err = "" if i == 1 else f"  RMS {rms_error_db(z, truth, GT):.2f} dB"
        ax.set_title(name + err)
    fig.colorbar(mesh, ax=fig.axes, label="dB", shrink=0.7)
    fig.suptitle(f"Beam at theta={args.theta0}, phi={args.phi0}, n={args.n}, {len(th)} points, horizon ring: {args.ring}")

names = list(METHODS)
print(f"RMS error in dB, noise {args.noise} dB, missing {args.missing}, horizon ring {args.ring}")
print(f"{'n':>4} | " + " ".join(f"{m:>10}" for m in names) + " | " + " ".join(f"{m:>10}" for m in names))
print(f"{'':>4} | {'theta <= 60 (covered)':^{11 * len(names)}} | {'theta <= 90 (whole dome)':^{11 * len(names)}}")
for n in (5, 20, 60):
    th2, ph2, v2 = measure(n)
    t = beam_db(GT, GP, args.theta0, args.phi0, n)
    ests = [f(th2, ph2, v2, GT, GP, **kw) for f in METHODS.values()]
    cols = [rms_error_db(e, t, GT, theta_max=m) for m in (60, 90) for e in ests]
    print(f"{n:>4} | " + " ".join(f"{c:10.2f}" for c in cols[:len(names)]) + " | " + " ".join(f"{c:10.2f}" for c in cols[len(names):]))
if not args.no_plot:
    plt.show()

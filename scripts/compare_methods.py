# Reconstruct a fake pattern with every method on the same measurement, show the patterns (dB), the error
# maps (linear, peak = 1) and a cut through the peak, and print an error table with the fit time per method, e.g.
#   python scripts/compare_methods.py --pattern airy --theta0 30 --phi0 45 --missing 3 17
import argparse
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np

from backend.evaluate import METRICS, case_errors
from backend.fake import airy_db, beam_db, fake_measurement, total_power_db
from backend.plot import METHOD_STYLE, plot_dome
from backend.positions import load_positions, locate
from backend.reconstruct import METHODS, PAD_DB, hemisphere_grid, rms_error_db, rms_error_lin

p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--pattern", choices=["cos", "airy"], default="cos", help="cos^n beam (no sidelobes) or Airy (sidelobes at -17.6 dB)")
p.add_argument("--theta0", type=float, default=30)
p.add_argument("--phi0", type=float, default=45)
p.add_argument("--n", type=float, default=20, help="cos^n beam sharpness")
p.add_argument("--ka", type=float, default=10, help="Airy aperture size: bigger = narrower beam, more sidelobes on the dome")
p.add_argument("--noise", type=float, default=0.3, help="noise in dB")
p.add_argument("--missing", type=int, nargs="*", default=[])
p.add_argument("--ring", choices=["default", "on", "off"], default="default",
               help="-46 dB horizon ring: each method's own default (cubic and SH on, RBF off), or forced on/off for all")
p.add_argument("--no-plot", action="store_true", help="only print the error table")
args = p.parse_args()

positions = load_positions(args.positions)
GT, GP = hemisphere_grid(2)
kw = {"default": {}, "on": {"pad_db": PAD_DB}, "off": {"pad_db": None}}[args.ring]  # extra arguments for every method
if args.pattern == "cos":
    pattern = lambda t, p: beam_db(t, p, args.theta0, args.phi0, args.n)
else:
    pattern = lambda t, p: airy_db(t, p, args.theta0, args.phi0, args.ka)

data = fake_measurement(positions, noise_db=args.noise, missing=args.missing, pattern=pattern)
located, _ = locate(data, positions)
th = np.array([r["theta_deg"] for r in located])
ph = np.array([r["phi_deg"] for r in located])
vals = total_power_db(located)
truth = pattern(GT, GP)
ests, errs, ms = {}, {}, {}
for name, f in METHODS.items():
    t0 = perf_counter(); f(th, ph, vals, GT, GP, **kw); ms[name] = (perf_counter() - t0) * 1e3  # one frame on the 2 degree grid
    ests[name], errs[name] = case_errors(f, th, ph, vals, truth, GT, GP, **kw)

print(f"{args.pattern} pattern at theta={args.theta0}, phi={args.phi0}, noise {args.noise} dB, missing {args.missing}, horizon ring {args.ring}")
print("RMS dB: clipped at -40 dB.  RMS lin: linear power, peak = 1.  <=60: where the dome has points, <=90: whole dome")
print("HPBW err: half-power beamwidth, estimate - truth.  sidelobe: highest level outside the true main lobe, estimate - truth.")
print("LOO: RMS of leave-one-out misses at the sample points, needs no truth.  ms: fit time for one frame")
print(f"{'method':>12} | " + " ".join(f"{m:>12}" for m in METRICS) + f" | {'ms':>6}")
for name in METHODS:
    print(f"{name:>12} | " + " ".join(f"{errs[name][m]:12.3f}" for m in METRICS) + f" | {ms[name]:6.1f}")

if args.no_plot:
    raise SystemExit

# Row 1: patterns in dB.  Row 2: linear error maps (estimate - truth)
cols = len(ests) + 1
fig = plt.figure(figsize=(4 * cols, 8), layout="constrained")  # constrained: colorbars get their own space
top, bottom = [], []  # axes per row, one colorbar each
for i, (name, z) in enumerate([("True pattern", truth)] + list(ests.items())):
    ax = fig.add_subplot(2, cols, i + 1, projection="polar")
    top.append(ax)
    mesh = plot_dome(ax, GT, GP, np.maximum(z, -40), points=(th, ph),
                     title=name if i == 0 else f"{name}  RMS {rms_error_db(z, truth, GT):.2f} dB")
    if i == 0:
        continue
    ax = fig.add_subplot(2, cols, cols + i + 1, projection="polar")
    bottom.append(ax)
    err = plot_dome(ax, GT, GP, 10 ** (z / 10) - 10 ** (truth / 10), points=(th, ph),
                    title=f"linear error  RMS {rms_error_lin(z, truth, GT):.4f}", vmin=-0.3, vmax=0.3, cmap="RdBu_r")
fig.colorbar(mesh, ax=top, label="dB", shrink=0.8)
fig.colorbar(err, ax=bottom, label="estimate - truth (peak = 1)", shrink=0.8)
fig.suptitle(f"{args.pattern} pattern at theta={args.theta0}, phi={args.phi0}, {len(th)} points, horizon ring: {args.ring}")

# Cut through the peak along phi0: negative theta is the phi0 + 180 side
t_cut = np.arange(-90, 90.001, 1.0)
q_theta, q_phi = np.abs(t_cut), np.where(t_cut >= 0, args.phi0, args.phi0 + 180) % 360
fig2, ax = plt.subplots(figsize=(9, 4.5))
ax.plot(t_cut, pattern(q_theta, q_phi), "k", lw=2, label="True pattern")
for name, f in METHODS.items():
    ax.plot(t_cut, f(th, ph, vals, q_theta, q_phi, **kw), color=METHOD_STYLE[name][0], label=name)
near = np.abs(((ph - args.phi0 + 90) % 180) - 90) < 10  # measured points within 10 degrees of the cut plane
side = np.where(np.abs(((ph - args.phi0 + 180) % 360) - 180) < 90, 1, -1)
ax.scatter(side[near] * th[near], vals[near], c="white", edgecolor="black", s=40, zorder=5, label="measured (near cut)")
ax.set_ylim(-45, 5)
ax.set_xlabel(f"theta along phi = {args.phi0} (negative: phi = {args.phi0 + 180})")
ax.set_ylabel("dB")
ax.set_title("Cut through the peak")
ax.grid(alpha=0.3)
ax.legend()
plt.show()

# Reconstruct a synthetic pattern with every method on the same measurement and show it as four small figures: what
# the dome measures, where each method is wrong (error maps), how wrong in numbers (dB and linear), and a cut through
# the peak. Prints an error table with the fit time per method. E.g.
#   python scripts/compare_methods.py --pattern airy --save out/compare
#   python scripts/compare_methods.py --pattern airy --theta0 30 --phi0 45 --missing 3 17
import argparse
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np

from backend.evaluate import METRICS, case_errors
from backend.detector import total_power_db
from backend.synthetic import airy_db, beam_db, synthetic_frame
from backend.plot import SHOWN, plot_cut, plot_dome
from backend.positions import load_positions, locate
from backend.metrics import METHODS, PAD_DB, hemisphere_grid, rms_error_db, rms_error_lin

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
p.add_argument("--save", metavar="PREFIX", help="write the four figures as PREFIX_measurement.png, _errors.png, _numbers.png, _cut.png instead of opening windows")
args = p.parse_args()

positions = load_positions(args.positions)
GT, GP = hemisphere_grid(2)
kw = {"default": {}, "on": {"pad_db": PAD_DB}, "off": {"pad_db": None}}[args.ring]  # extra arguments for every method
if args.pattern == "cos":
    pattern = lambda t, p: beam_db(t, p, args.theta0, args.phi0, args.n)
else:
    pattern = lambda t, p: airy_db(t, p, args.theta0, args.phi0, args.ka)

data = synthetic_frame(positions, noise_db=args.noise, missing=args.missing, pattern=pattern)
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

# Three figures, one message each, then the cut. Angle labels only where they are needed, numbers in a chart of their own.
from backend.plot import METHOD_STYLE

INK, GRID = "#333333", "#d8d8d8"
title = {"cos": f"single beam, cos^{args.n:g}", "airy": "beam with sidelobes (Airy)"}[args.pattern]


def quiet(ax):  # a dome panel without its own angle and ring labels
    ax.set_xticklabels([]); ax.set_yticklabels([]); ax.grid(color=GRID, lw=0.6)


# 1. What the dome sees: the true pattern, and the values the nodes report from it
fig1 = plt.figure(figsize=(9, 4.6), layout="constrained")
a = fig1.add_subplot(1, 2, 1, projection="polar")
mesh = plot_dome(a, GT, GP, np.maximum(truth, -40), title="True pattern")
b = fig1.add_subplot(1, 2, 2, projection="polar")
b.set_theta_zero_location("E"); b.set_rlim(0, 90); b.set_rticks([30, 60, 90]); b.set_rlabel_position(200)
b.scatter(np.radians(ph), th, c=np.maximum(vals, -40), vmin=-40, vmax=0, s=70, edgecolor=INK, linewidth=0.6)
b.set_title(f"What the {len(th)} nodes measure")
for ax in (a, b):
    ax.grid(color=GRID, lw=0.6)
fig1.colorbar(mesh, ax=[a, b], label="Received power (dB)", shrink=0.8)
fig1.suptitle(f"The measurement: {title}", fontsize=12)

# 2. Where each method is wrong: one error map per shown method, one colour scale, labels on the first panel only
lim = 0.3
drawn = {m: ests[m] for m in METHODS if m in SHOWN}  # the table above has every method, the figures those of SHOWN
fig2 = plt.figure(figsize=(3.1 * len(drawn), 3.9), layout="constrained")
panels = []
for i, (name, z) in enumerate(drawn.items()):
    ax = fig2.add_subplot(1, len(drawn), i + 1, projection="polar")
    err = plot_dome(ax, GT, GP, 10 ** (z / 10) - 10 ** (truth / 10), points=(th, ph), vmin=-lim, vmax=lim, cmap="RdBu_r")
    ax.set_title(name, y=1.13)  # fixed height: the first panel's angle labels would otherwise push its title above the others
    ax.grid(color=GRID, lw=0.6)
    if i:
        quiet(ax)
    panels.append(ax)
cb = fig2.colorbar(err, ax=panels, shrink=0.75, ticks=[-lim, 0, lim])
cb.ax.set_yticklabels(["too little", "correct", "too much"]); cb.set_label("Reconstructed minus true power (peak = 1)")
fig2.suptitle("Where each method is wrong", fontsize=12)

# 3. How wrong, in numbers: the beamwidth and the beam direction for every shown method, best at the top
order = sorted(drawn, key=lambda m: errs[m]["beamwidth err %"], reverse=True)
fig3, axes = plt.subplots(1, 2, figsize=(10, 0.55 * len(order) + 1.9), layout="constrained", sharey=True)
for ax, key, label, scale, fmt in ((axes[0], "beamwidth err %", "Error of the half-power beamwidth (%)", 1, "{:.1f} %"),
                                  (axes[1], "direction err deg", "Error of the beam direction (degrees)", 1, "{:.1f}°")):
    v = [errs[m][key] * scale for m in order]
    ax.barh(order, v, height=0.55, color=[METHOD_STYLE[m][0] for m in order])
    for y, x in enumerate(v):
        ax.text(x + max(v + [0.1]) * 0.02, y, fmt.format(x), va="center", fontsize=9, color=INK)
    ax.set_xlim(0, max(v + [0.1]) * 1.22); ax.set_xlabel(label); ax.set_axisbelow(True); ax.grid(axis="x", color=GRID, lw=0.6)
    ax.spines[["top", "right", "left"]].set_visible(False); ax.tick_params(axis="y", length=0)
fig3.suptitle("How wrong, in numbers", fontsize=12)

# 4. The cut through the peak along phi0
fig4 = plt.figure(figsize=(15, 5.4), layout="constrained")
curves = {name: (lambda qt, qp, f=METHODS[name]: f(th, ph, vals, qt, qp, **kw)) for name in drawn}
plot_cut(fig4.add_subplot(1, 2, 1, projection="polar"), curves, th, ph, vals, args.phi0, truth=pattern)  # around the circle
plot_cut(fig4.add_subplot(1, 2, 2), curves, th, ph, vals, args.phi0, truth=pattern)                       # the same as a graph
fig4.suptitle("Cut through the peak", fontsize=12)

if args.save:
    for fig, part in ((fig1, "measurement"), (fig2, "errors"), (fig3, "numbers"), (fig4, "cut")):
        fig.savefig(f"{args.save}_{part}.png", dpi=130); print(f"{args.save}_{part}.png")
else:
    plt.show()

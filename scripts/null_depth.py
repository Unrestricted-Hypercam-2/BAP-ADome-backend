# The null depth study: how deep a null the dome can reconstruct. The antenna is an array pointing at the top, whose
# true nulls are filled in to a chosen depth (a constant level added in power, as stray radiation would), measured on the
# previous dome's 36 positions and on evenly spread nodes, and reconstructed with RBF. The null depth is read along the
# four cuts through the top: the lowest level between the beam and the first sidelobe, in dB below the peak. Once with
# the node errors and noise of the sampling study (calibrated), once without any, which leaves the interpolation alone.
# Every draw also turns the node layout about the vertical by a random angle: whether a node happens to sit in a null
# decides much, and the antenna is not mounted at a fixed angle to the nodes. E.g.
#   python scripts/null_depth.py                         # writes docs/figures/null_depth.png and .csv
#   python scripts/null_depth.py --nodes 60 --seeds 1 --out out
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.interpolation import rbf
from backend.metrics import first_sidelobe_deg, null_depth
from backend.positions import load_positions, locate
from backend.synthetic import ANTENNAS, beam_db, candidate_grid, draw_node_errors, synthetic_frame

p = argparse.ArgumentParser()
p.add_argument("--type", default="array_4x4", choices=list(ANTENNAS), help="antenna under test, one with sidelobes")
p.add_argument("--depths", type=float, nargs="*", default=[15, 20, 25, 30, 35, 40, 50], help="true null depths to try, dB below the peak")
p.add_argument("--nodes", type=int, nargs="*", default=[100, 150, 200], help="numbers of evenly spread nodes, besides the previous dome's 36 positions")
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--seeds", type=int, default=12, help="random draws of the layout's rotation, the node errors and the noise")
p.add_argument("--out", type=Path, default=Path("docs/figures"))
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
CUTS = (0, 90, 180, 270)
reference = lambda t, f: beam_db(t, f, 0, 0, 2)  # the calibration source: a wide antenna at the top, as in the sampling study


# The antenna with its nulls filled in to `depth` dB below the peak; None leaves them as deep as they are
def filled(depth):
    clean = lambda t, f: ANTENNAS[args.type](t, f, 0, 0)
    if depth is None:
        return clean
    return lambda t, f: 10 * np.log10((10 ** (clean(t, f) / 10) + 10 ** (-depth / 10)) / (1 + 10 ** (-depth / 10)))


# One measurement of `pattern` on `positions` turned by a random angle, calibrated and reconstructed with RBF: a callable (theta, phi) -> dB
def reconstruct(positions, pattern, seed, errors):
    turn = np.random.default_rng(seed).uniform(0, 360)
    positions = {k: (t, (f + turn) % 360) for k, (t, f) in positions.items()}
    node_err, chan_err = draw_node_errors(positions, 2.0, 0.5, seed) if errors else ({}, {})
    kw = {"noise_db": 0.3 if errors else 0.0, "node_offsets": node_err, "channel_offsets": chan_err}
    frame = synthetic_frame(positions, seed=seed, pattern=pattern, **kw)
    cal_frame = synthetic_frame(positions, seed=seed + 1000, pattern=reference, pol_split=0.5, **kw)
    offsets = offsets_from_frame(cal_frame, {k: float(reference(t, f)) for k, (t, f) in positions.items()})
    located, _ = locate(frame, positions)
    th, ph = np.array([r["theta_deg"] for r in located]), np.array([r["phi_deg"] for r in located])
    vals = total_power_db(located) - np.array([offsets[r["pogo_ID"]] for r in located])
    return lambda qt, qp: rbf(th, ph, vals, qt, qp)


# Null depth of a pattern, averaged over the four cuts
def depth_of(pattern, sidelobe):
    return float(np.mean([null_depth(pattern, phi, sidelobe) for phi in CUTS]))


layouts = {"previous dome, 36 positions": load_positions(args.positions), **{f"{n} nodes, evenly spread": candidate_grid(n, 75) for n in args.nodes}}
sidelobe = first_sidelobe_deg(filled(None), 0)  # where the first sidelobe of the true pattern is, degrees from the top
rows = []
for depth in [*args.depths, None]:
    truth = filled(depth)
    true_depth = depth_of(truth, sidelobe)
    for layout, positions in layouts.items():
        for errors in (True, False):
            found = [depth_of(reconstruct(positions, truth, seed, errors), sidelobe) for seed in range(args.seeds)]
            rows.append({"layout": layout, "nodes": len(positions), "errors": int(errors), "true_null_db": true_depth, "found_null_db": float(np.mean(found)),
                         "found_std_db": float(np.std(found))})
with open(args.out / "null_depth.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

print(f"{args.type}, first sidelobe at {sidelobe:.1f} degrees from the top. Null depth found by RBF (dB below the peak), with node errors and noise, calibrated:")
trues = sorted({r["true_null_db"] for r in rows}, reverse=True)
print(f"{'true null depth':28}" + "".join(f"{t:8.1f}" for t in trues))
for layout in layouts:
    print(f"{layout:28}" + "".join(f"{r['found_null_db']:8.1f}" for t in trues for r in rows if r["layout"] == layout and r["errors"] and r["true_null_db"] == t))

fig, axes = plt.subplots(1, 3, figsize=(17, 5.2), layout="constrained")
colors = ["#e4572e", "#1f6fd1", "#1baf7a", "#8e44ad", "#eda100", "#17becf", "#7f7f7f"]  # one clearly different colour per layout
for ax, errors, title in ((axes[0], 1, "With measurement errors, calibrated"), (axes[1], 0, "Without errors")):
    for color, layout in zip(colors, layouts):
        sel = sorted((r for r in rows if r["layout"] == layout and r["errors"] == errors), key=lambda r: r["true_null_db"])
        ax.errorbar([-r["true_null_db"] for r in sel], [-r["found_null_db"] for r in sel], yerr=[r["found_std_db"] for r in sel], color=color, marker="o", ms=4, lw=1.6, capsize=2, label=layout)
    lim = [10, -min(trues) + 3]
    ax.plot(lim, lim, "--", color="gray", lw=1, label="perfect reconstruction")
    ax.set_xlim(lim); ax.set_ylim(lim); ax.set_aspect("equal"); ax.grid(alpha=0.25)
    ax.set_xlabel("True null depth (dB below the peak)"); ax.set_ylabel("Null depth shown by the dome (dB below the peak)"); ax.set_title(title, fontsize=11)
axes[0].legend(fontsize=8, frameon=False, title=f"Bars: spread (1 standard deviation) over {args.seeds} repeats,\neach with the layout turned at random and new errors", title_fontsize=8)
t = np.arange(-75, 75.01, 0.25)
cut = lambda f: f(np.abs(t), np.where(t < 0, 180.0, 0.0))
truth = filled(None)
axes[2].plot(t, cut(truth) - cut(truth).max(), color="black", lw=1.6, label="true pattern")
for k, (color, (layout, positions)) in enumerate(zip(colors, layouts.items())):
    if k in (0, len(layouts) // 2, len(layouts) - 1):  # the fewest, a middle and the most nodes
        z = cut(reconstruct(positions, truth, 0, True))
        axes[2].plot(t, z - z.max(), color=color, lw=1.4, label=layout)
axes[2].set_ylim(-45, 2); axes[2].set_xlim(-75, 75); axes[2].grid(alpha=0.25); axes[2].legend(fontsize=8, frameon=False, loc="lower center")
axes[2].set_xlabel("Angle from the top along the cut phi = 0 / 180 (degrees)"); axes[2].set_ylabel("Power relative to the peak (dB)")
axes[2].set_title("Cut through the peak", fontsize=11)
fig.suptitle(f"Null depth: {args.type.replace('_', ' ')}, RBF", fontsize=13)
fig.savefig(args.out / "null_depth.png", dpi=130)
print(f"wrote {args.out / 'null_depth.png'} and null_depth.csv")

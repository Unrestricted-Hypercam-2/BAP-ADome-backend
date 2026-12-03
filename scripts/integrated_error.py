# The error of a reconstruction over the whole pattern, not only in the antenna measures. Two figures:
#   error map: reconstructed minus true pattern in dB over the dome, for one steered beam; where the error sits
#   error against steering: the RMS error, integrated over the observation angles, for beams steered from the top
#   outwards, averaged over the directions around the dome and over random draws of the measurement errors
# Three integrated errors: RMS in dB over the measured part of the dome; RMS in dB over the main lobe (the directions
# within 20 dB of the true peak); and the RMS error in linear power, given in dB relative to the peak. E.g.
#   python scripts/integrated_error.py                                             # 4 x 4 array on 60 of the dome's slots
#   python scripts/integrated_error.py --type array_6x6 --nodes 100
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.interpolation import cubic_old, rbf
from backend.metrics import hemisphere_grid, shape_errors
from backend.plot import METHOD_STYLE, plot_uv
from backend.positions import load_positions, locate
from backend.synthetic import ANTENNAS, beam_db, draw_node_errors, synthetic_frame, uniform_subset

p = argparse.ArgumentParser()
p.add_argument("--type", default="array_4x4", choices=list(ANTENNAS), help="antenna under test")
p.add_argument("--positions", default="config/slots_dome.csv", help="slot table the nodes are chosen from")
p.add_argument("--nodes", type=int, default=60)
p.add_argument("--theta-max", type=float, default=75, help="how far from the top the nodes go, degrees")
p.add_argument("--steer", type=float, nargs="*", default=[0, 10, 20, 30, 40, 50], help="steering angles from the top, degrees")
p.add_argument("--around", type=int, default=8, help="directions around the dome per steering angle")
p.add_argument("--seeds", type=int, default=3, help="random draws of the node errors and the noise per direction")
p.add_argument("--turn", action="store_true", help="fill another even selection of the slots in every random draw of the steering study")
p.add_argument("--map", type=float, nargs="+", default=[20, 45], metavar="ANGLE", help="beam directions of the error map: theta0 phi0, and again for every further scan state")
p.add_argument("--only-map", action="store_true", help="draw the error map and leave the steering study out")
p.add_argument("--no-errors", action="store_true", help="no gain errors and no noise: what the spacing of the nodes alone costs")
p.add_argument("--out", type=Path, default=Path("docs/figures"))
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)

table = {k: v for k, v in load_positions(args.positions).items() if v[0] <= args.theta_max}
positions = {k: table[k] for k in sorted(uniform_subset(table, args.nodes))}
rim = max(t for t, _ in positions.values())  # errors are taken as far out as the nodes go
GT, GP = hemisphere_grid(2)
METHODS = {"Old cubic": cubic_old, "RBF": rbf}
reference = lambda t, f: beam_db(t, f, 0, 0, 2)  # the calibration source, as in the sampling study
SCALE = 0 if args.no_errors else 1  # on the 2 dB gain error per node, the 0.5 dB per channel and the 0.3 dB noise


# One simulated measurement of the antenna steered to (t0, p0): calibrated readings at the nodes, and the true pattern on the grid
def measure(t0, p0, seed, positions=positions):
    pattern = lambda t, f: ANTENNAS[args.type](t, f, t0, p0)
    node_err, chan_err = draw_node_errors(positions, 2.0 * SCALE, 0.5 * SCALE, seed)
    frame = synthetic_frame(positions, noise_db=0.3 * SCALE, seed=seed, pattern=pattern, node_offsets=node_err, channel_offsets=chan_err)
    cal = synthetic_frame(positions, noise_db=0.3 * SCALE, seed=seed + 1000, pattern=reference, node_offsets=node_err, channel_offsets=chan_err, pol_split=0.5)
    offsets = offsets_from_frame(cal, {k: float(reference(t, f)) for k, (t, f) in positions.items()})
    common = float(np.median(list(offsets.values())))  # a node too far down for the reference antenna gets no offset of its own
    located, _ = locate(frame, positions)
    th, ph = np.array([r["theta_deg"] for r in located]), np.array([r["phi_deg"] for r in located])
    return th, ph, total_power_db(located) - np.array([offsets.get(r["pogo_ID"], common) for r in located]), pattern(GT, GP)


# The integrated errors of one reconstruction, both patterns relative to their own peak
def errors(est, truth):
    return shape_errors(est, truth, GT, theta_max=rim)


# Error map: true pattern, RBF reconstruction and their difference on the u-v plane, one row per scan state
states = list(zip(args.map[::2], args.map[1::2]))
said = "no measurement errors" if args.no_errors else "2 dB gain error per node, calibrated"
fig, axes = plt.subplots(len(states), 3, figsize=(17, 5.4 * len(states) + 0.6), layout="constrained", squeeze=False)
for row, (t0, p0) in zip(axes, states):
    th, ph, vals, truth = measure(t0, p0, 0)
    est = rbf(th, ph, vals, GT, GP)
    diff = np.maximum(est - est.max(), -40) - np.maximum(truth - truth.max(), -40)
    e = errors(est, truth)
    plot_uv(row[0], GT, GP, truth - truth.max(), title=f"True, beam at θ {t0:g}°, φ {p0:g}°")
    mesh = plot_uv(row[1], GT, GP, est - est.max(), points=(th, ph), title="RBF")
    fig.colorbar(mesh, ax=row[:2], shrink=0.8, label="Power relative to the peak (dB)")
    dm = plot_uv(row[2], GT, GP, diff, points=(th, ph), title="Difference", vmin=-10, vmax=10, cmap="RdBu_r")
    row[2].set_title(f"Difference, RMSE {e['rms']:.1f} dB")
    fig.colorbar(dm, ax=row[2], shrink=0.8, label="Reconstructed minus true (dB), both floored at -40 dB")
    print(f"error map, {args.type} at theta {t0:g}, phi {p0:g}, {len(th)} nodes, {said}: RMS {e['rms']:.2f} dB over the dome, {e['lobe']:.2f} dB in the main lobe, "
          f"normalised MSE {e['nmse']:.1f} dB, {e['level']:.1f} dB re peak (linear power)")
fig.suptitle(f"{args.type.replace('_', ' ')} on {len(th)} nodes, {said}", fontsize=13)  # white dots: the nodes
fig.savefig(args.out / "error_map.png", dpi=130); plt.close(fig)
if args.only_map:
    print(f"wrote {args.out / 'error_map.png'}")
    raise SystemExit

# Integrated error against the steering angle
rows, layouts = [], {}  # layouts: with --turn, the slots filled in each random draw
for t0 in args.steer:
    acc = {m: {k: [] for k in ("rms", "lobe", "level", "nmse", "weighted", "level_w")} for m in METHODS}
    for p0 in (np.arange(args.around) * 360.0 / args.around if t0 else [0.0]):
        for seed in range(args.seeds if t0 else args.seeds * args.around):  # the beam at the top has one direction: more draws instead
            if args.turn and seed not in layouts:
                layouts[seed] = {k: table[k] for k in sorted(uniform_subset(table, args.nodes, seed=seed))}
            th, ph, vals, truth = measure(t0, float(p0), seed, layouts.get(seed, positions))
            for m, f in METHODS.items():
                for k, v in errors(f(th, ph, vals, GT, GP), truth).items():
                    acc[m][k].append(v)
    for m in METHODS:
        rows.append({"type": args.type, "nodes": len(positions), "steer_deg": t0, "method": m, "cases": len(acc[m]["rms"]),
                     **{f"{k}_mean": float(np.mean(v)) for k, v in acc[m].items()}, **{f"{k}_std": float(np.std(v)) for k, v in acc[m].items()}})
with open(args.out / "error_vs_steering.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

PANELS = [("lobe", "RMS error in the main lobe (dB)"), ("rms", "RMS error over the measured dome (dB)"), ("level", "RMS error in linear power (dB relative to the peak)")]
fig, axes = plt.subplots(1, 3, figsize=(17, 4.6), layout="constrained")
for ax, (k, label) in zip(axes, PANELS):
    for m in METHODS:
        sel = [r for r in rows if r["method"] == m]
        ax.errorbar([r["steer_deg"] for r in sel], [r[f"{k}_mean"] for r in sel], yerr=[r[f"{k}_std"] for r in sel], color=METHOD_STYLE[m][0], marker=METHOD_STYLE[m][1], ms=5, lw=1.8, capsize=3, label=m)
    ax.set_xlabel("Steering angle of the beam from the top (degrees)"); ax.set_ylabel(label); ax.grid(alpha=0.25); ax.set_xticks(args.steer)
axes[0].legend(frameon=False, fontsize=9, title="Bars: spread (1 standard deviation)\nover directions and random draws", title_fontsize=8)
fig.suptitle(f"Integrated error against steering: {args.type.replace('_', ' ')} on {len(positions)} nodes", fontsize=13)
fig.savefig(args.out / "error_vs_steering.png", dpi=130); plt.close(fig)
print(f"{'steering':>9}{'cases':>7}" + "".join(f"{m + ', lobe dB':>20}{m + ', dome dB':>20}" for m in METHODS))
for t0 in args.steer:
    sel = {r["method"]: r for r in rows if r["steer_deg"] == t0}
    print(f"{t0:7g}°{sel['RBF']['cases']:7d}" + "".join(f"{sel[m]['lobe_mean']:20.2f}{sel[m]['rms_mean']:20.2f}" for m in METHODS))
print(f"wrote {args.out / 'error_map.png'}, error_vs_steering.png and error_vs_steering.csv")

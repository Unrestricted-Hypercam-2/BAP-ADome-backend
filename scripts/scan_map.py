# The errors as a map over the scan states: every dot is one beam direction, placed at its (u0, v0) = sin(theta0) times
# (cos(phi0), sin(phi0)), coloured by the error of the reconstruction for that beam. Six maps by default: the RMS error over
# the dome, the normalised MSE, the peak power, the beam direction, the beamwidth and the sidelobe level; --panels picks others. Reads the errors
# per beam direction that the node study keeps; run that without --turn, so the nodes sit in the same slots for every
# scan state. E.g.
#   python scripts/sweep_nodes.py --set rbf --types array_6x6 --nodes 100 --positions config/slots_dome.csv --theta-max 75 \
#       --steer-u 0 0.1 0.2 0.3 0.4 0.5 0.6 0.7 0.8 --around 12 --out out/map
#   python scripts/scan_map.py --table out/map/rbf_directions.csv --type array_6x6 --nodes 100
#   python scripts/scan_map.py --grid 0.1 --panels weighted width sll --save docs/figures/scan_map_6x6_short.png   # the three that matter
import argparse
import csv

import matplotlib.pyplot as plt
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("--table", default="docs/figures/dome/map_errors_directions.csv")
p.add_argument("--type", default="array_6x6")
p.add_argument("--nodes", type=int, default=100)
p.add_argument("--method", default="RBF")
p.add_argument("--note", default="", help="extra words for the title, e.g. 'no measurement errors'")
p.add_argument("--edge", type=float, default=75, help="how far from the top the nodes go, degrees: drawn as a dashed circle")
p.add_argument("--grid", type=float, help="step of the scan states in u and v when they lie on a square grid (sweep_nodes.py --steer-grid): drawn as tiles that touch")
p.add_argument("--panels", nargs="+", default=["rms", "nmse", "peak_db", "point", "width", "sll"], help="the errors to draw, one map each; also weighted, width_db, lin, lin_w")
p.add_argument("--title", help="a title of your own; with one map it is the only title, and the unit goes to the colour bar")
p.add_argument("--save", default="docs/figures/scan_map_6x6.png")
args = p.parse_args()

NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array"}
# column: label, colour map, range (None: from 0 to the largest; "data": as the data; "centre": around zero)
PANELS = {"rms": ("RMSE over the dome (dB)", "viridis", None), "nmse": ("Normalised MSE (dB)", "viridis", "data"),
          "peak_db": ("Peak power error (dB)", "RdBu_r", "centre"), "point": ("Beam direction error (degrees)", "viridis", None),
          "width": ("Beamwidth error (%)", "viridis", None), "sll": ("Sidelobe level error (dB)", "viridis", None),
          "weighted": ("RMSE weighted by power (dB)", "viridis", None), "width_db": ("Beamwidth error (dB)", "viridis", None),
          "lin": ("Linear RMSE (% of the peak)", "viridis", None),   # from the columns level and level_w, which hold them in dB relative to the peak
          "lin_w": ("Linear RMSE weighted by power (% of the peak)", "viridis", None)}
PERCENT = {"lin": "level", "lin_w": "level_w"}
rows = [r for r in csv.DictReader(open(args.table)) if r["type"] == args.type and r["method"] == args.method and r["calibrated"] == "1" and int(r["nodes"]) == args.nodes]
if not rows:
    raise SystemExit(f"no rows for {args.type}, {args.nodes} nodes, {args.method} in {args.table}")
t0, p0 = (np.radians([float(r[k]) for r in rows]) for k in ("steer_deg", "around_deg"))
u, v = np.sin(t0) * np.cos(p0), np.sin(t0) * np.sin(p0)
ring = np.linspace(0, 2 * np.pi, 361)
across = min(3, len(args.panels)); down = -(-len(args.panels) // across)
fig, axes = plt.subplots(down, across, figsize=(5.33 * across, 4.8 * down), layout="constrained", squeeze=False)
print(f"{NAME.get(args.type, args.type)}, {args.nodes} nodes, {args.method}, calibrated: {len(rows)} scan states, {rows[0]['cases']} draw(s) each")
for ax in axes.flat[len(args.panels):]:
    ax.set_axis_off()
for ax, k in zip(axes.flat, args.panels):
    label, cmap, span = PANELS[k]
    z = 100 * 10 ** (np.array([float(r[f"{PERCENT[k]}_mean"]) for r in rows]) / 10) if k in PERCENT else np.array([float(r[f"{k}_mean"]) for r in rows])
    if not np.isfinite(z).any():
        ax.set_axis_off(); continue
    top = np.nanmax(np.abs(z))
    lim = {"vmin": -top, "vmax": top} if span == "centre" else {"vmin": np.nanmin(z), "vmax": np.nanmax(z)} if span == "data" else {"vmin": 0, "vmax": np.nanmax(z)}
    if args.grid:  # one square tile per scan state, as wide as the step
        dots = ax.scatter(u, v, c=z, cmap=cmap, marker="s", s=(args.grid * 72 * ax.get_window_extent().width / fig.dpi / 2.1) ** 2 * 0.92, **lim)
    else:
        dots = ax.scatter(u, v, c=z, cmap=cmap, s=120, edgecolor="black", lw=0.3, **lim)
    alone = bool(args.title) and len(args.panels) == 1  # one map under a title of its own: the label moves to the colour bar
    fig.colorbar(dots, ax=ax, shrink=0.85, label=label.split("(")[-1].rstrip(")").capitalize() if alone and "(" in label else None)
    ax.plot(np.sin(np.radians(args.edge)) * np.cos(ring), np.sin(np.radians(args.edge)) * np.sin(ring), color="gray", ls="--", lw=0.9)
    ax.plot(np.cos(ring), np.sin(ring), color="black", lw=1.0)
    ax.set_aspect("equal"); ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05)
    ax.set_xlabel("u0 = sin(theta0) cos(phi0)"); ax.set_ylabel("v0 = sin(theta0) sin(phi0)"); ax.set_title(args.title if alone else label, fontsize=13 if alone else 11)
    worst = int(np.nanargmax(np.abs(z)))
    print(f"  {label:48} mean {np.nanmean(z):7.2f}   worst {z[worst]:7.2f} at theta0 {np.degrees(t0[worst]):.1f}, phi0 {np.degrees(p0[worst]):.1f}")
note = f", {args.note}" if args.note else ""
if not (args.title and len(args.panels) == 1):
    fig.suptitle(args.title or f"{NAME.get(args.type, args.type)}, {args.nodes} nodes, {args.method}{note}: error per scan state", fontsize=13)  # dashed circle: where the nodes end; black circle: the horizon
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")

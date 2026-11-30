# The slots of the new dome (config/slots_dome.csv, from subgroup 1), seen from above, one colour per panel, and which of
# them to fill for a given number of nodes: as evenly spread as the slots allow, as far from the top as --theta-max. E.g.
#   python scripts/show_slots.py                                   # all slots: docs/figures/slots_dome.png
#   python scripts/show_slots.py --nodes 60 --save-active config/active_dome60.csv   # 60 nodes, and the list of their slots
#   python scripts/show_slots.py --nodes 100 --sphere 60 75 90 117 --save docs/figures/coverage_sphere.png   # the coverage angles, on the dome in 3D
#   python scripts/show_slots.py --against config/slots_old36.csv --save docs/figures/domes_old_new.png  # the previous dome next to this one, in 3D
import argparse
import csv

import matplotlib.pyplot as plt
import numpy as np

from backend.geom import angular_distance, sph2cart
from backend.synthetic import uniform_subset

p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_dome.csv")
p.add_argument("--nodes", type=int, help="mark this many slots, evenly chosen")
p.add_argument("--theta-max", type=float, default=75, help="how far from the top the chosen nodes go, degrees")
p.add_argument("--save-active", help="write the chosen slots to this CSV (pogo_id, theta_deg, phi_deg, panel, point), the active set for hub.py --active")
p.add_argument("--against", help="another slot table, e.g. config/slots_old36.csv: draw it in 3D next to this dome with as many nodes, spread as far down")
p.add_argument("--radius", type=float, default=77, help="radius of this dome in cm, for the title of --against")
p.add_argument("--against-radius", type=float, default=53, help="radius of the other dome in cm, for the title of --against")
p.add_argument("--sphere", type=float, nargs="+", help="with --nodes: draw the dome in 3D, one panel per coverage angle (degrees from the top), with the nodes spread down to that angle")
p.add_argument("--save", default="docs/figures/slots_dome.png")
args = p.parse_args()

rows = list(csv.DictReader(open(args.positions)))
theta, phi = (np.array([float(r[k]) for r in rows]) for k in ("theta_deg", "phi_deg"))
ring = np.radians(np.arange(0, 361, 2))


# One dome in 3D: every slot in grey, the filled ones dark, a red ring at `edge` degrees from the top and the horizon in black
def draw_sphere(ax, theta, phi, ct, cf, edge):
    ax.computed_zorder = False  # draw in the order given, or the grey slots land on top of the filled ones
    ax.scatter(*sph2cart(theta, phi), s=3, color="#b8b8b8", depthshade=False)                             # every slot
    ax.scatter(*sph2cart(ct, cf), s=26, color="#0c2340", edgecolor="white", lw=0.5, depthshade=False)     # the slots filled
    ax.plot(*sph2cart(np.full_like(ring, edge), np.degrees(ring)), color="#e4572e", lw=2.2)               # how far down the nodes go
    ax.plot(*sph2cart(np.full_like(ring, 90.0), np.degrees(ring)), color="black", lw=0.8)                 # the horizon
    ax.plot([0, 0], [0, 0], [0, 1.12], color="black", lw=0.8); ax.text(0, 0, 1.16, "top", ha="center", fontsize=8)
    ax.set_box_aspect((1, 1, 0.75), zoom=1.45); ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(-0.5, 1); ax.view_init(elev=24, azim=-60); ax.set_axis_off()


# Median distance in degrees from a node to its nearest neighbour
def spacing(ct, cf):
    d = angular_distance(ct[:, None], cf[:, None], ct[None, :], cf[None, :]); np.fill_diagonal(d, np.inf)
    return float(np.median(d.min(axis=1)))


# As many of the slots within `edge` degrees of the top as asked for, evenly chosen: their theta and phi
def fill(theta, phi, n, edge):
    inside = {i: (t, f) for i, (t, f) in enumerate(zip(theta, phi)) if t <= edge}
    chosen = sorted(uniform_subset(inside, n))
    return np.array([inside[k][0] for k in chosen]), np.array([inside[k][1] for k in chosen]), len(inside)


if args.against:  # the other dome with all its positions filled, and ours with as many nodes spread as far down
    other = list(csv.DictReader(open(args.against)))
    ot, of = (np.array([float(r[k]) for r in other]) for k in ("theta_deg", "phi_deg"))
    edge = float(np.ceil(ot.max()))
    ct, cf, available = fill(theta, phi, len(ot), edge)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4), subplot_kw={"projection": "3d"}, layout="constrained")
    draw_sphere(axes[0], ot, of, ot, of, edge)
    axes[0].set_title(f"Previous dome: {len(ot)} positions, radius {args.against_radius:g} cm\nabout {spacing(ot, of):.0f}° apart", fontsize=11)
    draw_sphere(axes[1], theta, phi, ct, cf, edge)
    axes[1].set_title(f"New dome: {len(ct)} of its {len(theta)} slots filled, radius {args.radius:g} cm\nabout {spacing(ct, cf):.0f}° apart", fontsize=11)
    fig.suptitle(f"The same number of nodes on the two domes, down to {edge:g}° from the top (red ring). Both drawn at the same size\n"
                 "Grey: every slot. Dark: slots filled. Black ring: the horizon (90°)", fontsize=12)
    print(f"{args.against}: {len(ot)} positions down to {edge:g} degrees, median spacing {spacing(ot, of):.1f} degrees")
    print(f"{args.positions}: {len(ct)} of {available} slots within {edge:g} degrees, median spacing {spacing(ct, cf):.1f} degrees")
    fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
    raise SystemExit

if args.sphere:  # the same number of nodes, spread over a small cap or down to the horizon
    fig, axes = plt.subplots(1, len(args.sphere), figsize=(5.6 * len(args.sphere), 5.2), subplot_kw={"projection": "3d"}, layout="constrained", squeeze=False)
    for ax, edge in zip(axes[0], args.sphere):
        ct, cf, available = fill(theta, phi, args.nodes, edge)
        draw_sphere(ax, theta, phi, ct, cf, edge)
        ax.set_title(f"Nodes down to {edge:g}° from the top\n{len(ct)} nodes, about {spacing(ct, cf):.0f}° apart", fontsize=11)
        print(f"down to {edge:g} degrees: {len(ct)} of {available} slots, median spacing {spacing(ct, cf):.1f} degrees")
    fig.suptitle(f"Coverage angle on the dome: the same {args.nodes} nodes spread over a smaller or a larger part\n"
                 "Grey: all slots. Dark: slots filled. Red ring: the coverage angle. Black ring: the horizon (90°)", fontsize=12)
    fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
    raise SystemExit

panels = list(dict.fromkeys(r.get("panel", "") for r in rows))
color = np.array([panels.index(r.get("panel", "")) for r in rows])
fig, ax = plt.subplots(figsize=(8.6, 8.2), subplot_kw={"projection": "polar"}, layout="constrained")
ax.set_theta_zero_location("E")  # phi = 0 to the right, as in every plot from above
ax.scatter(np.radians(phi), theta, c=color, cmap="tab20", s=10, alpha=0.35 if args.nodes else 1.0)
ring = np.linspace(0, 2 * np.pi, 361)
ax.plot(ring, np.full_like(ring, 90), color="black", lw=1.4)
title = f"The dome's {len(rows)} slots on {len(panels)} panels, seen from above (one colour per panel)"
if args.nodes:
    table = {int(r["pogo_id"]): (float(r["theta_deg"]), float(r["phi_deg"])) for r in rows if float(r["theta_deg"]) <= args.theta_max}
    chosen = sorted(uniform_subset(table, args.nodes))
    ax.scatter(np.radians([table[k][1] for k in chosen]), [table[k][0] for k in chosen], s=46, color="#0c2340", edgecolor="white", lw=0.8, zorder=3, label=f"{len(chosen)} slots to fill")
    ax.plot(ring, np.full_like(ring, args.theta_max), color="gray", lw=0.8, ls="--")
    ax.legend(loc="upper left", bbox_to_anchor=(-0.1, 1.04), frameon=False, fontsize=9)
    title = f"{len(chosen)} nodes on the dome: the slots to fill, evenly spread down to {args.theta_max:g}° (dashed)"
    d = np.array([[np.degrees(np.arccos(np.clip(np.sin(np.radians(a[0])) * np.sin(np.radians(b[0])) * np.cos(np.radians(a[1] - b[1])) + np.cos(np.radians(a[0])) * np.cos(np.radians(b[0])), -1, 1)))
                   for b in (table[k] for k in chosen)] for a in (table[k] for k in chosen)])
    np.fill_diagonal(d, np.inf)
    print(f"{len(chosen)} of the {len(table)} slots within {args.theta_max:g} degrees; nearest neighbour {d.min(axis=1).min():.1f} to {d.min(axis=1).max():.1f} degrees, median {np.median(d.min(axis=1)):.1f}")
    if args.save_active:
        by_id = {int(r["pogo_id"]): r for r in rows}
        with open(args.save_active, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["pogo_id", "theta_deg", "phi_deg", "panel", "point"], extrasaction="ignore"); w.writeheader(); w.writerows(by_id[k] for k in chosen)
        print(f"wrote {args.save_active}")
ax.set_rlim(0, max(92, theta.max() + 3)); ax.set_rticks([30, 60, 90]); ax.set_yticklabels(["30°", "60°", "90° (horizon)"]); ax.set_rlabel_position(200)
ax.set_title(title, fontsize=11)
ax.set_xlabel("Angle: phi, around the vertical from the x axis. Radius: theta, degrees from the top. Black circle: the horizon", fontsize=9)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")

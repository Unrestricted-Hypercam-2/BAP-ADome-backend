# The slots of the new dome (config/slots_dome.csv, from subgroup 1), seen from above, one colour per panel, and which of
# them to fill for a given number of nodes: as evenly spread as the slots allow, as far from the top as --theta-max. E.g.
#   python scripts/show_slots.py                                   # all slots: docs/figures/slots_dome.png
#   python scripts/show_slots.py --nodes 60 --save-active config/active_dome60.csv   # 60 nodes, and the list of their slots
#   python scripts/show_slots.py --nodes 100 --sphere 60 75 90 --save docs/figures/coverage_sphere.png   # the coverage angles, on the dome in 3D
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
p.add_argument("--sphere", type=float, nargs="+", help="with --nodes: draw the dome in 3D, one panel per coverage angle (degrees from the top), with the nodes spread down to that angle")
p.add_argument("--save", default="docs/figures/slots_dome.png")
args = p.parse_args()

rows = list(csv.DictReader(open(args.positions)))
theta, phi = (np.array([float(r[k]) for r in rows]) for k in ("theta_deg", "phi_deg"))
if args.sphere:  # the same number of nodes, spread over a small cap or down to the horizon
    fig, axes = plt.subplots(1, len(args.sphere), figsize=(5.6 * len(args.sphere), 5.2), subplot_kw={"projection": "3d"}, layout="constrained", squeeze=False)
    ring = np.radians(np.arange(0, 361, 2))
    for ax, edge in zip(axes[0], args.sphere):
        inside = {i: (t, f) for i, (t, f) in enumerate(zip(theta, phi)) if t <= edge}
        chosen = sorted(uniform_subset(inside, args.nodes))
        ct, cf = np.array([inside[k][0] for k in chosen]), np.array([inside[k][1] for k in chosen])
        d = angular_distance(ct[:, None], cf[:, None], ct[None, :], cf[None, :]); np.fill_diagonal(d, np.inf)
        ax.computed_zorder = False  # draw in the order given, or the grey slots land on top of the filled ones
        ax.scatter(*sph2cart(theta, phi), s=3, color="#b8b8b8", depthshade=False)                             # every slot
        ax.scatter(*sph2cart(ct, cf), s=26, color="#0c2340", edgecolor="white", lw=0.5, depthshade=False)     # the slots filled
        x, y, z = sph2cart(np.full_like(ring, edge), np.degrees(ring))
        ax.plot(x, y, z, color="#e4572e", lw=2.2)                                                             # the coverage angle as a ring on the dome
        ax.plot(*sph2cart(np.full_like(ring, 90.0), np.degrees(ring)), color="black", lw=0.8)                 # the horizon
        ax.plot([0, 0], [0, 0], [0, 1.12], color="black", lw=0.8); ax.text(0, 0, 1.16, "top", ha="center", fontsize=8)
        ax.set_box_aspect((1, 1, 0.75), zoom=1.45); ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(-0.5, 1); ax.view_init(elev=24, azim=-60); ax.set_axis_off()
        ax.set_title(f"Nodes down to {edge:g}° from the top\n{len(chosen)} nodes, about {np.median(d.min(axis=1)):.0f}° apart", fontsize=11)
        print(f"down to {edge:g} degrees: {len(chosen)} of {len(inside)} slots, median spacing {np.median(d.min(axis=1)):.1f} degrees")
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

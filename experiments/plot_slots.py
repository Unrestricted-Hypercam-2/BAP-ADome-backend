# Show the slot positions of a position CSV on a 3D hemisphere, labelled with pogo ID.
import csv
import sys

import matplotlib.pyplot as plt
import numpy as np

from dome.geom import sph2cart


# Plot all positions from a position CSV on a 3D hemisphere, labelled with their pogo ID
def main(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    theta = np.array([float(r["theta_deg"]) for r in rows])
    phi = np.array([float(r["phi_deg"]) for r in rows])
    x, y, z = sph2cart(theta, phi)

    ax = plt.figure(figsize=(8, 7)).add_subplot(projection="3d")
    tg, pg = np.meshgrid(np.linspace(0, 90, 19), np.linspace(0, 360, 37))  # 5x10 deg grid for the hemisphere
    ax.plot_wireframe(*sph2cart(tg, pg), color="lightgrey", linewidth=0.5)  # grey reference dome
    ax.scatter(x, y, z, s=40, color="tab:blue", depthshade=False)
    for r, xi, yi, zi in zip(rows, x, y, z):
        ax.text(xi * 1.08, yi * 1.08, zi * 1.08, r["pogo_id"], fontsize=9)  # label slightly outside the point
    ax.quiver(0, 0, 0, 1.2, 0, 0, color="tab:red", arrow_length_ratio=0.08)  # arrow showing phi = 0
    ax.text(1.25, 0, 0, "phi = 0", color="tab:red")

    ax.set(xlabel="x", ylabel="y", zlabel="z", title=f"{len(rows)} pogo positions from {path}")
    ax.set_box_aspect((1, 1, 0.5))  # keep the hemisphere round
    ax.set_zlim(0, 1)
    plt.show()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "slot_tables/slots_old36.csv")

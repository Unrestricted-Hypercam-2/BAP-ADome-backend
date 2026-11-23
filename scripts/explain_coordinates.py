# The teaching figure for the coordinate systems: the dome's theta and phi with the array lying in the xy plane, the
# same directions on the u-v plane, and the azimuth-elevation grid of the previous dome's plots drawn over that plane. E.g.
#   python scripts/explain_coordinates.py                # writes docs/figures/coordinates.png
import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.geom import sph2cart

p = argparse.ArgumentParser()
p.add_argument("--save", default="docs/figures/coordinates.png")
args = p.parse_args()
T0, P0 = 40.0, 55.0  # the example direction, degrees

fig = plt.figure(figsize=(17, 6.9), layout="constrained")

# 1. The dome in three dimensions: z up, the array flat in the xy plane, theta from the z axis, phi around it from x
ax = fig.add_subplot(1, 3, 1, projection="3d")
t, f = np.meshgrid(np.radians(np.arange(0, 91, 15)), np.radians(np.arange(0, 361, 15)), indexing="ij")
ax.plot_wireframe(np.sin(t) * np.cos(f), np.sin(t) * np.sin(f), np.cos(t), color="lightgray", lw=0.6)
for vec, name in (((1.25, 0, 0), "x"), ((0, 1.25, 0), "y"), ((0, 0, 1.25), "z (top of the dome)")):
    ax.quiver(0, 0, 0, *vec, color="black", lw=1.2, arrow_length_ratio=0.07); ax.text(*np.multiply(vec, 1.08), name, fontsize=10)
gx, gy = np.meshgrid(np.linspace(-0.18, 0.18, 4), np.linspace(-0.18, 0.18, 4))
ax.scatter(gx, gy, 0, color="#ec6842", s=22, depthshade=False, label="4 x 4 array in the xy plane")
x, y, z = sph2cart(T0, P0)
ax.quiver(0, 0, 0, x, y, z, color="#00a6d6", lw=2.2, arrow_length_ratio=0.08, label="a direction (to one node)")
ax.plot([x, x], [y, y], [0, z], ":", color="gray"); ax.plot([0, x], [0, y], [0, 0], ":", color="gray")
arc = np.radians(np.linspace(0, T0, 30)); ax.plot(0.45 * np.sin(arc) * np.cos(np.radians(P0)), 0.45 * np.sin(arc) * np.sin(np.radians(P0)), 0.45 * np.cos(arc), color="#0c2340", lw=1.8)
ax.text(*np.multiply(sph2cart(T0 / 2, P0), 0.55), r"$\theta$", fontsize=14, color="#0c2340")
arc = np.radians(np.linspace(0, P0, 30)); ax.plot(0.5 * np.cos(arc), 0.5 * np.sin(arc), 0, color="#0c2340", lw=1.8)
ax.text(0.62 * np.cos(np.radians(P0 / 2)), 0.62 * np.sin(np.radians(P0 / 2)), 0, r"$\phi$", fontsize=14, color="#0c2340")
ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(0, 1.2); ax.set_box_aspect((1, 1, 0.6)); ax.set_axis_off(); ax.view_init(24, -58)
ax.legend(loc="lower center", fontsize=9, frameon=False)
ax.set_title("Dome angles: " + r"$\theta$" + " from the top, " + r"$\phi$" + " around from x", fontsize=11)

# 2. The u-v plane: the direction's shadow on the xy plane. The top is the centre, the horizon the unit circle
ax = fig.add_subplot(1, 3, 2)
ring = np.radians(np.arange(0, 361))
for theta in (15, 30, 45, 60, 90):
    r = np.sin(np.radians(theta))
    ax.plot(r * np.cos(ring), r * np.sin(ring), color="black" if theta == 90 else "lightgray", lw=1.2 if theta == 90 else 0.8)
    ax.text(r * np.cos(np.radians(250)), r * np.sin(np.radians(250)) + 0.015, rf"$\theta$={theta}°", fontsize=8, color="gray", ha="center")
ax.plot([0, x], [0, y], color="#00a6d6", lw=2.2); ax.plot(x, y, "o", color="#00a6d6")
ax.plot([x, x], [0, y], ":", color="gray"); ax.plot([0, x], [y, y], ":", color="gray")
ax.annotate(rf"$u=\sin\theta\cos\phi$ = {x:.2f}", (x, 0), (x, -0.12), ha="center", fontsize=9); ax.annotate(rf"$v=\sin\theta\sin\phi$ = {y:.2f}", (0, y), (-0.06, y), ha="right", fontsize=9)
ax.set_aspect("equal"); ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_xlabel("u (no unit, -1 to 1)"); ax.set_ylabel("v (no unit, -1 to 1)"); ax.grid(alpha=0.2)
ax.set_title("u-v plane: the dome seen from above", fontsize=11)

# 3. Azimuth and elevation as the previous dome's code draws them (uv2azel): sin(el) = v, tan(az) = u / w
ax = fig.add_subplot(1, 3, 3)
ax.plot(np.cos(ring), np.sin(ring), color="black", lw=1.2)
s = np.radians(np.linspace(-90, 90, 181))
for a in range(-75, 76, 15):  # constant azimuth: half a great circle through the two points v = +-1
    ax.plot(np.sin(np.radians(a)) * np.cos(s), np.sin(s), color="#ec6842", lw=1.6 if a == 0 else 0.8)
    ax.text(np.sin(np.radians(a)) * 0.985, 0.03, f"{a}°", fontsize=7, color="#ec6842", ha="center")
for e in range(-75, 76, 15):  # constant elevation: a circle parallel to the xz plane, a straight line seen from above
    half = np.cos(np.radians(e))
    ax.plot([-half, half], [np.sin(np.radians(e))] * 2, color="#00a6d6", lw=1.6 if e == 0 else 0.8)
    ax.text(0.03, np.sin(np.radians(e)) + 0.015, f"{e}°", fontsize=7, color="#00a6d6")
ax.plot(x, y, "o", color="#0c2340")
az, el = np.degrees(np.arctan2(x, z)), np.degrees(np.arcsin(y))
ax.annotate(f"the same direction:\nazimuth {az:.0f}°, elevation {el:.0f}°", (x, y), (-1.08, 0.93), fontsize=9, arrowprops={"arrowstyle": "-", "color": "gray"})
ax.set_aspect("equal"); ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_xlabel("u"); ax.set_ylabel("v")
ax.set_title("Azimuth (orange) and elevation (blue)", fontsize=11); ax.set_xlabel("u\n" + r"$\sin(el)=v$,  $\tan(az)=u/\sqrt{1-u^2-v^2}$")
fig.suptitle("Three ways to give a direction", fontsize=13)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")

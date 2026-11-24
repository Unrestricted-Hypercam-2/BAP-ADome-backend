# Plot of the raw measured points on the dome (polar and 3D), with missing and absorber slots marked.
import matplotlib.pyplot as plt
import numpy as np

from backend.detector import PLACEHOLDER
from backend.geom import sph2cart, uv_azel

# Colour-bar and axis label of every measured level: dBm once the detector constants are the measured ones
POWER_LABEL = "Received power (dB; detector curve not yet measured)" if PLACEHOLDER else "Received power (dBm)"

# One colour and marker per method, the same in every chart; the two that are drawn far apart: orange-red and blue
METHOD_STYLE = {"Old cubic": ("#e4572e", "o"), "RBF": ("#1f6fd1", "^"),
                "SH fit": ("#eda100", "D"), "Slepian": ("#008300", "v"), "Lobe+RBF": ("#e87ba4", "P"),
                "RBF in dB": ("#7a5cc7", "s")}  # RBF fitted to the dB values, as it was before the root of the amplitude became the default
SHOWN = ("Old cubic", "RBF")  # the methods the figures draw: the previous dome's and ours; the tables keep all of them


# Pattern (or any grid) on the dome as a polar heatmap into a given axis, measured points as white dots; returns the mesh
def plot_dome(ax, grid_theta, grid_phi, values, points=None, title=None, **mesh_kw):
    mesh_kw = {"vmin": -40, "vmax": 0, "shading": "auto", **mesh_kw}
    ax.set_theta_zero_location("E")  # phi = 0 to the right, like the 3D view
    mesh = ax.pcolormesh(np.radians(grid_phi), grid_theta, values, **mesh_kw)
    if points is not None:
        ax.scatter(np.radians(points[1]), points[0], c="white", edgecolor="black", s=25)
    ax.set_rlim(0, 90)  # radius = theta, so the centre is the top of the dome
    ax.set_rticks([30, 60, 90]); ax.set_yticklabels(["30°", "60°", "90°"])
    ax.set_rlabel_position(200)
    if title:
        ax.set_title(title)
    return mesh


# The same pattern on the u-v plane, the usual view for arrays: u = sin(theta) cos(phi), v = sin(theta) sin(phi). The top
# of the dome is the centre, the horizon the unit circle; a steered beam moves over this plane without changing shape.
# With measured points the pattern is blank beyond the outermost of them, as in plot_azel
def plot_uv(ax, grid_theta, grid_phi, values, points=None, title=None, **mesh_kw):
    uv = lambda t, p: sph2cart(t, p)[:2]
    if points is not None:
        inside = grid_theta[:, 0] <= np.max(points[0])  # the grid has one row per theta
        grid_theta, grid_phi, values = grid_theta[inside], grid_phi[inside], values[inside]
    mesh = ax.pcolormesh(*uv(grid_theta, grid_phi), values, **{"vmin": -40, "vmax": 0, "shading": "gouraud", **mesh_kw})
    if points is not None:
        ax.scatter(*uv(*points), c="white", edgecolor="black", s=25)
    ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="grey", lw=0.8))  # the horizon
    ax.set_aspect("equal"); ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05)
    ax.set_xlabel("u = sin(theta) cos(phi)"); ax.set_ylabel("v = sin(theta) sin(phi)")
    if title:
        ax.set_title(title)
    return mesh


# The same pattern in azimuth and elevation, drawn as the previous dome's MATLAB code does (uv2azel on the dome's u and v):
# sin(el) = v, tan(az) = u / sqrt(1 - u^2 - v^2). The top of the dome is the centre, az = el = 0. With measured points
# the pattern is drawn only as far out as the outermost of them and left blank beyond, where it would be a guess
def plot_azel(ax, grid_theta, grid_phi, values, points=None, title=None, **mesh_kw):
    azel = lambda t, p: uv_azel(t, p)[2:]
    if points is not None:
        inside = grid_theta[:, 0] <= np.max(points[0])  # the grid has one row per theta
        grid_theta, grid_phi, values = grid_theta[inside], grid_phi[inside], values[inside]
    mesh = ax.pcolormesh(*azel(grid_theta, grid_phi), values, **{"vmin": -40, "vmax": 0, "shading": "gouraud", **mesh_kw})
    if points is not None:
        ax.scatter(*azel(*points), c="white", edgecolor="black", s=25)
    ax.set_aspect("equal"); ax.set_xlim(-95, 95); ax.set_ylim(-95, 95); ax.grid(True, lw=0.4)
    ax.set_xlabel("Azimuth (degrees)"); ax.set_ylabel("Elevation (degrees)")
    if title:
        ax.set_title(title)
    return mesh


# Scatter plot of the measured points: polar view (left) and 3D hemisphere (right).
# Active slots without data are grey crosses, non-active slots (absorber) small hollow dots.
def plot_points(located, positions, values_db, unknown=(), active=None, title="Measured pattern"):
    active = set(positions) if active is None else set(active)
    theta = np.array([r["theta_deg"] for r in located])
    phi = np.array([r["phi_deg"] for r in located])
    have = {r["pogo_ID"] for r in located}
    miss = np.array([positions[p] for p in active if p not in have]).reshape(-1, 2)
    passive = np.array([positions[p] for p in positions if p not in active]).reshape(-1, 2)

    fig = plt.figure(figsize=(13, 6))
    fig.suptitle(f"{title}: {len(located)} points, {len(miss)} missing, {len(passive)} passive, "
                 f"{len(unknown)} unknown pogo IDs")

    ax = fig.add_subplot(1, 2, 1, projection="polar")
    ax.set_theta_zero_location("E")  # phi = 0 to the right, like the 3D view
    sc = ax.scatter(np.radians(phi), theta, c=values_db, cmap="viridis", s=60, zorder=3)
    ax.scatter(np.radians(miss[:, 1]), miss[:, 0], marker="x", color="grey", s=50, zorder=3)
    ax.scatter(np.radians(passive[:, 1]), passive[:, 0], facecolors="none", edgecolors="grey", s=25, zorder=3)
    for r in located:
        ax.annotate(r["pogo_ID"], (np.radians(r["phi_deg"]), r["theta_deg"]), fontsize=7,
                    xytext=(3, 3), textcoords="offset points")
    ax.set_rlim(0, 90)  # radius = theta, so the centre is the top of the dome
    ax.set_rlabel_position(135)
    fig.colorbar(sc, ax=ax, label=POWER_LABEL, shrink=0.8)

    ax = fig.add_subplot(1, 2, 2, projection="3d")
    tg, pg = np.meshgrid(np.linspace(0, 90, 19), np.linspace(0, 360, 37))
    ax.plot_wireframe(*sph2cart(tg, pg), color="lightgrey", linewidth=0.4)
    ax.scatter(*sph2cart(theta, phi), c=values_db, cmap="viridis", s=50, depthshade=False)
    ax.scatter(*sph2cart(miss[:, 0], miss[:, 1]), marker="x", color="grey", s=40)
    ax.scatter(*sph2cart(passive[:, 0], passive[:, 1]), facecolors="none", edgecolors="grey", s=20)
    ax.set_box_aspect((1, 1, 0.5))
    ax.set_zlim(0, 1)
    ax.set_axis_off()
    return fig


# Second title line of every pattern: the test frequency and what the plotted power is (each node's two polarisations summed)
def frame_caption(freq_ghz):
    return (f"{freq_ghz:g} GHz" if freq_ghz else "frequency not recorded") + ", total power of both polarisations"


VIEWS = {"above": plot_dome, "uv": plot_uv, "azel": plot_azel}  # the ways a pattern is drawn: seen from above (a polar axis), on the u-v plane, in azimuth and elevation


# One processed frame (process_frame output) into an axis, a polar one for the view from above; under 4 nodes there is no pattern, so points only
def draw_frame(ax, out, title, view="above"):
    ax.clear()
    pattern = out["pattern"] if out["pattern"] is not None else np.full(out["theta"].shape, np.nan)
    mesh = VIEWS[view](ax, out["theta"], out["phi"], np.maximum(pattern, -40), points=(out["point_theta"], out["point_phi"]), title=title)
    if view == "above":
        ax.set_xlabel("The dome seen from above. Centre: straight up. Rings: angle from the top (theta).\nAround the rim: direction (phi). White dots: the nodes", fontsize=8)
    return mesh


# Same, but to a PNG file; `show` also opens the window and waits until it is closed
def save_frame(out, path, title, show=False, view="above"):
    fig, ax = plt.subplots(subplot_kw={"projection": "polar"} if view == "above" else {}, layout="constrained")  # constrained: keeps the two-line title on the page
    fig.colorbar(draw_frame(ax, out, title, view), ax=ax, label=POWER_LABEL)
    fig.savefig(path, dpi=110)
    if show:
        plt.show()
    plt.close(fig)


# Cut through the dome along the plane phi0 / phi0 + 180 as a polar line plot, the usual way to print a radiation
# pattern: the angle is theta along the cut (0 is straight up, negative theta is the phi0 + 180 side), the radius is dB
# over a 40 dB range. One line per reconstruction, each a callable (q_theta, q_phi) -> dB, drawn only as far out as the
# outermost node, since beyond it the curve is a guess; measured points within 10 degrees of the plane as dots.
# On a polar axis the cut is drawn around the circle; on ordinary axes it is a graph of power against angle
def plot_cut(ax, curves, point_theta, point_phi, values_db, phi0, truth=None):
    th, ph, v = (np.asarray(a) for a in (point_theta, point_phi, values_db))
    t_cut = np.arange(-90, 90.001, 1.0)
    q_theta, q_phi = np.abs(t_cut), np.where(t_cut >= 0, phi0, phi0 + 180) % 360
    lines = {name: np.where(q_theta <= th.max(), f(q_theta, q_phi), np.nan) for name, f in curves.items()}
    top = 5 * np.ceil((max(np.nanmax(y) for y in lines.values()) - 1) / 5)  # rim at the next 5 dB step; an overshoot under 1 dB does not add a ring
    polar = ax.name == "polar"
    across = np.radians if polar else (lambda d: d)  # where an angle of the cut goes: around the circle, or along the x axis in degrees
    if truth is not None:
        ax.plot(across(t_cut), np.maximum(truth(q_theta, q_phi), top - 40), "k", lw=2, label="True pattern")
    for name, y in lines.items():
        ax.plot(across(t_cut), np.maximum(y, top - 40), color=METHOD_STYLE.get(name, (None,))[0], lw=1.8, label=name)
    near = np.abs(((ph - phi0 + 90) % 180) - 90) < 10
    side = np.where(np.abs(((ph - phi0 + 180) % 360) - 180) < 90, 1, -1)
    ax.scatter(across(side[near] * th[near]), np.maximum(v[near], top - 40), c="white", edgecolor="black", s=40, zorder=5, label="Measured, near the cut")
    where = f"positive towards phi = {phi0:g}°, negative towards phi = {(phi0 + 180) % 360:g}°"
    if not polar:  # the same cut as an ordinary graph: angle across, power up
        ax.set_xlim(-90, 90); ax.set_xticks(range(-90, 91, 30)); ax.set_ylim(top - 40, top); ax.grid(alpha=0.25)
        ax.set_xlabel(f"Angle from the top along the cut (degrees), {where}", fontsize=8); ax.set_ylabel(POWER_LABEL)
        ax.legend(frameon=False, fontsize=8, loc="upper left", borderaxespad=0.2, handlelength=1.4)  # the corner beside the peak is the empty one
        return
    ax.set_rlim(top - 40, top)
    ax.set_rticks(np.arange(top - 40, top + 1, 10)); ax.set_yticklabels([f"{d:g}" for d in np.arange(top - 40, top + 1, 10)])  # dB, named under the plot
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)  # the top of the dome at the top, positive angles to the right
    ax.set_thetamin(-90); ax.set_thetamax(90)  # half a circle: below the horizon nothing is measured
    ax.set_rlabel_position(-90)  # dB labels along the horizon
    ax.set_thetagrids(range(-90, 91, 15))
    ax.set_xlabel(f"Angle: degrees from the top along the cut,\n{where}.\n"
                  + "Radius: " + POWER_LABEL[0].lower() + POWER_LABEL[1:], fontsize=8)
    ax.legend(loc="center left", bbox_to_anchor=(1.12, 0.5), frameon=False)


# The pattern as a solid shape, the classic 3D view of a radiation pattern: every direction is drawn at a distance r
# from the origin, r = 1 at the peak and 0 at 40 dB below it. Only as far out as `theta_max`, the outermost node,
# since beyond it the pattern is a guess. Returns x, y, z of the surface and r
def lobe_surface(grid_theta, grid_phi, values, theta_max=90):
    keep = grid_theta[:, 0] <= theta_max  # the grid has one row per theta
    theta, phi, db = grid_theta[keep], grid_phi[keep], values[keep]
    r = np.clip(db - np.nanmax(db) + 40, 0, 40) / 40
    x, y, z = sph2cart(theta, phi)
    return r * x, r * y, r * z, r


# Draw that shape into a 3D axis, coloured by the same power, with a colour bar in dB below the peak
def plot_lobe(ax, grid_theta, grid_phi, values, theta_max=90, title=None):
    x, y, z, r = lobe_surface(grid_theta, grid_phi, values, theta_max)
    ax.plot_surface(x, y, z, facecolors=plt.cm.viridis(r), rstride=1, cstride=1, linewidth=0, shade=False)
    ax.set_box_aspect((1, 1, 0.6)); ax.set_xlim(-0.7, 0.7); ax.set_ylim(-0.7, 0.7); ax.set_zlim(0, 1)
    ax.set_xticklabels([]); ax.set_yticklabels([]); ax.set_zticklabels([])
    ax.set_xlabel("phi = 0"); ax.set_ylabel("phi = 90"); ax.set_zlabel("up")
    bar = plt.cm.ScalarMappable(cmap="viridis"); bar.set_clim(-40, 0)
    ax.figure.colorbar(bar, ax=ax, shrink=0.6, pad=0.12, label="dB below the peak")
    ax.set_title(title)

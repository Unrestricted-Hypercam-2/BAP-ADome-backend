# Step 5: the table and the four figures of the analysis, all from analysis/data/cases.csv (step 4).
#   python -m analysis.step5_figures
# Writes to analysis/figures: table_nodes.md, pattern.png, nodes.png, steering.png, slots.png
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analysis.advisor import BEAMWIDTH
from analysis.step4_run import NODES, reconstruct, setting
from backend.geom import sph2cart
from backend.synthetic import uniform_subset

OUT = Path("analysis/figures")
TARGET = {"width_pct": 10, "sidelobe_db": 1.5, "peak_db": 0.5}  # what we call accurate: our own choice, see step1_choices.md
NAME = {"width_pct": "beamwidth", "sidelobe_db": "sidelobe level", "peak_db": "peak level"}
COLOUR = {4: "#0072B2", 6: "#E69F00", 8: "#009E73", 10: "#CC79A7", 12: "#D55E00"}  # the five arrays the figures show (the table has all eight); Okabe-Ito colours
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})


DIRECTION_TARGET = 10  # beam direction within this many % of the beamwidth: reported next to the three targets, our own choice
KEYS = ["rmse_pct", *TARGET, "direction_pct"]


# The cases as columns, with the errors that are judged: the beamwidth error as the mean of the two cuts (a cut on
# which the beam does not come 3 dB down gives none), the peak error without its sign
def load(path="analysis/data/cases.csv"):
    c = np.genfromtxt(path, delimiter=",", names=True)
    with np.errstate(invalid="ignore"), __import__("warnings").catch_warnings():
        __import__("warnings").simplefilter("ignore")
        width = np.nanmean([c["width_along_pct"], c["width_across_pct"]], axis=0)
    return {"size": c["size"].astype(int), "nodes": c["nodes"].astype(int), "theta0": c["theta0"].astype(int), "phi0": c["phi0"].astype(int), "rmse_pct": c["rmse_pct"],
            "width_pct": width, "sidelobe_db": c["sidelobe_db"], "peak_db": np.abs(c["peak_db"]),
            "direction_pct": 100 * c["direction_deg"] / np.array([BEAMWIDTH[int(z)] for z in c["size"]])}  # the angle between the reconstructed and the true beam direction


# Mean of every error over the cases of each combination of the columns `by`: {combination: {error: mean}}
def means(c, by):
    labels = np.column_stack([c[k] for k in by])
    return {tuple(int(v) for v in u): {k: float(np.nanmean(c[k][(labels == u).all(axis=1)])) for k in KEYS} for u in np.unique(labels, axis=0)}


# Mean error per array size and number of nodes over all beam directions, turns and draws, and the table of the fewest
# nodes from which each target is met (at that number and at every larger one), per measure and for all three together
def table(c):
    m = means(c, ("size", "nodes"))
    sizes, nodes = sorted({s for s, _ in m}), sorted({n for _, n in m})

    def needed(size, keys):
        ok = [all(m[(size, n)][k] <= TARGET[k] for k in keys) for n in nodes]
        first = next((i for i in range(len(nodes)) if all(ok[i:])), None)
        return str(nodes[first]) if first is not None else f"more than {nodes[-1]}"

    lines = ["| Antenna | Half-power beamwidth | Nodes for the beamwidth (10 %) | for the peak level (0.5 dB) | for the sidelobe level (1.5 dB) | for all three | for the beam direction (10 % of the beamwidth) |",
             "|---|---|---|---|---|---|---|"]
    def direction(size):  # fewest nodes from which the beam direction stays within its target
        ok = [m[(size, n)]["direction_pct"] <= DIRECTION_TARGET for n in nodes]
        first = next((i for i in range(len(nodes)) if all(ok[i:])), None)
        return str(nodes[first]) if first is not None else f"more than {nodes[-1]}"
    for size in sizes:
        width = setting(size, 60, 0)["true_width"][0]
        lines.append(f"| {size}x{size} | {width:.1f}° | " + " | ".join(needed(size, k) for k in (["width_pct"], ["peak_db"], ["sidelobe_db"], list(TARGET))) + f" | {direction(size)} |")
    (OUT / "table_nodes.md").write_text("\n".join(lines) + "\n")
    with open(OUT / "table_means.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["size", "nodes", *KEYS])
        w.writerows([s, n, *(f"{m[(s, n)][k]:.3f}" for k in KEYS)] for s, n in sorted(m))
    print("\n".join(lines))
    return m


# The errors against the number of nodes, one line per antenna, the target as a dashed line
def figure_nodes(m):
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.6))
    panels = [("rmse_pct", "RMSE (% of the peak)"), ("width_pct", "Beamwidth error (%)"), ("sidelobe_db", "Sidelobe level error (dB)"), ("peak_db", "Peak level error (dB)")]
    for ax, (key, label) in zip(axes, panels):
        for size in COLOUR:
            ns = sorted(n for s, n in m if s == size)
            ax.plot(ns, [m[(size, n)][key] for n in ns], "o-", color=COLOUR[size], label=f"{size}x{size}", ms=4)
        if key in TARGET:
            ax.axhline(TARGET[key], color="0.4", ls="--", lw=1); ax.text(NODES[-1], TARGET[key], "target ", va="bottom", ha="right", color="0.3", fontsize=9, bbox=dict(fc="w", ec="none", pad=0.5, alpha=0.8))
        ax.set_xlabel("Number of nodes"); ax.set_ylabel(label); ax.set_ylim(bottom=0); ax.set_xticks([60, 200, 400, 747])
    axes[0].legend(title="Array", frameon=False, fontsize=9)
    fig.suptitle("Error against nodes", y=1.02); fig.subplots_adjust(wspace=0.3)
    fig.savefig(OUT / "nodes.png"); plt.close(fig)


# The errors against the steering angle at one number of nodes, both steering planes together
def figure_steering(c, nodes=300):
    g = means({k: v[c["nodes"] == nodes] for k, v in c.items()}, ("size", "theta0"))
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, key, label in zip(axes, ("width_pct", "sidelobe_db"), ("Beamwidth error (%)", "Sidelobe level error (dB)")):
        for size in COLOUR:
            angles = sorted(t for s, t in g if s == size)
            ax.plot(angles, [g[(size, t)][key] for t in angles], "o-", color=COLOUR[size], label=f"{size}x{size}", ms=4)
        ax.axhline(TARGET[key], color="0.4", ls="--", lw=1)
        ax.set_xlabel("Steering angle from the top (degrees)"); ax.set_ylabel(label); ax.set_ylim(bottom=0); ax.set_xticks([0, 30, 45, 60])
    axes[1].legend(title="Array", frameon=False, fontsize=9, loc="center left", bbox_to_anchor=(1.02, 0.5))
    fig.suptitle(f"Steered beams, {nodes} nodes", y=1.02); fig.subplots_adjust(wspace=0.3)
    fig.savefig(OUT / "steering.png"); plt.close(fig)


# True pattern, reconstruction and difference for one case, seen from above: the top of the dome in the middle,
# the antenna's plane at the edge
def figure_pattern(size=6, nodes=200, d=1, draw=0):
    s = setting(size, nodes, d)
    est, _ = reconstruct(s, draw)
    truth, est = s["truth_even"], est - est.max()
    th, ph = s["even"][:, 0], np.radians(s["even"][:, 1])
    x, y = th * np.cos(ph), th * np.sin(ph)
    diff = 100 * (10 ** (est / 10) - 10 ** (truth / 10))
    rmse = float(np.sqrt(np.mean(diff ** 2)))
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), layout="constrained")
    for ax, z, title in zip(axes[:2], (truth, est), ("True pattern", "Reconstruction")):
        im = ax.tricontourf(x, y, np.maximum(z, -30), levels=np.arange(-30, 1, 3), cmap="viridis")
        ax.set_title(title)
    fig.colorbar(im, ax=axes[1], label="Power (dB below the peak)", shrink=0.8)
    nt, nf = np.array([v for v in s["positions"].values() if v[0] <= 90]).T  # the nodes above the antenna's plane
    axes[1].plot(nt * np.cos(np.radians(nf)), nt * np.sin(np.radians(nf)), ".", color="white", ms=2.5)
    lim = np.ceil(np.abs(diff).max())
    im = axes[2].tricontourf(x, y, diff, levels=np.linspace(-lim, lim, 2 * int(lim) + 1), cmap="RdBu_r")
    axes[2].set_title("Difference")
    fig.colorbar(im, ax=axes[2], label="Difference in power (% of the peak)", shrink=0.8, format="%.0f")
    for ax in axes:
        for r in (30, 60, 90):
            ax.add_patch(plt.Circle((0, 0), r, fill=False, color="0.5", lw=0.5, ls=":"))
            ax.text(r * 0.707, -r * 0.707, f"{r}°", ha="left", va="top", fontsize=8, color="0.3" if r == 90 or ax is axes[2] else "w")
        ax.set_xlim(-98, 98); ax.set_ylim(-98, 98); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(OUT / "pattern.png"); plt.close(fig)
    return rmse


# The same case as a file for MATLAB (analysis/fig_pattern_3d.m draws it with patternCustom): the true pattern and the
# reconstruction in dB below their peaks on a regular grid of 3 degrees, each grid point taking the value of the
# nearest of the 20 000 even directions (at most about 0.7 degrees away)
def export_pattern(size=6, nodes=200, d=1, draw=0):
    from scipy.io import savemat
    from scipy.spatial import cKDTree
    s = setting(size, nodes, d)
    est, _ = reconstruct(s, draw)
    theta, phi = np.arange(0, 91, 3), np.arange(0, 361, 3)
    T, F = np.meshgrid(theta, phi)  # rows are phi, as patternCustom wants
    near = cKDTree(s["even_xyz"]).query(np.column_stack(sph2cart(T.ravel(), F.ravel())))[1].reshape(T.shape)
    savemat("analysis/data/pattern_case.mat", {"theta": theta, "phi": phi, "truth": s["truth_even"][near], "estimate": (est - est.max())[near],
                                               "size": size, "nodes": nodes})


# The slots of the dome seen from above, panel by panel, with the n filled ones dark, drawn on `ax`
def draw_slots(ax, n):
    from scipy.spatial import ConvexHull
    rows = list(csv.DictReader(open("config/slots_dome.csv")))
    slots = {int(r["pogo_id"]): (float(r["theta_deg"]), float(r["phi_deg"])) for r in rows}
    xy = {k: (t * np.cos(np.radians(p)), t * np.sin(np.radians(p))) for k, (t, p) in slots.items()}
    panels = {}
    for r in rows:
        panels.setdefault(r["panel"], []).append(int(r["pogo_id"]))
    chosen = uniform_subset(slots, n)
    for ids in panels.values():
        pts = np.array([xy[k] for k in ids])
        if pts[:, 0].max() - pts[:, 0].min() < 150:  # a panel that lies over the top or far round the back is not drawn as one outline
            hull = pts[ConvexHull(pts).vertices]
            ax.fill(hull[:, 0], hull[:, 1], facecolor="0.95", edgecolor="0.6", lw=0.8)
    if len(chosen) < len(slots):
        ax.plot(*np.array([xy[k] for k in slots if k not in chosen]).T, ".", color="0.7", ms=3, label="empty slot")
    ax.plot(*np.array([xy[k] for k in chosen]).T, "o", color="#0072B2", ms=4.5, label="slot with a node")
    ax.add_patch(plt.Circle((0, 0), 90, fill=False, color="k", lw=0.8, ls="--"))
    ax.plot([], [], "k--", lw=0.8, label="antenna's plane (90° from the top)")
    ax.set_aspect("equal"); ax.axis("off")


# The dome from above for two numbers of nodes
def figure_slots(counts=(100, 300)):
    fig, axes = plt.subplots(1, len(counts), figsize=(6.2 * len(counts), 6.2))
    for ax, n in zip(axes, counts):
        draw_slots(ax, n); ax.set_title(f"{n} nodes")
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, loc="lower center", ncol=3, fontsize=10)
    fig.suptitle("Slots of the dome", y=0.97)
    fig.savefig(OUT / "slots.png"); plt.close(fig)


if __name__ == "__main__":
    c = load()
    m = table(c)
    figure_nodes(m); figure_steering(c); figure_slots()
    print(f"pattern figure: RMSE {figure_pattern():.2f} %")
    export_pattern()

# The figures of the thesis, all in one style: no title and no text inside a plot, panels marked (a), (b), ..., one
# legend below the axes, 9 pt sans-serif at the printed width of 16 cm. What a figure shows is said in its caption
# and in the text. Drawn from the same data as the other steps.
#   python -m analysis.thesis_figures          # writes analysis/figures/thesis/*.pdf
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from scipy.io import loadmat

from analysis import step5_figures, step6_schemes, step10_rule, step12_error_budget
from analysis.advisor import BEAMWIDTH, TARGET, slots_to_fill
from analysis.advisor_page import dome
from analysis.layouts import SCHEMES
from analysis.measures import cut_beamwidth, cut_sidelobe_level, main_lobe
from analysis.step4_run import reconstruct, setting
from backend.positions import load_positions
from backend.synthetic import uniform_subset

OUT = Path("analysis/figures/thesis")
FULL = 6.3  # inches: the text width of the report
BLUE, ORANGE, GREEN, PINK, RED, SKY, GREY = "#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00", "#56B4E9", "0.45"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 9, "axes.labelsize": 9,
                     "axes.titlesize": 9, "legend.fontsize": 8.5, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.spines.top": False,
                     "axes.spines.right": False, "lines.linewidth": 1.3, "lines.markersize": 4, "savefig.bbox": "tight", "savefig.pad_inches": 0.03})


# Mark the panels (a), (b), ... and put the one legend of the figure below the axes
def finish(fig, axes, name, handles=None, labels=None, ncol=3, bottom=0.2):
    axes = np.atleast_1d(axes).ravel()
    if len(axes) > 1:
        for i, ax in enumerate(axes):
            ax.set_title(f"({chr(97 + i)})", loc="left")
    if handles is None:
        handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=ncol, frameon=False, bbox_to_anchor=(0.5, 0))
    fig.subplots_adjust(bottom=bottom)
    fig.savefig(OUT / f"{name}.pdf"); plt.close(fig)


def slots():
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.6))
    for ax, n in zip(axes, (100, 300)):
        step5_figures.draw_slots(ax, n)
        for line in ax.lines:  # the shared drawing is made for a larger figure
            line.set_markersize(0.45 * line.get_markersize())
    finish(fig, axes, "slots", bottom=0.1)


# The same number of nodes placed in four ways, seen from above: the slots of the panels and the three free placements
def placements(n=100):
    slots_all = load_positions("config/slots_dome.csv")
    reach = max(t for t, _ in slots_all.values())
    sets = [np.array([slots_all[k] for k in uniform_subset(slots_all, n)])] + [SCHEMES[k](n, reach) for k in ("fibonacci", "spiral", "igloo")]
    fig, axes = plt.subplots(1, 4, figsize=(FULL, 2.1))
    ring = np.radians(np.arange(361))
    for ax, pts in zip(axes, sets):
        ax.plot(90 * np.cos(ring), 90 * np.sin(ring), "--", color="k", lw=0.6, label="plane of the antenna")
        ax.plot(pts[:, 0] * np.cos(np.radians(pts[:, 1])), pts[:, 0] * np.sin(np.radians(pts[:, 1])), "o", color=BLUE, ms=1.8, label="node")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-120, 120); ax.set_ylim(-120, 120)
    finish(fig, axes, "placements", ncol=2, bottom=0.12)


def cut():
    angle = np.arange(-90, 90.25, 0.25)
    level = loadmat("analysis/data/true_patterns.mat")["cuts_8"][0, 0]
    level = level - level.max()
    width, lobe = cut_beamwidth(angle, level), main_lobe(angle, level)
    sidelobe = cut_sidelobe_level(angle, level, lobe)
    at = angle[angle > lobe[1]][np.argmax(level[angle > lobe[1]])]
    fig, ax = plt.subplots(figsize=(0.75 * FULL, 2.9))
    ax.axvspan(*lobe, color=BLUE, alpha=0.1, lw=0, label="main lobe")
    ax.plot(angle, np.maximum(level, -45), "k", label="pattern")
    ax.axhline(-3, color=RED, ls="--", lw=0.9, label="3 dB below the peak")
    ax.plot([-width / 2, width / 2], [-3, -3], "o", color=RED, label="half-power points")
    ax.plot([-at, at], [sidelobe, sidelobe], "s", color=GREEN, label="highest sidelobe")
    ax.axhline(-30, color=GREY, ls=":", lw=0.9, label="30 dB below the peak")
    ax.set_xlabel("Angle from the beam direction (degrees)"); ax.set_ylabel("Power (dB below the peak)")
    ax.set_xlim(-90, 90); ax.set_ylim(-40, 2); ax.set_xticks(range(-90, 91, 30))
    finish(fig, ax, "cut", ncol=3, bottom=0.3)


def pattern(size=6, nodes=200, d=1, draw=0):
    s = setting(size, nodes, d)
    est, _ = reconstruct(s, draw)
    truth, est = s["truth_even"], est - est.max()
    th, ph = s["even"][:, 0], np.radians(s["even"][:, 1])
    x, y = th * np.cos(ph), th * np.sin(ph)
    diff = 100 * (10 ** (est / 10) - 10 ** (truth / 10))
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.5), layout="constrained")
    for ax, z in zip(axes[:2], (truth, est)):
        im = ax.tricontourf(x, y, np.maximum(z, -30), levels=np.arange(-30, 1, 3), cmap="viridis")
    fig.colorbar(im, ax=axes[:2], label="Power (dB below the peak)", shrink=0.8, location="bottom", pad=0.04)
    nt, nf = np.array([v for v in s["positions"].values() if v[0] <= 90]).T
    axes[1].plot(nt * np.cos(np.radians(nf)), nt * np.sin(np.radians(nf)), ".", color="w", ms=2)
    lim = np.ceil(np.abs(diff).max())
    im = axes[2].tricontourf(x, y, diff, levels=np.linspace(-lim, lim, 2 * int(lim) + 1), cmap="RdBu_r")
    fig.colorbar(im, ax=axes[2], label="Difference (% of the peak)", shrink=0.8, location="bottom", pad=0.04, format="%.0f", ticks=np.arange(-12, 13, 6))
    for i, ax in enumerate(axes):
        for r in (30, 60, 90):
            ax.add_patch(plt.Circle((0, 0), r, fill=False, color="0.5", lw=0.4, ls=":"))
        ax.set_xlim(-93, 93); ax.set_ylim(-93, 93); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"({chr(97 + i)})", loc="left")
        for c in ax.collections:
            c.set_rasterized(True)
    fig.savefig(OUT / "pattern.pdf", dpi=300); plt.close(fig)


def errors():
    m = step12_error_budget.means()
    nodes = sorted({n for _, _, n in m})
    style = {"none": ("no node errors", "k", "o", "-"), "noise": ("noise 0.3 dB", SKY, "v", "-"), "channel": ("noise and channels 0.5 dB", GREEN, "s", "-"),
             "standard": ("noise, channels and nodes 2 dB", RED, "D", "-"), "double": ("all errors doubled", PINK, "^", "--")}
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 4.2), sharex=True)
    for row, (key, label) in enumerate((("width_pct", "Beamwidth error (%)"), ("sidelobe_db", "Sidelobe level error (dB)"))):
        for col, size in enumerate(step12_error_budget.SIZES):
            ax = axes[row, col]
            for name, (text, colour, mark, line) in style.items():
                ax.plot(nodes, [m[(name, size, n)][key] for n in nodes], line, color=colour, marker=mark, ms=3, label=text)
            ax.axhline(TARGET[key], color=GREY, ls=":", lw=0.9, label="target")
            ax.set_ylim(0, 3 * TARGET[key]); ax.set_xticks([60, 200, 400, 747])
            if row:
                ax.set_xlabel("Number of nodes")
            if not col:
                ax.set_ylabel(label)
    finish(fig, axes, "errors", ncol=3, bottom=0.2)


def rule():
    m = step10_rule.means()
    fig, ax = plt.subplots(figsize=(0.7 * FULL, 3.1))
    b = np.linspace(0, 38, 2)
    for key, colour, mark, text in (("width_pct", BLUE, "o", "beamwidth within 10 %"), ("sidelobe_db", RED, "s", "sidelobe level within 1.5 dB")):
        pts = {}
        for size in sorted(BEAMWIDTH):
            n = step10_rule.crossing(m, size, key)
            if n is not None and n != min(k for s, k in m if s == size):
                pts[size] = step10_rule.spacing(n)
        ratio = float(np.mean([pts[s] / BEAMWIDTH[s] for s in pts]))
        ax.plot([BEAMWIDTH[s] for s in pts], list(pts.values()), mark, color=colour, label=f"simulated, {text}")
        ax.plot(b, ratio * b, "-", color=colour, lw=0.9, label=f"{ratio:.2f} x beamwidth")
    ax.plot(b, step10_rule.NYQUIST * b, "k:", lw=0.9, label=f"sampling theorem, {step10_rule.NYQUIST:.2f} x beamwidth")
    ax.axhline(step10_rule.spacing(747), color=GREY, ls="--", lw=0.9, label="this dome, all 747 slots filled")
    ax.set_xlabel("Half-power beamwidth (degrees)"); ax.set_ylabel("Largest node spacing (degrees)"); ax.set_xlim(0, 38); ax.set_ylim(0, 28)
    finish(fig, ax, "rule", ncol=2, bottom=0.34)


def steering(nodes=300):
    c = step5_figures.load()
    g = step5_figures.means({k: v[c["nodes"] == nodes] for k, v in c.items()}, ("size", "theta0"))
    marks = {4: (BLUE, "o"), 6: (ORANGE, "s"), 8: (GREEN, "D"), 10: (PINK, "^"), 12: (RED, "v")}
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.7))
    for ax, key, label in zip(axes, ("width_pct", "sidelobe_db"), ("Beamwidth error (%)", "Sidelobe level error (dB)")):
        for size, (colour, mark) in marks.items():
            ax.plot([0, 30, 45, 60], [g[(size, t)][key] for t in (0, 30, 45, 60)], "-", color=colour, marker=mark, label=f"{size}x{size} array")
        ax.axhline(TARGET[key], color=GREY, ls=":", lw=0.9, label="target")
        ax.set_xlabel("Steering angle (degrees)"); ax.set_ylabel(label); ax.set_ylim(bottom=0); ax.set_xticks([0, 30, 45, 60])
    fig.subplots_adjust(wspace=0.3)
    finish(fig, axes, "steering", ncol=3, bottom=0.32)


def schemes():
    m = step6_schemes.means()
    style = {"slots": ("slots of the panels", "k", "o", "-"), "fibonacci": ("Fibonacci lattice", BLUE, "s", "--"), "spiral": ("spiral", ORANGE, "^", "--"), "igloo": ("igloo grid", GREEN, "D", "--")}
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 4.2), sharex=True)
    for row, (key, label) in enumerate((("width_pct", "Beamwidth error (%)"), ("sidelobe_db", "Sidelobe level error (dB)"))):
        for col, size in enumerate((6, 8, 10)):
            ax = axes[row, col]
            for name, (text, colour, mark, line) in style.items():
                nodes = sorted(n for s, z, n in m if s == name and z == size and 100 <= n <= 747)
                ax.plot(nodes, [m[(name, size, n)][key] for n in nodes], line, color=colour, marker=mark, ms=3, label=text)
            ax.axhline(TARGET[key], color=GREY, ls=":", lw=0.9, label="target")
            ax.set_ylim(bottom=0); ax.set_xticks([100, 300, 500, 747])
            if row:
                ax.set_xlabel("Number of nodes")
            if not col:
                ax.set_ylabel(label)
    finish(fig, axes, "schemes", ncol=5, bottom=0.17)


# What the advisor returns for 200 nodes: the dome seen from the side, the panels in grey and the slots to fill in blue
def advisor_dome(n=200, turn=-0.9, tilt=0.45):
    points, panels = dome(slots_to_fill(n))
    def spot(p):
        p = np.asarray(p, float)
        x, y = p[..., 0] * np.cos(turn) - p[..., 1] * np.sin(turn), p[..., 0] * np.sin(turn) + p[..., 1] * np.cos(turn)
        return x, p[..., 2] * np.cos(tilt) - y * np.sin(tilt), -y * np.cos(tilt) + p[..., 2] * np.sin(tilt)
    shapes = [spot(np.array(c)) for c in panels]
    depth = [float(np.mean(s[2])) for s in shapes]
    pts = np.array(points)
    px, py, _ = spot(pts[:, :3])
    fig, ax = plt.subplots(figsize=(0.55 * FULL, 2.9))
    ring = np.radians(np.arange(361))
    for near in (False, True):
        if near:
            rx, ry, _ = spot(np.column_stack([np.cos(ring), np.sin(ring), 0 * ring]))
            ax.plot(rx, ry, "--", color="k", lw=0.6, label="plane of the antenna")
            ax.plot(*spot(np.zeros(3))[:2], "s", color=RED, ms=4, label="antenna")
        for i in np.argsort(depth):
            if (depth[i] > 0) == near:
                ax.add_patch(Polygon(np.column_stack(shapes[i][:2]), facecolor="#eef1f4", edgecolor="#8a97a3", lw=0.6, alpha=0.95 if near else 0.3))
        side = np.array([(depth[int(p[4])] > 0) == near for p in points])
        for filled, colour, size, text in ((0, "0.6", 1.2, "empty slot"), (1, BLUE, 3.2, "slot with a node")):
            pick = side & (pts[:, 3] == filled)
            ax.plot(px[pick], py[pick], "o", color=colour, ms=size, alpha=1 if near else 0.3, label=text if near else None)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1.1, 1.1); ax.set_ylim(-0.75, 1.1)
    finish(fig, ax, "advisor_dome", ncol=2, bottom=0.14)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for figure in (slots, placements, cut, pattern, errors, rule, steering, schemes, advisor_dome):
        figure(); print("drawn:", figure.__name__)

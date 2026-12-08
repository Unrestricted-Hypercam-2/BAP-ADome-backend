# The figures of the thesis, all in one style: no title and no text inside a plot, panels marked (a), (b), ..., one
# legend below the axes, 9 pt sans-serif at the printed width of 16 cm. What a figure shows is said in its caption
# and in the text. Drawn from the tables of error_bands.py and comparisons.py (final layout, nodes within 90 degrees of the top).
#   python -m analysis.thesis_figures          # writes analysis/figures/thesis/*.pdf
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from scipy.io import loadmat
from scipy.spatial import ConvexHull

from analysis.advisor import BEAMWIDTH, COVERAGE, SLOTS, SPACING, TARGET, slots_to_fill
from analysis.advisor_page import dome
from analysis.measures import cut_beamwidth, lobes
from analysis.simulate import reconstruct, setting
from analysis.spacing_rule import spacing_deg

OUT = Path("analysis/figures/thesis")
FULL = 6.3  # inches: the text width of the report
BLUE, ORANGE, GREEN, PINK, RED, SKY, GREY = "#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00", "#56B4E9", "0.45"
FIVE = {"4": (BLUE, "o"), "6": (ORANGE, "s"), "8": (GREEN, "D"), "10": (PINK, "^"), "12": (RED, "v")}  # the arrays most figures show
NODES = [36, 100, 200, 400, 802]  # the ticks of a number-of-nodes axis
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


# The table of error_bands.py: {(antenna, nodes, coverage angle, error setting): {column: value}}
def bands():
    return {(r["size"], int(r["nodes"]), float(r["within"]), r["errors"]): {k: float(v) for k, v in r.items() if k not in ("size", "errors")} for r in csv.DictReader(open("analysis/figures/table_bands.csv"))}


# The table of comparisons.py: {(kind, variant, antenna, nodes): {column: value}}
def comparisons():
    return {(r["kind"], r["variant"], r["size"], int(r["nodes"])): {k: float(v) for k, v in r.items() if k not in ("kind", "variant", "size")} for r in csv.DictReader(open("analysis/figures/table_comparisons.csv"))}


# A number-of-nodes axis: logarithmic, with the tested numbers that fit as ticks
def node_axis(ax, ticks=NODES):
    ax.set_xscale("log"); ax.set_xticks(ticks); ax.set_xticklabels([str(n) for n in ticks]); ax.minorticks_off()


# The slots within the coverage angle seen from above, panel by panel, with the n that are filled
def draw_slots(ax, n):
    rows = [r for r in csv.DictReader(open(SLOTS)) if float(r["theta_deg"]) <= COVERAGE]
    xy = {int(r["pogo_id"]): (float(r["theta_deg"]) * np.cos(np.radians(float(r["phi_deg"]))), float(r["theta_deg"]) * np.sin(np.radians(float(r["phi_deg"])))) for r in rows}
    filled = slots_to_fill(n)
    for name in dict.fromkeys(r["panel"] for r in rows):
        pts = np.array([xy[int(r["pogo_id"])] for r in rows if r["panel"] == name])
        if len(pts) > 2:
            hull = pts[ConvexHull(pts).vertices]
            ax.fill(hull[:, 0], hull[:, 1], facecolor="0.95", edgecolor="0.6", lw=0.6)
    ax.plot(*np.array([v for k, v in xy.items() if k not in filled]).T, ".", color="0.7", ms=1.6, label="empty slot")
    ax.plot(*np.array([xy[k] for k in filled]).T, "o", color=BLUE, ms=2.4, label="slot with a node")
    ring = np.radians(np.arange(361))
    ax.plot(90 * np.cos(ring), 90 * np.sin(ring), "--", color="k", lw=0.6, label="plane of the antenna")
    ax.set_aspect("equal"); ax.axis("off")


def slots():
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.4))
    for ax, n in zip(axes, (100, 300)):
        draw_slots(ax, n)
    finish(fig, axes, "slots", bottom=0.1)


# The same number of nodes placed in four ways, seen from above: the slots of the panels and the three free placements
def placements(n=100):
    lay = np.load("analysis/data/layouts.npz")
    sets = [np.array(list(slots_to_fill(n).values()))] + [lay[f"{k}_{n}"] for k in ("fibonacci", "spiral", "igloo")]
    fig, axes = plt.subplots(1, 4, figsize=(FULL, 1.9))
    ring = np.radians(np.arange(361))
    for ax, pts in zip(axes, sets):
        ax.plot(90 * np.cos(ring), 90 * np.sin(ring), "--", color="k", lw=0.6, label="plane of the antenna")
        ax.plot(pts[:, 0] * np.cos(np.radians(pts[:, 1])), pts[:, 0] * np.sin(np.radians(pts[:, 1])), "o", color=BLUE, ms=1.8, label="node")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-95, 95); ax.set_ylim(-95, 95)
    finish(fig, axes, "placements", ncol=2, bottom=0.14)


# How the beamwidth and the first sidelobes are read from a cut: the 8x8 array pointing at the top
def cut():
    angle = np.arange(-90, 90.25, 0.25)
    level = loadmat("analysis/data/true_patterns.mat")["cuts_8"][0, 0]
    level = level - level.max()
    width, found = cut_beamwidth(angle, level), lobes(angle, level)
    first = [min((s for s in found["side"] if sign * (s[0] - found["main_at"]) > 0), key=lambda s: abs(s[0] - found["main_at"])) for sign in (-1, 1)]
    fig, ax = plt.subplots(figsize=(0.75 * FULL, 2.9))
    ax.plot(angle, np.maximum(level, -45), "k", label="pattern")
    ax.axhline(-3, color=RED, ls="--", lw=0.9, label="3 dB below the peak")
    ax.plot([found["main_at"] - width / 2, found["main_at"] + width / 2], [-3, -3], "o", color=RED, label="half-power points")
    ax.plot([s[0] for s in first], [s[1] for s in first], "s", color=GREEN, label="first sidelobes")
    ax.axhline(-30, color=GREY, ls=":", lw=0.9, label="30 dB below the peak")
    ax.set_xlabel("Angle from the beam direction (degrees)"); ax.set_ylabel("Power (dB below the peak)")
    ax.set_xlim(-90, 90); ax.set_ylim(-40, 2); ax.set_xticks(range(-90, 91, 30))
    finish(fig, ax, "cut", ncol=3, bottom=0.3)


# One reconstruction: the true pattern, the reconstruction with the nodes as white dots, and reconstruction minus truth
def pattern(size=6, nodes=200, d=1, draw=0):
    s = setting(size, nodes, d, within=COVERAGE)
    est, _ = reconstruct(s, draw)
    truth, est = s["truth_even"], est - est.max()
    th, ph = s["even"][:, 0], np.radians(s["even"][:, 1])
    x, y = th * np.cos(ph), th * np.sin(ph)
    diff = 100 * (10 ** (est / 10) - 10 ** (truth / 10))
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.5), layout="constrained")
    for ax, z in zip(axes[:2], (truth, est)):
        im = ax.tricontourf(x, y, np.maximum(z, -30), levels=np.arange(-30, 1, 3), cmap="viridis")
    fig.colorbar(im, ax=axes[:2], label="Power (dB below the peak)", shrink=0.8, location="bottom", pad=0.04)
    nt, nf = np.array(list(s["positions"].values())).T
    axes[1].plot(nt * np.cos(np.radians(nf)), nt * np.sin(np.radians(nf)), ".", color="w", ms=2)
    lim = np.ceil(np.abs(diff).max())
    im = axes[2].tricontourf(x, y, diff, levels=np.linspace(-lim, lim, 2 * int(lim) + 1), cmap="RdBu_r")
    fig.colorbar(im, ax=axes[2], label="Reconstructed minus true power (% of the peak)", shrink=0.8, location="bottom", pad=0.04, format="%.0f")
    for i, ax in enumerate(axes):
        for r in (30, 60, 90):
            ax.add_patch(plt.Circle((0, 0), r, fill=False, color="0.5", lw=0.4, ls=":"))
        ax.set_xlim(-93, 93); ax.set_ylim(-93, 93); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"({chr(97 + i)})", loc="left")
        for c in ax.collections:
            c.set_rasterized(True)
    fig.savefig(OUT / "pattern.pdf", dpi=300); plt.close(fig)
    lin = lambda v: 10 ** (np.asarray(v) / 10)
    return float(100 * np.sqrt(np.mean((lin(est) - lin(truth)) ** 2)))  # the RMSE of this one case, for the text


# Whether a row of the table has a value to draw: the first sidelobe error only where at least half of the first
# sidelobes are resolved, since it is the mean over the resolved ones
def shown(r, key):
    return not np.isnan(r[f"{key}_mean"]) and (key != "first_db" or r["first_db_failed"] <= 0.5)


# Every error against the number of nodes for five arrays: the mean as a line, and the band that eight in ten
# combinations of beam direction and turn of the antenna fall in. The last panel: the first sidelobes not resolved
def nodes():
    b = bands()
    panels = [("cut_width_pct", "Beamwidth error (%)", 10), ("peak_db", "Peak level error (dB)", 0.5), ("first_db", "First sidelobe level error (dB)", 1.5)]
    fig, axes = plt.subplots(2, 2, figsize=(FULL, 4.6))
    for ax, (key, label, target) in zip(axes.ravel(), panels):
        for size, (colour, mark) in FIVE.items():
            pts = sorted((n, r) for (s, n, w, e), r in b.items() if s == size and w == COVERAGE and e == "standard" and shown(r, key))
            n = [p[0] for p in pts]
            ax.fill_between(n, [p[1][f"{key}_low"] for p in pts], [p[1][f"{key}_high"] for p in pts], color=colour, alpha=0.18, lw=0)
            ax.plot(n, [p[1][f"{key}_mean"] for p in pts], "-", color=colour, marker=mark, ms=3, label=f"{size}x{size} array")
        ax.axhline(target, color=GREY, ls=":", lw=0.9, label="target")
        ax.set_yscale("log"); node_axis(ax); ax.set_ylabel(label)
    ax = axes[1, 1]
    for size, (colour, mark) in FIVE.items():
        pts = sorted((n, r["first_db_failed"]) for (s, n, w, e), r in b.items() if s == size and w == COVERAGE and e == "standard")
        ax.plot([p[0] for p in pts], [100 * p[1] for p in pts], "-", color=colour, marker=mark, ms=3)
    node_axis(ax); ax.set_ylabel("First sidelobes not resolved (%)"); ax.set_ylim(0, 100)
    for ax in axes[1]:
        ax.set_xlabel("Number of nodes")
    fig.subplots_adjust(wspace=0.32, hspace=0.25)
    finish(fig, axes, "nodes", ncol=6, bottom=0.14)


# The sampling apart from the node errors: beamwidth and first sidelobe error for the error settings, three arrays
def errors():
    b, c = bands(), comparisons() if Path("analysis/figures/table_comparisons.csv").exists() else {}
    style = {"none": ("no node errors", "k", "o", "-"), "noise": ("noise 0.3 dB", SKY, "v", "-"), "channel": ("noise and channels 0.5 dB", GREEN, "s", "-"),
             "standard": ("noise, channels and nodes 2 dB", RED, "D", "-"), "double": ("all errors doubled", PINK, "^", "--")}
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 4.2), sharex=True)
    for row, (key, other, label, target) in enumerate((("cut_width_pct", "width_pct", "Beamwidth error (%)", 10), ("first_db", "first_db", "First sidelobe level error (dB)", 1.5))):
        for col, size in enumerate(("4", "6", "8")):
            ax = axes[row, col]
            for name, (text, colour, mark, line) in style.items():
                pts = sorted((n, r[f"{key}_mean"]) for (s, n, w, e), r in b.items() if s == size and w == COVERAGE and e == name and n >= 100)
                pts = pts or sorted((n, r[other]) for (k, v, s, n), r in c.items() if k == "errors" and v == name and s == size)
                if pts:
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], line, color=colour, marker=mark, ms=3, label=text)
            ax.axhline(target, color=GREY, ls=":", lw=0.9, label="target")
            ax.set_ylim(0, 3 * target); node_axis(ax, [100, 200, 400, 802])
            if row:
                ax.set_xlabel("Number of nodes")
            if not col:
                ax.set_ylabel(label)
    finish(fig, axes, "errors", ncol=3, bottom=0.2)


# The rule: the same errors against the node spacing in beamwidths, all ten arrays. The curves fall together
def rule():
    b = bands()
    sizes = sorted(BEAMWIDTH)
    colours = plt.cm.viridis(np.linspace(0, 0.92, len(sizes)))
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.0))
    for ax, key, label, target, ratio in zip(axes, ("cut_width_pct", "first_db"), ("Beamwidth error (%)", "First sidelobe level error (dB)"), (10, 1.5), (SPACING["width_pct"], SPACING["sidelobe_db"])):
        for size, colour in zip(sizes, colours):
            pts = sorted((spacing_deg(n, COVERAGE) / BEAMWIDTH[size], r[f"{key}_mean"]) for (s, n, w, e), r in b.items() if s == str(size) and w == COVERAGE and e == "standard" and shown(r, key))
            ax.plot([p[0] for p in pts], [p[1] for p in pts], "-", color=colour, marker="o", ms=2.5, lw=1, label=f"{size}x{size}")
        ax.axhline(target, color=GREY, ls=":", lw=0.9); ax.axvline(ratio, color="k", ls="--", lw=0.9)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.12, 3); ax.set_xticks([0.2, 0.5, 1, 2]); ax.set_xticklabels(["0.2", "0.5", "1", "2"]); ax.minorticks_off()
        ax.set_xlabel("Node spacing / half-power beamwidth"); ax.set_ylabel(label)
    fig.subplots_adjust(wspace=0.3)
    finish(fig, axes, "rule", ncol=5, bottom=0.3)


# The beam directions apart with every slot filled: along the side of the array (solid) and along its diagonal (dashed).
# With fewer nodes the differences between beam directions come from which slots are filled, not from the steering
def steering(n=802):
    c = comparisons()
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.7))
    for ax, key, label, target in zip(axes, ("width_pct", "first_db"), ("Beamwidth error (%)", "First sidelobe level error (dB)"), (10, 1.5)):
        for size, (colour, mark) in FIVE.items():
            for phi0, thetas, line in ((0, (0, 5, 10, 30, 45, 60), "-"), (45, (30, 45, 60), "--")):
                ax.plot(thetas, [c[("steering", f"{t}_{phi0}", size, n)][key] for t in thetas], line, color=colour, marker=mark, ms=3, label=f"{size}x{size} array" if not phi0 else None)
        ax.axhline(target, color=GREY, ls=":", lw=0.9, label="target")
        ax.set_xlabel("Steering angle from the top (degrees)"); ax.set_ylabel(label); ax.set_ylim(bottom=0); ax.set_xticks([0, 10, 30, 45, 60])
    fig.subplots_adjust(wspace=0.3)
    finish(fig, axes, "steering", ncol=3, bottom=0.32)


# Nodes within 60 degrees against nodes within 90, for the beams steered up to 30 degrees, scored within 60 degrees
# for both: against the number of nodes, and against the nodes per steradian of the covered part
def coverage():
    c = comparisons()
    marks = {"4": (BLUE, "o"), "8": (GREEN, "D"), "12": (RED, "v")}
    sr = {"60": 2 * np.pi * (1 - np.cos(np.radians(60))), "90": 2 * np.pi}
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.8))
    for ax, per_sr in zip(axes, (False, True)):
        for size, (colour, mark) in marks.items():
            for variant, line in (("90", "-"), ("60", "--")):
                pts = sorted((n, r["rmse60_pct"]) for (k, v, s, n), r in c.items() if k == "coverage" and v == variant and s == size)
                ax.plot([p[0] / (sr[variant] if per_sr else 1) for p in pts], [p[1] for p in pts], line, color=colour, marker=mark, ms=3, mfc=colour if variant == "90" else "w",
                        label=f"{size}x{size} array, nodes within {variant} degrees")
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_ylabel("RMSE within 60 degrees (% of the peak)")
        ax.set_xlabel("Nodes per steradian" if per_sr else "Number of nodes")
    node_axis(axes[0])
    fig.subplots_adjust(wspace=0.3)
    finish(fig, axes, "coverage", ncol=2, bottom=0.36)


# The slots of the panels against three free placements of as many nodes
def schemes():
    c = comparisons()
    style = {"slots": ("slots of the panels", "k", "o", "-"), "fibonacci": ("Fibonacci lattice", BLUE, "s", "--"), "spiral": ("spiral", ORANGE, "^", "--"), "igloo": ("igloo grid", GREEN, "D", "--")}
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 4.2), sharex=True)
    for row, (key, label, target) in enumerate((("width_pct", "Beamwidth error (%)", 10), ("first_db", "First sidelobe level error (dB)", 1.5))):
        for col, size in enumerate(("6", "8", "10")):
            ax = axes[row, col]
            for name, (text, colour, mark, line) in style.items():
                pts = sorted((n, r[key]) for (k, v, s, n), r in c.items() if k == "placements" and v == name and s == size)
                ax.plot([p[0] for p in pts], [p[1] for p in pts], line, color=colour, marker=mark, ms=3, label=text)
            ax.axhline(target, color=GREY, ls=":", lw=0.9, label="target")
            ax.set_ylim(bottom=0); node_axis(ax, [100, 200, 400, 802])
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


# The figures below show the test antennas, the beam directions and cuts, a reconstructed cut against the true one,
# the slots near the top and the pattern at the dome's radius. They read the files of true_patterns.m, directions.py,
# near_field.m and the kept cuts of simulate.py
def patterns(cache={}):
    return cache.setdefault("p", loadmat("analysis/data/true_patterns.mat"))


def points(cache={}):
    return cache.setdefault("p", loadmat("analysis/data/points.mat"))


flat = lambda th, ph: (th * np.cos(np.radians(ph)), th * np.sin(np.radians(ph)))  # the dome seen from above: theta as radius

def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", dpi=300); plt.close(fig)
def mark(axes):
    for i, ax in enumerate(np.ravel(axes)): ax.set_title(f"({chr(97 + i)})", loc="left")
def disc(ax, rings=(30, 60, 90)):
    for r in rings: ax.add_patch(plt.Circle((0, 0), r, fill=False, color="0.5", lw=0.4, ls=":"))
    ax.set_xlim(-93, 93); ax.set_ylim(-93, 93); ax.set_aspect("equal"); ax.axis("off")
def top_view(ax, size, d=0, floor=-30):
    z = patterns()[f"even_{size}"][:, d]; z = z - z.max(); x, y = flat(points()["even"][:, 0], points()["even"][:, 1])
    im = ax.tricontourf(x, y, np.maximum(z, floor), levels=np.arange(floor, 1, 3), cmap="viridis")
    for c in ax.collections: c.set_rasterized(True)
    disc(ax); return im

# 1. The test antennas: their true patterns seen from above, beam at the top (section 4.5)
def antennas():
    which = ["3", "6", "12", "rect4x8", "taylor8x8_30", "horn", "patch"]
    fig, axes = plt.subplots(2, 4, figsize=(FULL, 3.6), layout="constrained")
    for ax, s in zip(axes.ravel(), which): im = top_view(ax, s)
    im = top_view(axes.ravel()[7], "8", d=5)  # one steered beam: 45 degrees along the diagonal
    mark(axes); fig.colorbar(im, ax=axes, label="Power (dB below the peak)", shrink=0.5, location="bottom", pad=0.03, aspect=40)
    save(fig, "antennas")

# 2. The same antennas on a cut through the beam: beamwidths and sidelobe levels at a glance (section 4.5)
def antenna_cuts():
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.7), sharey=True)
    cut = lambda s, c=0: np.maximum(patterns()[f"cuts_{s}"][0, c] - np.nanmax(patterns()[f"cuts_{s}"][0, c]), -60)
    for s, col, ls in (("3", BLUE, "-"), ("6", ORANGE, "-"), ("12", RED, "-"), ("horn", GREEN, "--"), ("patch", "k", ":")):
        axes[0].plot(np.arange(-90, 90.25, 0.25), cut(s), color=col, ls=ls, label={"horn": "horn", "patch": "patch"}.get(s, f"{s}x{s} array"))
    for s, col, ls in (("8", "k", "-"), ("taylor8x8_20", SKY, "-"), ("taylor8x8", PINK, "-"), ("taylor8x8_30", GREEN, "-")):
        axes[1].plot(np.arange(-90, 90.25, 0.25), cut(s), color=col, ls=ls, label={"8": "8x8 array, fed evenly", "taylor8x8_20": "8x8, tapered to -20 dB", "taylor8x8": "8x8, tapered to -25 dB", "taylor8x8_30": "8x8, tapered to -30 dB"}[s])
    for ax in axes:
        ax.set_xlim(-90, 90); ax.set_ylim(-45, 2); ax.set_xticks(range(-90, 91, 30)); ax.set_xlabel("Angle from the beam direction (degrees)")
    axes[0].set_ylabel("Power (dB below the peak)"); mark(axes)
    h = [l for ax in axes for l in ax.get_lines()]; fig.legend(h, [l.get_label() for l in h], loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0)); fig.subplots_adjust(bottom=0.36, wspace=0.08)
    save(fig, "antenna_cuts")

# 3. True against reconstructed cut: what an error of the beamwidth or of a sidelobe looks like (section 5.2 or 4.3)
def cut_reconstructed(size="8", d=1, c=1, counts=(200, 400, 802)):
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.6), sharey=True)
    t = patterns()[f"cuts_{size}"][d, c]; t = t - np.nanmax(patterns()[f"cuts_{size}"][d])
    for ax, n in zip(axes, counts):
        z = np.load(Path("analysis/data/cuts") / f"slots_{size}_{n}_90_standard_0.npz"); rows = z["rows"]
        pick = np.flatnonzero((rows[:, 0] == points()["directions"][d, 0]) & (rows[:, 1] == points()["directions"][d, 1]) & (rows[:, 3] == 0))  # one draw per turn of the antenna
        for k, i in enumerate(pick): ax.plot(np.arange(-90, 90.25, 0.25), np.maximum(z["cuts"][i, c], -45), color=SKY, lw=0.7, label="reconstructions, one per turn of the antenna" if k == 0 else None)
        ax.plot(np.arange(-90, 90.25, 0.25), np.maximum(t, -45), "k", lw=1.3, label="true pattern")
        ax.axhline(-3, color=RED, ls="--", lw=0.8, label="3 dB below the peak")
        ax.set_xlim(-60, 60); ax.set_ylim(-35, 2); ax.set_xticks(range(-60, 61, 30))
    axes[1].set_xlabel("Angle from the beam direction (degrees)"); axes[0].set_ylabel("Power (dB below the true peak)"); mark(axes)
    h, l = axes[0].get_legend_handles_labels(); fig.legend(h[::-1], l[::-1], loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0)); fig.subplots_adjust(bottom=0.27, wspace=0.08)
    save(fig, "cut_reconstructed")

# 4. The beam directions of the study and the two cuts through one beam (section 4.5 / 4.3)
def directions(size="8", d=5):
    fig, axes = plt.subplots(1, 2, figsize=(0.8 * FULL, 2.9), layout="constrained")
    ax = axes[0]; disc(ax)
    side = points()["directions"][points()["directions"][:, 1] == 0]; diag = points()["directions"][points()["directions"][:, 1] == 45]
    ax.plot(*flat(side[:, 0], side[:, 1]), "o", color=BLUE, ms=5, label="beam direction along the side of the array")
    ax.plot(*flat(diag[:, 0], diag[:, 1]), "D", color=RED, ms=4.5, label="beam direction along its diagonal")
    for t in points()["turns"].ravel()[[4, 8, 12, 15]]:  # the same beam for some turns of the antenna
        ax.plot(*flat(np.array([45.0]), np.array([t])), "o", mfc="none", color=BLUE, ms=5, mew=0.7)
    ax.plot([], [], "o", mfc="none", color=BLUE, ms=5, mew=0.7, label="one beam for other turns of the antenna")
    ax = axes[1]; im = top_view(ax, size, d)
    for c, ls, lab in ((0, "-", "cut along the steering plane"), (1, "--", "cut across it")):
        tp = points()["cuts"][d, c]; ok = ~np.isnan(tp[:, 0]); ax.plot(*flat(tp[ok, 0], tp[ok, 1]), color="w", ls=ls, lw=1.1)
        axes[0].plot([], [], color="k", ls=ls, lw=1.1, label=lab)
    mark(axes); fig.colorbar(im, ax=axes[1], label="Power (dB below the peak)", shrink=0.8, location="bottom", pad=0.04)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False)
    save(fig, "directions")

# 5. The slots near the top: the seams between panels and the ring without slots, with the first sidelobe of a 10x10 beam (section 5.8)
def geometry():
    rows = list(csv.DictReader(open("config/slots_dome_1107.csv"))); th = np.array([float(r["theta_deg"]) for r in rows]); ph = np.array([float(r["phi_deg"]) for r in rows]); keep = th <= 90
    xyz = np.column_stack([np.sin(np.radians(th)) * np.cos(np.radians(ph)), np.sin(np.radians(th)) * np.sin(np.radians(ph)), np.cos(np.radians(th))])
    d = np.degrees(np.arccos(np.clip(xyz @ xyz.T, -1, 1))); np.fill_diagonal(d, 999); edge = (d < 1.15 * 4.84).sum(1) < 6
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.9), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]; disc(ax, rings=(90,))
    ax.add_patch(plt.Circle((0, 0), 20.4, color=ORANGE, alpha=0.35, lw=0)); ax.add_patch(plt.Circle((0, 0), 14.7, color="w", lw=0))
    ax.plot(*flat(th[keep & ~edge], ph[keep & ~edge]), ".", color=GREY, ms=2.2, label="slot inside a panel")
    ax.plot(*flat(th[keep & edge], ph[keep & edge]), ".", color=BLUE, ms=2.2, label="slot at the edge of a panel")
    ax.add_patch(plt.Circle((0, 0), 16.8, fill=False, color=RED, lw=0.9, ls="--"))
    ax = axes[1]; step = 2.5; bins = np.arange(0, 90 + step, step); count = np.histogram(th[keep], bins)[0]
    even = keep.sum() * (np.cos(np.radians(bins[:-1])) - np.cos(np.radians(bins[1:]))) / (1 - np.cos(np.radians(88.0)))
    ax.bar(bins[:-1], count, width=step, align="edge", color=BLUE, alpha=0.8, lw=0, label="slots per 2.5 degrees of angle from the top")
    ax.step(bins, np.append(even, even[-1]), where="post", color="k", lw=1.0, label="the same number spread evenly")
    ax.axvspan(14.7, 20.4, color=ORANGE, alpha=0.35, lw=0, label="ring without slots")
    ax.axvline(16.8, color=RED, ls="--", lw=0.9, label="first sidelobe of a 10x10 beam at the top")
    ax.set_xlabel("Angle from the top (degrees)"); ax.set_ylabel("Number of slots"); ax.set_xlim(0, 90); ax.set_xticks(range(0, 91, 15))
    mark(axes); h = [*axes[0].get_legend_handles_labels()[0], *axes[1].get_legend_handles_labels()[0]]
    fig.legend(h, [x.get_label() for x in h], loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0), markerscale=3); fig.subplots_adjust(bottom=0.36, wspace=0.25)
    save(fig, "geometry")

# 6. Far field against the pattern at the radius of the dome, around the first nulls (section 5.10)
def near_field():
    near = loadmat("analysis/data/near_field.mat"); fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.5), sharey=True)
    for ax, s in zip(axes, ("8", "12")):
        f, n = patterns()[f"cuts_{s}"][0, 0], near[f"cuts_{s}"][0, 0]
        ax.plot(np.arange(-90, 90.25, 0.25), np.maximum(f - f.max(), -60), "k", label="far field"); ax.plot(np.arange(-90, 90.25, 0.25), np.maximum(n - f.max(), -60), color=RED, ls="--", label="at the radius of the dome (78.5 cm)")
        ax.set_xlim(-40, 40); ax.set_ylim(-50, 2); ax.set_xlabel("Angle from the beam direction (degrees)")
    axes[0].set_ylabel("Power (dB below the far-field peak)"); mark(axes)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0)); fig.subplots_adjust(bottom=0.27, wspace=0.08)
    save(fig, "near_field")


if __name__ == "__main__":
    import sys
    OUT.mkdir(parents=True, exist_ok=True)
    figures = (slots, placements, cut, pattern, nodes, errors, rule, steering, coverage, schemes, advisor_dome, antennas, antenna_cuts, cut_reconstructed, directions, geometry, near_field)
    for figure in figures:
        if not sys.argv[1:] or figure.__name__ in sys.argv[1:]:  # all of them, or the ones named
            print("drawn:", figure.__name__, figure() or "")

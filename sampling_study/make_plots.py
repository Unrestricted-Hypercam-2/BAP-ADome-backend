# The figures of the thesis, in one style. Every figure is drawn at its printed size (16 cm wide, or a stated share of
# it) with 8 pt text and no tight bounding box, so nothing is rescaled in the report. At most three emphasised series
# per panel: more are split over panels, with the others as thin grey lines. A colour always means the same array;
# black is the dome as designed, grey a reference, dashed with open markers a variant.
#   python -m sampling_study.make_plots            # writes plots/*.png and plots/pdf/*.pdf
#   python -m sampling_study.make_plots nodes rule  # only the figures named
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.io import loadmat
from scipy.spatial import ConvexHull

from sampling_study.advisor import BEAMWIDTH, COVERAGE, SLOTS, SPACING, slots_to_fill
from sampling_study.pattern_measures import cut_beamwidth, lobes
from sampling_study.simulate_measurements import reconstruct, setting
from sampling_study.node_spacing_rule import spacing_deg

OUT = Path("plots")  # PNG, and the PDF of each in plots/pdf for the report; not kept in git
FULL = 6.3  # inches: 16 cm, the text width of the report
ARRAY = {"4": "#0072B2", "6": "#E69F00", "8": "#009E73", "10": "#CC79A7", "12": "#D55E00"}  # Okabe-Ito; the same array has the same colour in every figure
THESIS = ("4", "6", "8", "10")  # the arrays the thesis shows: up to 10 x 10 (11 x 11 and 12 x 12 stay in the data and the advisor)
RULE = {"width_pct": 0.70, "sidelobe_db": 0.54}  # the ratios over the 3 x 3 to 10 x 10 arrays, as in the thesis (the advisor's SPACING also uses 11 and 12)
CONTEXT, GREY = "0.75", "0.5"
ANGLE = np.arange(-90, 90.25, 0.25)
POWER = "Power relative to the peak (dB)"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 8, "axes.labelsize": 8,
                     "axes.titlesize": 8, "legend.fontsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "lines.linewidth": 1.5,
                     "lines.markersize": 3.5, "figure.constrained_layout.use": True})


# The table of errors_vs_number_of_nodes.py: {(antenna, nodes, coverage angle, error setting): {column: value}}
def bands():
    return {(r["size"], int(r["nodes"]), float(r["within"]), r["errors"]): {k: float(v) for k, v in r.items() if k not in ("size", "errors")} for r in csv.DictReader(open("config/advisor_table.csv"))}


# The table of summary_of_comparisons.py: {(kind, variant, antenna, nodes): {column: value}}
def comparisons():
    return {(r["kind"], r["variant"], r["size"], int(r["nodes"])): {k: float(v) for k, v in r.items() if k not in ("kind", "variant", "size")} for r in csv.DictReader(open("sampling_study/results/summary_of_comparisons.csv"))}


def patterns(cache={}):
    return cache.setdefault("p", loadmat("sampling_study/data/true_patterns.mat"))


def points(cache={}):
    return cache.setdefault("p", loadmat("sampling_study/data/points.mat"))


# A logarithmic axis with plain numbers at the given ticks
def log_axis(axis, ticks):
    axis.set_major_locator(FixedLocator(ticks)); axis.set_minor_locator(NullLocator()); axis.set_ticklabels([f"{t:g}" for t in ticks])


# Panel label (a), (b), ... with an optional name, at the top left outside the axes
def label(ax, i, text=""):
    ax.set_title(f"({chr(97 + i)}) {text}".strip(), loc="left", pad=3)


# A target named in the right margin of the last panel of a row
def name_target(ax, value, text):
    ax.annotate(text, (1, value), xycoords=("axes fraction", "data"), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7.5)


def save(fig, name):
    fig.savefig(OUT / "pdf" / f"{name}.pdf", dpi=300); fig.savefig(OUT / f"{name}.png", dpi=200); plt.close(fig)


# The dome seen from above: the angle from the top as the radius
def flat(theta, phi):
    return theta * np.cos(np.radians(phi)), theta * np.sin(np.radians(phi))


def disc(ax, rings=(30, 60, 90), limit=93):
    for r in rings:
        ax.add_patch(plt.Circle((0, 0), r, fill=False, color=GREY, lw=0.4, ls=":"))
    ax.set_xlim(-limit, limit); ax.set_ylim(-limit, limit); ax.set_aspect("equal"); ax.axis("off")


# A true pattern seen from above, in dB below its peak
def top_view(ax, size, d=0, floor=-30):
    z = patterns()[f"even_{size}"][:, d]; z = z - z.max()
    x, y = flat(points()["even"][:, 0], points()["even"][:, 1])
    im = ax.tricontourf(x, y, np.maximum(z, floor), levels=np.arange(floor, 1, 3), cmap="viridis")
    for c in ax.collections:
        c.set_rasterized(True)
    disc(ax); return im


# The slots within the coverage angle, panel by panel, with the n that are filled
def slots():
    rows = [r for r in csv.DictReader(open(SLOTS)) if float(r["theta_deg"]) <= COVERAGE]
    xy = {int(r["pogo_id"]): flat(float(r["theta_deg"]), float(r["phi_deg"])) for r in rows}
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.2))
    ring = np.radians(np.arange(361))
    for i, (ax, n) in enumerate(zip(axes, (100, 300))):
        filled = slots_to_fill(n)
        for name in dict.fromkeys(r["panel"] for r in rows):
            pts = np.array([xy[int(r["pogo_id"])] for r in rows if r["panel"] == name])
            if len(pts) > 2:
                hull = pts[ConvexHull(pts).vertices]; ax.fill(hull[:, 0], hull[:, 1], facecolor="w", edgecolor="0.6", lw=0.5)
        ax.plot(*np.array([v for k, v in xy.items() if k not in filled]).T, ".", color=GREY, ms=2, label="empty slot")
        ax.plot(*np.array([xy[k] for k in filled]).T, "o", color="k", ms=2.6, label="slot with a node")
        ax.plot(90 * np.cos(ring), 90 * np.sin(ring), "--", color="k", lw=0.6)
        ax.set_aspect("equal"); ax.axis("off"); label(ax, i, f"{n} nodes")
    axes[0].legend(frameon=False, loc="lower center", bbox_to_anchor=(1.03, -0.07), ncol=2, markerscale=1.6, columnspacing=1.5)
    save(fig, "nodes_on_the_panels")


# The same number of nodes placed in four ways: the slots of the panels and the three free placements
def placements(n=100):
    lay = np.load("sampling_study/data/layouts.npz")
    sets = [np.array(list(slots_to_fill(n).values()))] + [lay[f"{k}_{n}"] for k in ("fibonacci", "spiral", "igloo")]
    fig, axes = plt.subplots(1, 4, figsize=(FULL, 1.75))
    ring = np.radians(np.arange(361))
    for i, (ax, pts, name) in enumerate(zip(axes, sets, ("slots of the panels", "Fibonacci lattice", "spiral", "igloo grid"))):
        ax.plot(90 * np.cos(ring), 90 * np.sin(ring), "--", color="k", lw=0.6)
        ax.plot(*flat(pts[:, 0], pts[:, 1]), "o", color="k", ms=1.8)
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-93, 93); ax.set_ylim(-93, 93); label(ax, i, name)
    save(fig, "placement_schemes")


# How the beamwidth and the first sidelobes are read from a cut: the 8x8 array pointing at the top
def cut():
    level = patterns()["cuts_8"][0, 0]; level = level - level.max()
    width, found = cut_beamwidth(ANGLE, level), lobes(ANGLE, level)
    first = [min((s for s in found["side"] if sign * (s[0] - found["main_at"]) > 0), key=lambda s: abs(s[0] - found["main_at"])) for sign in (-1, 1)]
    fig, ax = plt.subplots(figsize=(0.75 * FULL, 2.1))
    ax.plot(ANGLE, np.maximum(level, -45), "k")
    ax.axhline(-3, color="k", ls=":", lw=0.8); ax.axhline(-30, color="k", ls=":", lw=0.8)
    ax.plot([found["main_at"] - width / 2, found["main_at"] + width / 2], [-3, -3], "o", color=ARRAY["12"], ms=4)
    ax.plot([s[0] for s in first], [s[1] for s in first], "o", color=ARRAY["4"], ms=4)
    note = dict(textcoords="offset points", fontsize=7.5, va="center")
    name_target(ax, -3, "3 dB below\nthe peak")
    ax.annotate("half-power points: HPBW", (width / 2, -3), xytext=(8, -7), color=ARRAY["12"], **note)
    ax.annotate("first sidelobes", first[1], xytext=(8, 4), color=ARRAY["4"], **note)
    name_target(ax, -30, "30 dB below:\nlowest sidelobe\nthat is judged")
    ax.set_xlabel("Angle from the beam direction (°)"); ax.set_ylabel(POWER); ax.set_xlim(-90, 90); ax.set_ylim(-40, 2); ax.set_xticks(range(-90, 91, 30))
    save(fig, "beamwidth_and_sidelobe_definition")


# The test antennas on a cut through the beam (half of it, the cuts are symmetric): the range of beamwidths, and the
# 8x8 array fed evenly against the three tapers
def antenna_cuts():
    half = ANGLE >= 0
    level = lambda s: np.maximum(patterns()[f"cuts_{s}"][0, 0] - np.nanmax(patterns()[f"cuts_{s}"][0, 0]), -60)[half]
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.4), sharey=True)
    for s, style, text in (("4", dict(color=ARRAY["4"]), "4 × 4"), ("8", dict(color=ARRAY["8"]), "8 × 8"), ("10", dict(color=ARRAY["10"]), "10 × 10"),
                           ("horn", dict(color=GREY, ls="--", lw=1.0), "horn"), ("patch", dict(color=GREY, ls=":", lw=1.0), "patch")):
        axes[0].plot(ANGLE[half], level(s), label=text, **style)
    for s, shade, text in (("8", "k", "uniform"), ("taylor8x8_20", "#9ecae1", "taper −20 dB"), ("taylor8x8", "#4292c6", "taper −25 dB"), ("taylor8x8_30", "#084594", "taper −30 dB")):
        axes[1].plot(ANGLE[half], level(s), color=shade, label=text)
    for ax in axes:
        ax.legend(frameon=False, loc="upper right", fontsize=7.5, handlelength=1.8, borderaxespad=0, labelspacing=0.25)
    for i, (ax, text) in enumerate(zip(axes, ("square arrays, horn and patch", "8 × 8 array, uniform and with a taper"))):
        ax.set_xlim(0, 90); ax.set_ylim(-40, 8); ax.set_yticks(range(-40, 1, 10)); ax.set_xticks(range(0, 91, 15)); ax.set_xlabel("Angle from the beam direction (°)"); label(ax, i, text)
    axes[0].set_ylabel(POWER)
    save(fig, "test_antenna_cuts")


# The nine beam directions, and the two cuts through one steered beam
def directions(size="8", d=5):
    fig, axes = plt.subplots(1, 2, figsize=(0.75 * FULL, 2.8))
    fig.get_layout_engine().set(h_pad=0.12)
    ax = axes[0]; disc(ax, rings=(30, 60), limit=68)
    dirs = points()["directions"]; side, diag = dirs[dirs[:, 1] == 0], dirs[dirs[:, 1] == 45]
    ax.plot(*flat(side[:, 0], side[:, 1]), "o", color="k", ms=4, label="along a side of the array")
    ax.plot(*flat(diag[:, 0], diag[:, 1]), "o", color="k", mfc="w", ms=4, label="along its diagonal")
    for r in (30, 60):
        ax.annotate(f"{r}°", flat(r, -60), fontsize=7.5, color=GREY, ha="center", va="center", bbox=dict(fc="w", ec="none", pad=0.5))
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.2), handletextpad=0.3)
    label(ax, 0, "beam directions")
    ax = axes[1]; top_view(ax, size, d)
    for c, ls in ((0, "-"), (1, "--")):
        tp = points()["cuts"][d, c]; ok = ~np.isnan(tp[:, 0]); ax.plot(*flat(tp[ok, 0], tp[ok, 1]), color="w", ls=ls, lw=1.1)
    label(ax, 1, "the two cuts through a beam")
    save(fig, "beam_directions_and_cuts")


# One reconstruction: the true pattern, the reconstruction with the nodes as dots, and reconstruction minus truth.
# Returns the RMSE of this one case, for the text
def pattern(size=6, nodes=200, d=1, draw=0):
    s = setting(size, nodes, d, within=COVERAGE)
    est, _ = reconstruct(s, draw)
    truth, est = s["truth_even"], est - est.max()
    x, y = flat(s["even"][:, 0], s["even"][:, 1])
    lin = lambda v: 10 ** (np.asarray(v) / 10)
    diff = 100 * (lin(est) - lin(truth))
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.8))
    fig.get_layout_engine().set(h_pad=0.12)
    for ax, z in zip(axes[:2], (truth, est)):
        im = ax.tricontourf(x, y, np.maximum(z, -30), levels=np.arange(-30, 1, 3), cmap="viridis")
    fig.colorbar(im, ax=axes[:2], label=POWER, shrink=0.7, location="bottom", pad=0.03, aspect=35)
    nt, nf = np.array(list(s["positions"].values())).T
    axes[1].plot(*flat(nt, nf), "o", color="k", mec="w", mew=0.3, ms=2)
    lim = 4 * np.ceil(np.abs(diff).max() / 4)
    im = axes[2].tricontourf(x, y, diff, levels=np.linspace(-lim, lim, 2 * int(lim) + 1), cmap="RdBu_r")
    fig.colorbar(im, ax=axes[2], label="Difference (% of the peak)", shrink=0.9, location="bottom", pad=0.03, ticks=np.arange(-lim, lim + 1, 4), format="%g")
    for i, (ax, text) in enumerate(zip(axes, ("true pattern", f"reconstruction, {nodes} nodes", "reconstruction minus truth"))):
        disc(ax); label(ax, i, text)
        for c in ax.collections:
            c.set_rasterized(True)
    save(fig, "reconstruction_example")
    return float(100 * np.sqrt(np.mean((lin(est) - lin(truth)) ** 2)))


# A true cut against its reconstructions, one per turn of the antenna, for three numbers of nodes
def cut_reconstructed(size="8", d=1, c=1, counts=(200, 400, 802)):
    dirs = points()["directions"]
    t = patterns()[f"cuts_{size}"][d, c] - np.nanmax(patterns()[f"cuts_{size}"][d])
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.3), sharey=True)
    for i, (ax, n) in enumerate(zip(axes, counts)):
        z = np.load(f"sampling_study/data/cuts/slots_{size}_{n}_90_standard_0.npz"); rows = z["rows"]
        pick = np.flatnonzero((rows[:, 0] == dirs[d, 0]) & (rows[:, 1] == dirs[d, 1]) & (rows[:, 3] == 0))  # one draw per turn of the antenna
        for k, j in enumerate(pick):
            ax.plot(ANGLE, np.maximum(z["cuts"][j, c], -45), color=ARRAY[size], lw=0.7, alpha=0.8)
        ax.plot(ANGLE, np.maximum(t, -45), "k")
        ax.set_xlim(-60, 60); ax.set_ylim(-35, 2); ax.set_xticks(range(-60, 61, 30) if i == 0 else range(-30, 61, 30)); label(ax, i, f"{n} nodes")
    axes[1].set_xlabel("Angle from the beam direction (°)"); axes[0].set_ylabel(POWER)
    save(fig, "true_vs_reconstructed_cut")


# Whether a row of the table has a value to draw: the first sidelobe error only where at least half of the first
# sidelobes are resolved, since it is the mean over the resolved ones
def shown(r, key):
    return not np.isnan(r[f"{key}_mean"]) and (key != "first_db" or r["first_db_failed"] <= 0.5)


# The errors against the number of nodes: one array per column, one measure per row. The array of the panel in its
# colour with the band of eight in ten beam directions and turns, the other arrays as grey lines
def nodes(show=("4", "8", "10")):
    b = bands()
    rows = lambda s: sorted((n, r) for (size, n, w, e), r in b.items() if size == s and w == COVERAGE and e == "standard")
    fig, axes = plt.subplots(3, 3, figsize=(FULL, 5.0), sharex=True, sharey="row")
    for row, (key, text, target, ticks, lim) in enumerate((("cut_width_pct", "Beamwidth error (%)", 10, (3, 5, 10, 20, 50, 100, 200), (2.5, 250)),
                                                           ("first_db", "First sidelobe level error (dB)", 1.5, (0.2, 0.5, 1, 2, 5, 10), (0.2, 15)),
                                                           (None, "First sidelobes not resolved (%)", None, None, (0, 100)))):
        for col, mine in enumerate(show):
            ax = axes[row, col]
            for s in (mine,):  # one array per panel
                pts = [(n, r) for n, r in rows(s) if key is None or shown(r, key)]
                n = [p[0] for p in pts]
                y = [100 * p[1]["first_db_failed"] if key is None else p[1][f"{key}_mean"] for p in pts]
                if s != mine:
                    ax.plot(n, y, color=CONTEXT, lw=0.8, zorder=1); continue
                ax.plot(n, y, "-o", color=ARRAY[s], zorder=3)
            if target:
                ax.axhline(target, color="k", ls=":", lw=0.8, zorder=0); ax.set_yscale("log"); log_axis(ax.yaxis, ticks)
            ax.set_ylim(*lim); ax.set_xscale("log"); log_axis(ax.xaxis, (36, 100, 200, 400, 802)); ax.set_xlim(32, 900)
            label(ax, 3 * row + col, f"{mine} × {mine} array, HPBW {BEAMWIDTH[int(mine)]:.1f}°" if row == 0 else "")
        axes[row, 0].set_ylabel(text)
    name_target(axes[0, 2], 10, "target\n10 %"); name_target(axes[1, 2], 1.5, "target\n1.5 dB")
    axes[2, 1].set_xlabel("Number of nodes")
    save(fig, "errors_vs_number_of_nodes")


# The sampling apart from the node errors: no node errors, the assumed ones, and all of them doubled
def errors():
    b, c = bands(), comparisons()
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 3.6), sharex=True, sharey="row")
    for row, (key, other, text, target, top) in enumerate((("cut_width_pct", "width_pct", "Beamwidth error (%)", 10, 30), ("first_db", "first_db", "First sidelobe level error (dB)", 1.5, 4.5))):
        for col, size in enumerate(("4", "6", "8")):
            ax = axes[row, col]
            for name, text_, style in (("none", "no node errors", dict(color="0.6", marker="o")), ("standard", "assumed node errors", dict(color="k", marker="o")),
                                       ("double", "node errors doubled", dict(color="k", marker="o", mfc="w", ls="--", lw=1.0))):
                pts = sorted((n, r[f"{key}_mean"]) for (s, n, w, e), r in b.items() if s == size and w == COVERAGE and e == name and n >= 100)
                pts = pts or sorted((n, r[other]) for (k, v, s, n), r in c.items() if k == "errors" and v == name and s == size)
                ax.plot(*zip(*pts), label=text_, **style)
            ax.axhline(target, color="k", ls=":", lw=0.8, zorder=0)
            ax.set_ylim(0, top); ax.set_xscale("log"); log_axis(ax.xaxis, (100, 200, 400, 802)); ax.set_xlim(88, 900)
            label(ax, 3 * row + col, f"{size} × {size} array" if row == 0 else "")
        axes[row, 0].set_ylabel(text)
    axes[0, 0].legend(frameon=False, loc="upper right", handlelength=2.6, borderaxespad=0)
    name_target(axes[0, 2], 10, "target\n10 %"); name_target(axes[1, 2], 1.5, "target\n1.5 dB")
    axes[1, 1].set_xlabel("Number of nodes")
    save(fig, "effect_of_node_errors")


# The rule: the errors of all ten arrays against the node spacing in beamwidths fall on one curve
def rule():
    b = bands()
    sizes = [z for z in sorted(BEAMWIDTH) if z <= 10]; colours = plt.cm.viridis(np.linspace(0, 0.8, len(sizes)))
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.6))
    for i, (ax, key, text, target, unit, ratio, yt, xl) in enumerate(zip(axes, ("cut_width_pct", "first_db"), ("Beamwidth error (%)", "First sidelobe level error (dB)"), (10, 1.5), ("%", "dB"),
                                                                         (RULE["width_pct"], RULE["sidelobe_db"]), ((5, 10, 20, 50, 100), (0.3, 0.5, 1, 2, 3)), ((0.12, 3), (0.12, 1)))):
        for size, colour in zip(sizes, colours):
            pts = sorted((spacing_deg(n, COVERAGE) / BEAMWIDTH[size], r[f"{key}_mean"]) for (s, n, w, e), r in b.items() if s == str(size) and w == COVERAGE and e == "standard" and shown(r, key))
            ax.plot(*zip(*pts), "-o", color=colour, ms=2.2, lw=0.8)
            if not i and size in (sizes[0], sizes[-1]):  # the two ends of the range named once
                first = size == sizes[0]
                ax.annotate("3 × 3" if first else "10 × 10", pts[0] if first else pts[-1], xytext=(0, -10) if first else (-6, 4), textcoords="offset points", ha="left" if first else "right", va="center", fontsize=7.5)
        ax.axhline(target, color="k", ls=":", lw=0.8, zorder=0); ax.axvline(ratio, color="k", ls="--", lw=0.8, zorder=0)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(*xl); log_axis(ax.xaxis, [t for t in (0.2, 0.3, 0.5, 0.7, 1, 2) if xl[0] < t <= xl[1]]); log_axis(ax.yaxis, yt)
        ax.annotate(f"target {target:g} {unit}", (xl[0], target), xytext=(3, 3), textcoords="offset points", fontsize=7.5)
        ax.annotate(f"{ratio:.2f}", (ratio, ax.get_ylim()[0]), xytext=(3, 3), textcoords="offset points", fontsize=7.5)
        ax.set_xlabel("Node spacing / half-power beamwidth"); ax.set_ylabel(text); label(ax, i)
    save(fig, "node_spacing_rule")


# What the layout of the panels costs: the slots around the top with the ring that has none, and the first sidelobe
# error per beam direction with every slot filled
def layout(n=802):
    rows = [r for r in csv.DictReader(open(SLOTS)) if float(r["theta_deg"]) <= 45]
    th, ph = np.array([float(r["theta_deg"]) for r in rows]), np.array([float(r["phi_deg"]) for r in rows])
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.9), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]; disc(ax, rings=(), limit=56)
    ax.add_patch(plt.Circle((0, 0), 20.4, color=ARRAY["6"], alpha=0.3, lw=0)); ax.add_patch(plt.Circle((0, 0), 14.7, color="w", lw=0))
    ax.plot(*flat(th, ph), "o", color="k", ms=2)
    ax.add_patch(plt.Circle((0, 0), 16.8, fill=False, color=ARRAY["10"], lw=1.0, ls="--"))
    note = dict(fontsize=7.5, ha="center", bbox=dict(fc="w", ec="none", pad=0.6, alpha=0.9))
    ax.annotate("no slots between 14.7° and 20.4°", (0, 51), color="#8a5a00", **note)
    ax.annotate("dashed: first sidelobe of a 10 × 10 beam at the top", (0, -53), color=ARRAY["10"], **note)
    label(ax, 0, "slots within 45° from the top")
    ax = axes[1]; c = comparisons()
    for size in ("6", "8", "10"):
        for phi0, thetas, style in ((0, (0, 5, 10, 30, 45, 60), dict(marker="o")), (45, (30, 45, 60), dict(marker="o", mfc="w", ls="--", lw=1.0))):
            ax.plot(thetas, [c[("steering", f"{t}_{phi0}", size, n)]["first_db"] for t in thetas], color=ARRAY[size], **style)
        ax.annotate(f"{size} × {size}", (0, c[("steering", "0_0", size, n)]["first_db"]), xytext=(5, 5), textcoords="offset points", color=ARRAY[size], fontsize=7.5, va="center")
    ax.axhline(1.5, color="k", ls=":", lw=0.8, zorder=0); name_target(ax, 1.5, "target\n1.5 dB")
    ax.plot([], [], "-o", color="k", label="steered along a side"); ax.plot([], [], "--o", color="k", mfc="w", lw=1.0, label="along the diagonal")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.1, 1.0), handlelength=2.6, borderaxespad=0)
    ax.set_xlabel("Steering angle from the top (°)"); ax.set_ylabel("First sidelobe level error (dB)"); ax.set_ylim(0, 8.5); ax.set_xlim(-2, 68); ax.set_xticks([0, 10, 30, 45, 60])
    label(ax, 1, f"all {n} slots filled")
    save(fig, "effect_of_panel_layout")


# The slots of the panels against three free placements of as many nodes
def schemes():
    c = comparisons()
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 3.6), sharex=True, sharey="row")
    for row, (key, text, target, top) in enumerate((("width_pct", "Beamwidth error (%)", 10, 35), ("first_db", "First sidelobe level error (dB)", 1.5, 7))):
        for col, size in enumerate(("6", "8", "10")):
            ax = axes[row, col]
            for name in ("fibonacci", "spiral", "igloo"):
                pts = sorted((n, r[key]) for (k, v, s, n), r in c.items() if k == "placements" and v == name and s == size)
                ax.plot(*zip(*pts), color="0.6", lw=0.9, label="free placements" if name == "fibonacci" else None)
            pts = sorted((n, r[key]) for (k, v, s, n), r in c.items() if k == "placements" and v == "slots" and s == size)
            ax.plot(*zip(*pts), "-o", color="k", label="slots of the panels")
            ax.axhline(target, color="k", ls=":", lw=0.8, zorder=0)
            ax.set_ylim(0, top); ax.set_xscale("log"); log_axis(ax.xaxis, (100, 200, 400, 802)); ax.set_xlim(88, 900)
            label(ax, 3 * row + col, f"{size} × {size} array" if row == 0 else "")
        axes[row, 0].set_ylabel(text)
    h, l = axes[0, 0].get_legend_handles_labels(); axes[0, 0].legend(h[::-1], l[::-1], frameon=False, loc="upper right", handlelength=2.2, borderaxespad=0)
    name_target(axes[0, 2], 10, "target\n10 %"); name_target(axes[1, 2], 1.5, "target\n1.5 dB")
    axes[1, 1].set_xlabel("Number of nodes")
    save(fig, "panels_vs_free_placement")


# Nodes within 60 degrees against nodes within 90, for the beams steered up to 30 degrees, scored within 60 degrees:
# against the number of nodes the lines lie apart, against the nodes per steradian they fall together
def coverage():
    c = comparisons()
    sr = {"90": 2 * np.pi, "60": 2 * np.pi * (1 - np.cos(np.radians(60)))}
    fig, axes = plt.subplots(2, 3, figsize=(FULL, 3.7), sharey=True, sharex="row")
    for row, per_sr in enumerate((False, True)):
        for col, size in enumerate(("4", "8", "10")):
            ax = axes[row, col]
            for variant, style in (("90", dict(ls="-", marker="o")), ("60", dict(ls="--", marker="o", mfc="w"))):
                pts = sorted((n / (sr[variant] if per_sr else 1), r["rmse60_pct"]) for (k, v, s, n), r in c.items() if k == "coverage" and v == variant and s == size)
                ax.plot(*zip(*pts), color=ARRAY[size], **style)
            ax.set_xscale("log"); ax.set_yscale("log"); log_axis(ax.yaxis, (1, 2, 5, 10)); ax.set_ylim(0.7, 15)
            log_axis(ax.xaxis, (10, 20, 50, 100) if per_sr else (36, 100, 200, 400, 802))
            label(ax, 3 * row + col, f"{size} × {size} array" if row == 0 else "")
        axes[row, 0].set_ylabel("RMSE within 60° (% of the peak)")
        axes[row, 1].set_xlabel("Nodes per steradian of the covered part" if per_sr else "Number of nodes")
    for text, style in (("nodes within 90°", dict(ls="-", marker="o")), ("nodes within 60°", dict(ls="--", marker="o", mfc="w"))):
        axes[0, 0].plot([], [], color="k", label=text, **style)
    axes[0, 0].legend(frameon=False, loc="upper right", handlelength=2.6, borderaxespad=0)
    save(fig, "coverage_60_vs_90_degrees")


# The true patterns of four test antennas seen from above (appendix)
def antennas():
    fig, axes = plt.subplots(1, 4, figsize=(FULL, 2.2))
    for i, (ax, s, text) in enumerate(zip(axes, ("3", "10", "rect4x8", "patch"), ("3 × 3 array", "10 × 10 array", "4 × 8 array", "patch"))):
        im = top_view(ax, s); label(ax, i, text)
    fig.colorbar(im, ax=axes, label=POWER, shrink=0.45, location="bottom", pad=0.03, aspect=40)
    save(fig, "test_antenna_patterns")


# The beamwidth error of every single combination of beam direction and orientation (each the mean of its 8 draws),
# against the number of nodes, with the mean and the 90th percentile over the 144 combinations
def single_measurements(sizes=("4", "8")):
    from collections import defaultdict
    from sampling_study.errors_vs_number_of_nodes import cut_errors
    rows = [r for r in csv.DictReader(open("sampling_study/data/cuts.csv")) if r["size"] in sizes and float(r["within"]) == COVERAGE and r["errors"] == "standard"]
    cells = defaultdict(list)
    for r in cut_errors(rows):
        if r["cut_width_pct"] is not None:
            cells[(r["size"], int(r["nodes"]), r["theta0"], r["phi0"], r["turn"])].append(r["cut_width_pct"])
    rng = np.random.default_rng(0)  # a small horizontal shift, so that equal values do not hide each other
    fig, axes = plt.subplots(1, len(sizes), figsize=(FULL, 2.7), sharey=True)
    for i, (ax, size) in enumerate(zip(axes, sizes)):
        counts = sorted({k[1] for k in cells if k[0] == size})
        mean, p90 = [], []
        for n in counts:
            v = np.array([np.nanmean(x) for k, x in cells.items() if k[0] == size and k[1] == n and not np.isnan(x).all()])  # a cut whose beamwidth cannot be read is left out
            ax.plot(n * np.exp(rng.uniform(-0.07, 0.07, len(v))), v, "o", color=GREY, ms=1.6, alpha=0.5, mew=0, label="one beam direction and orientation" if n == counts[0] else None)
            mean.append(v.mean()); p90.append(np.percentile(v, 90))
        ax.plot(counts, mean, "-o", color=ARRAY[size], label="mean")
        ax.plot(counts, p90, "--o", color=ARRAY[size], mfc="w", lw=1.0, label="90th percentile")
        ax.axhline(10, color="k", ls=":", lw=0.8, zorder=0)
        ax.set_xscale("log"); log_axis(ax.xaxis, (36, 100, 200, 400, 802)); ax.set_xlim(32, 900)
        ax.set_yscale("log"); log_axis(ax.yaxis, (2, 5, 10, 20, 50, 100)); ax.set_ylim(1.5, 150)
        ax.set_xlabel("Number of nodes"); label(ax, i, f"{size} × {size} array")
    axes[0].set_ylabel("Beamwidth error (%)")
    axes[0].legend(frameon=False, loc="upper right", fontsize=7.5, markerscale=1.5, borderaxespad=0)
    name_target(axes[-1], 10, "target\n10 %")
    save(fig, "single_measurements")


if __name__ == "__main__":
    (OUT / "pdf").mkdir(parents=True, exist_ok=True)
    figures = (slots, cut, antenna_cuts, directions, pattern, cut_reconstructed, nodes, single_measurements, rule, errors, layout, schemes, placements, coverage, antennas)
    for figure in figures:
        if not sys.argv[1:] or figure.__name__ in sys.argv[1:]:
            print("drawn:", figure.__name__, figure() or "")

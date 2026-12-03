# The advisor: how many evenly spread nodes the dome needs for an antenna of a given beamwidth, so that the antenna
# measures read from the reconstructed pattern (the beamwidth, the beam direction and, for an antenna with sidelobes,
# the sidelobe level) are right to given targets. Read off the curves of the sampling study (scripts/sweep_nodes.py).
# Used by the command line (scripts/advise.py) and the pages (scripts/advise_page.py, scripts/advise_static.py).
import csv

import numpy as np
from matplotlib.figure import Figure

from backend.metrics import beamwidth_deg, hemisphere_grid
from backend.plot import SHOWN
from backend.synthetic import ANTENNAS, SIDELOBES, UNEVEN

# The studies the advisor can read: per layout the curves, its name, and the words for where the nodes sit.
# dome = all of subgroup 1's slots, down to 117 degrees (20 to 747 nodes); dome75 = the same slots down to 75 degrees
# (20 to 400 nodes); both 264 cases per point. ideal = an even test layout (10 to 400 nodes, 12 cases per point)
LAYOUTS = {"dome": ("docs/figures/dome/sweep_to_117.csv", "New dome, all slots", "on the new dome's slots, spread evenly over the whole dome, down to 117 degrees from the top"),
           "dome75": ("docs/figures/dome/sweep_to_75.csv", "New dome, top part", "on the new dome's slots, spread evenly down to 75 degrees from the top"),
           "ideal": ("docs/figures/nodes_sweep.csv", "Ideal even layout", "on an ideal even layout, spread evenly down to 75 degrees from the top")}
WHOLE_DOME_DEG = 117.0  # how far from the top the slots go
CM_PER_GHZ = 29.9792458  # wavelength in cm = this / frequency in GHz
TARGETS = {"width": 10.0, "point": 10.0, "sll": 2.0}  # acceptable errors: beamwidth in %, beam direction in % of the beamwidth, sidelobe level in dB
COLUMN = {"width": "width_mean", "point": "point_rel_mean", "sll": "sll_mean"}  # where the study's CSV keeps each of them
OLD_DOME_NODES = 41  # the previous dome (Musters et al., ARFTG 2021)
DOME_DISTANCE_CM = 77.0  # the new dome: its slots are 76 to 78 cm from the centre


COVERAGE_DEG = 75.0  # the study dome75 spreads the nodes down to this angle from the top; --coverage scales from it
COVERAGE_TESTED = (65.0, 90.0)  # the angles between which the runs of docs/figures/dome/coverage confirm coverage_factor


# Nodes needed with the nodes spread down to another angle, as a factor on the count for 75 degrees: the same spacing
# over the surface of the spherical cap down to that angle, 2 pi (1 - cos angle)
def coverage_factor(deg):
    return (1 - np.cos(np.radians(deg))) / (1 - np.cos(np.radians(COVERAGE_DEG)))


BEAM_DEG = 50.8  # half-power beamwidth x size in wavelengths, for a uniformly fed aperture: 0.886 rad from (sin x / x)^2 = 1/2 at x = 1.3916


# Beamwidth in degrees from the aperture, 50.8 degrees x wavelength / aperture: exact for a long uniformly fed row,
# within 4 % for 4 elements. An aperture fed weaker towards its edge (most horns and dishes) has a wider beam, so for
# those this is on the safe side: it asks for more nodes, not fewer
def beamwidth_from(aperture=None, size_cm=None, freq_ghz=None):
    if aperture is None:
        aperture = size_cm * freq_ghz / CM_PER_GHZ
    return BEAM_DEG / aperture


# Distance in cm beyond which an antenna of this size is in its far field, the usual 2 D^2 / wavelength rule
def far_field_cm(size_cm, freq_ghz):
    return 2 * size_cm ** 2 * freq_ghz / CM_PER_GHZ


# Node count from which a curve of errors stays below the target, log-interpolated between the tested counts; None if it
# never does. Stays below, not first dips below: the curves are averages over a few cases and wobble
def reach(nodes, errors, target):
    e = np.asarray(errors, dtype=float)
    above = np.where(~(e < target))[0]
    if not len(above):
        return nodes[0]
    i = above[-1] + 1
    if i == len(e):
        return None
    x0, x1 = np.log(nodes[i - 1]), np.log(nodes[i])
    return int(round(np.exp(x0 + (x1 - x0) * (e[i - 1] - target) / (e[i - 1] - e[i]))))


class Advisor:
    # Load the study's curves once: the error of every measure per (method, antenna type, node count, calibrated or not)
    # layout: a key of LAYOUTS, or the path of another CSV of scripts/sweep_nodes.py
    def __init__(self, layout="dome"):
        curves, self.name, self.place = LAYOUTS.get(layout, (layout, "Own study", "spread evenly over the dome"))
        rows = list(csv.DictReader(open(curves)))
        self.methods = [m for m in dict.fromkeys(r["method"] for r in rows) if m in SHOWN]  # the previous dome's method and ours; the CSV keeps the others
        self.nodes = sorted({int(r["nodes"]) for r in rows})
        self.lookup = {(k, r["method"], r["type"], int(r["nodes"]), r["calibrated"]): float(r[c]) for r in rows for k, c in COLUMN.items()}
        gt, gp = hemisphere_grid(0.5)  # fine enough to tell 20 degrees from 22
        self.width = {t: beamwidth_deg(f(gt, gp, 0, 0), gt, gp) for t, f in ANTENNAS.items()}  # reference beamwidth of every type
        studied = {r["type"] for r in rows}  # a type added to ANTENNAS counts only once the sweep has been run for it
        # two families of references, narrowest first: single beams, and the square arrays with sidelobes. The antennas
        # of UNEVEN (the doughnut, the lopsided beams and the fan beam) are in neither: their one beamwidth says little
        self.types = sorted((t for t in self.width if t in studied and t not in SIDELOBES and t not in UNEVEN), key=self.width.get)
        self.arrays = sorted((t for t in SIDELOBES if t in studied and t not in UNEVEN), key=self.width.get)

    def _family(self, sidelobes):
        return self.arrays if sidelobes else self.types

    def measures(self, sidelobes=False):  # what is graded: a single beam has no sidelobe level
        return ("width", "point", "sll") if sidelobes else ("width", "point")

    # The two reference types that bracket a beamwidth, and the weight of the wider one, linear in log(beamwidth)
    def bracket(self, hpbw, sidelobes=False):
        w, family = self.width, self._family(sidelobes)
        lo = max((t for t in family if w[t] <= hpbw), key=w.get, default=family[0])
        hi = min((t for t in family if w[t] >= hpbw), key=w.get, default=family[-1])
        return lo, hi, 0.0 if lo == hi else (np.log(hpbw) - np.log(w[lo])) / (np.log(w[hi]) - np.log(w[lo]))

    def _curve(self, measure, method, calibrated, hpbw, sidelobes):  # error of one measure against nodes, blended between the two bracketing types
        lo, hi, w = self.bracket(hpbw, sidelobes)
        one = lambda t: np.array([self.lookup[(measure, method, t, n, str(int(calibrated)))] for n in self.nodes])
        return (1 - w) * one(lo) + w * one(hi)

    # Nodes needed for every measure to meet its target: the largest of the counts per measure; None if one is never met
    def needed(self, method, calibrated, hpbw, targets=TARGETS, sidelobes=False):
        counts = [reach(self.nodes, self._curve(k, method, calibrated, hpbw, sidelobes), targets[k]) for k in self.measures(sidelobes)]
        return None if None in counts else max(counts)

    # Expected error of every measure at a given node count, interpolated over log(nodes); None without a count
    def errors(self, method, calibrated, hpbw, n, sidelobes=False):
        if n is None:
            return None
        x = np.log(np.clip(n, self.nodes[0], self.nodes[-1]))
        return {k: float(np.interp(x, np.log(self.nodes), self._curve(k, method, calibrated, hpbw, sidelobes))) for k in self.measures(sidelobes)}

    # The narrowest beam, in degrees, that a given number of nodes measures to the targets; None if not even the widest
    def narrowest(self, method, calibrated, nodes, targets=TARGETS, sidelobes=False):
        family, best = self._family(sidelobes), None
        for h in np.geomspace(self.width[family[-1]], self.width[family[0]], 120):  # from wide to narrow, stop at the first that needs more
            n = self.needed(method, calibrated, h, targets, sidelobes)
            if n is None or n > nodes:
                break
            best = float(h)
        return best

    # The answer for one kind of antenna, a single beam or an array with sidelobes, as the pages show it: nodes with and
    # without calibration, the expected errors at that count, and whether the beam lies outside the references of its kind
    def answer(self, hpbw, targets=TARGETS, method="RBF", sidelobes=False):
        family, n = self._family(sidelobes), self.needed(method, True, hpbw, targets, sidelobes)
        return {"nodes": n, "uncalibrated": self.needed(method, False, hpbw, targets, sidelobes), "errors": self.errors(method, True, hpbw, n, sidelobes),
                "narrower": hpbw < self.width[family[0]] - 0.5, "wider": hpbw > 1.15 * self.width[family[-1]], "max_nodes": self.nodes[-1]}

    # Everything there is to say about one antenna and one set of targets, as a dict the command line prints
    def advise(self, hpbw, targets=TARGETS, method="RBF"):
        lo, hi, _ = self.bracket(hpbw)
        calibrated = self.needed(method, True, hpbw, targets)
        sidelobes = None  # the same antenna if its pattern has sidelobes; only for beams as narrow as the arrays of the study
        if self.arrays and hpbw <= 1.15 * self.width[self.arrays[-1]]:
            n = self.needed(method, True, hpbw, targets, True)
            sidelobes = {"nodes": n, "errors": self.errors(method, True, hpbw, n, True), "lower_bound": hpbw < self.width[self.arrays[0]] - 0.5}
        return {"hpbw": hpbw, "targets": targets, "method": method, "lo": lo, "hi": hi, "max_nodes": self.nodes[-1],
                "calibrated": calibrated, "uncalibrated": self.needed(method, False, hpbw, targets),
                "errors": self.errors(method, True, hpbw, calibrated),  # expected error per measure at the advised count
                "old_dome": self.narrowest(method, True, OLD_DOME_NODES, targets),  # narrowest single beam the previous dome's node count handles
                "lower_bound": hpbw < self.width[self.types[0]] - 0.5,  # narrower than the narrowest single-beam reference
                "sidelobes": sidelobes}

    # The guideline as one figure: nodes needed against beamwidth for the targets, calibrated, one line for single beams
    # and one for arrays with sidelobes; the top axis is the same thing as aperture in wavelengths. mark = (beamwidth, nodes).
    # sidelobes: the kind of the marked antenna; its line keeps its colour and the other is drawn thin and grey, for comparison
    def chart(self, out, method="RBF", targets=TARGETS, mark=None, sidelobes=None):
        width, nodes = self.width, self.nodes
        fig = Figure(figsize=(7.5, 4.6), layout="constrained")
        ax = fig.subplots()
        for family, kind, color, label in ((self.types, False, "#00a6d6", "single beam"), (self.arrays, True, "#ec6842", "array with sidelobes")):  # the page's cyan and orange
            if family:
                widths = np.geomspace(width[family[0]], width[family[-1]], 60)
                n = [self.needed(method, True, h, targets, kind) for h in widths]
                other = sidelobes is not None and kind != sidelobes
                ax.plot(widths, [v if v else np.nan for v in n], color="#aab4bd" if other else color, lw=1.2 if other else 2.4, label=label + (", for comparison" if other else ""))
        ax.axhline(OLD_DOME_NODES, color="gray", lw=0.9, ls="--")
        ax.text(width[self.types[-1]], OLD_DOME_NODES * 1.04, f"previous dome, {OLD_DOME_NODES} nodes", ha="right", va="bottom", fontsize=8, color="gray")
        if mark and mark[1]:
            ax.plot(mark[0], mark[1], "o", color="#0c2340", mec="white", mew=1.5, ms=11, label="your antenna", zorder=5)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_yticks(nodes); ax.set_yticklabels(nodes); ax.minorticks_off()
        ticks = [8, 10, 15, 20, 30, 45, 60]; ax.set_xticks(ticks); ax.set_xticklabels(ticks)
        top = ax.secondary_xaxis("top", functions=(lambda h: BEAM_DEG / np.maximum(h, 1e-9), lambda a: BEAM_DEG / np.maximum(a, 1e-9)))
        top.set_xticks([7, 5, 4, 3, 2, 1.5, 1]); top.set_xticklabels([7, 5, 4, 3, 2, 1.5, 1]); top.set_xlabel("Antenna aperture (wavelengths)"); top.minorticks_off()
        ax.set_xlabel("Half-power beamwidth of the antenna (degrees)"); ax.set_ylabel(f"Evenly spread nodes needed ({nodes[0]} is the fewest tested)")
        ax.grid(alpha=0.25)
        ax.legend(frameon=False, fontsize=9, title=f"{method}, with calibration. Beamwidth within {targets['width']:g} %,\n"
                  f"direction within {targets['point']:g} % of it, sidelobes within {targets['sll']:g} dB", title_fontsize=8)
        ax.set_title(f"Nodes needed against beamwidth ({self.name.lower()})", fontsize=12)
        fig.savefig(out, dpi=130, format="png")

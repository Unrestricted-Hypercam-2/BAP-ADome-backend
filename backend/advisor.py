# The advisor: how many evenly spread nodes the dome needs for an antenna of a given beamwidth, so that the antenna
# measures read from the reconstructed pattern (the beamwidth, the beam direction and, for an antenna with sidelobes,
# the sidelobe level) are right to given targets. Read off the curves of the sampling study (scripts/sweep_nodes.py).
# Used by the command line (scripts/advise.py) and the pages (scripts/advise_page.py, scripts/advise_static.py).
import csv

import numpy as np
from matplotlib.figure import Figure

from backend.metrics import beamwidth_deg, hemisphere_grid
from backend.synthetic import ANTENNAS, SIDELOBES

CURVES = "docs/figures/nodes_sweep.csv"
CM_PER_GHZ = 29.9792458  # wavelength in cm = this / frequency in GHz
TARGETS = {"width": 10.0, "point": 10.0, "sll": 2.0}  # acceptable errors: beamwidth in %, beam direction in % of the beamwidth, sidelobe level in dB
COLUMN = {"width": "width_mean", "point": "point_rel_mean", "sll": "sll_mean"}  # where the study's CSV keeps each of them
OLD_DOME_NODES, OLD_DOME_DISTANCE_CM = 41, 53.0  # the previous dome (Musters et al., ARFTG 2021): 41 nodes at 53 cm from the antenna


# Beamwidth in degrees from the aperture: about 60 degrees x wavelength / aperture, the textbook rule for a uniform aperture
def beamwidth_from(aperture=None, size_cm=None, freq_ghz=None):
    if aperture is None:
        aperture = size_cm * freq_ghz / CM_PER_GHZ
    return 60.0 / aperture


# Distance in cm beyond which an antenna of this size is in its far field, the usual 2 D^2 / wavelength rule
def far_field_cm(size_cm, freq_ghz):
    return 2 * size_cm ** 2 * freq_ghz / CM_PER_GHZ


class Advisor:
    # Load the study's curves once: the error of every measure per (method, antenna type, node count, calibrated or not)
    def __init__(self, curves=CURVES):
        rows = list(csv.DictReader(open(curves)))
        self.methods = list(dict.fromkeys(r["method"] for r in rows))
        self.nodes = sorted({int(r["nodes"]) for r in rows})
        self.lookup = {(k, r["method"], r["type"], int(r["nodes"]), r["calibrated"]): float(r[c]) for r in rows for k, c in COLUMN.items()}
        gt, gp = hemisphere_grid(0.5)  # fine enough to tell 20 degrees from 22
        self.width = {t: beamwidth_deg(f(gt, gp, 0, 0), gt, gp) for t, f in ANTENNAS.items()}  # reference beamwidth of every type
        studied = {r["type"] for r in rows}  # a type added to ANTENNAS counts only once the sweep has been run for it
        # two families of references, narrowest first: single beams and doughnuts, and the square arrays with sidelobes.
        # The fan beam is in neither: it is narrow in one plane only, so its beamwidth says little
        self.types = sorted((t for t in self.width if t in studied and t not in SIDELOBES), key=self.width.get)
        self.arrays = sorted((t for t in SIDELOBES if t in studied and t != "fan"), key=self.width.get)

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

    # Node count from which a curve stays below the target, log-interpolated between the tested counts; None if it never
    # does. Stays below, not first dips below: the curves are averages over a few cases and wobble
    def _reach(self, e, target):
        above = np.where(~(e < target))[0]
        if not len(above):
            return self.nodes[0]
        i = above[-1] + 1
        if i == len(e):
            return None
        x0, x1 = np.log(self.nodes[i - 1]), np.log(self.nodes[i])
        return int(round(np.exp(x0 + (x1 - x0) * (e[i - 1] - target) / (e[i - 1] - e[i]))))

    # Nodes needed for every measure to meet its target: the largest of the counts per measure; None if one is never met
    def needed(self, method, calibrated, hpbw, targets=TARGETS, sidelobes=False):
        counts = [self._reach(self._curve(k, method, calibrated, hpbw, sidelobes), targets[k]) for k in self.measures(sidelobes)]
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

    # Everything there is to say about one antenna and one set of targets, as a dict the command line and the pages print
    def advise(self, hpbw, targets=TARGETS, method="RBF"):
        lo, hi, _ = self.bracket(hpbw)
        reach = {m: self.needed(m, True, hpbw, targets) for m in self.methods}
        best = min((m for m in self.methods if reach[m]), key=lambda m: reach[m], default=None)
        if not (best and best != method and reach[best] < (reach[method] or np.inf)):
            best = None
        sidelobes = None  # the same antenna if its pattern has sidelobes; only for beams as narrow as the arrays of the study
        if self.arrays and hpbw <= 1.15 * self.width[self.arrays[-1]]:
            n = self.needed(method, True, hpbw, targets, True)
            sidelobes = {"nodes": n, "errors": self.errors(method, True, hpbw, n, True), "lower_bound": hpbw < self.width[self.arrays[0]] - 0.5}
        return {"hpbw": hpbw, "targets": targets, "method": method, "lo": lo, "hi": hi, "max_nodes": self.nodes[-1],
                "calibrated": reach[method], "uncalibrated": self.needed(method, False, hpbw, targets),
                "errors": self.errors(method, True, hpbw, reach[method]),  # expected error per measure at the advised count
                "old_dome": self.narrowest(method, True, OLD_DOME_NODES, targets),  # narrowest single beam the previous dome's node count handles
                "lower_bound": hpbw < self.width[self.types[0]] - 0.5,  # narrower than the narrowest single-beam reference
                "best": best, "best_nodes": reach[best] if best else None, "sidelobes": sidelobes}

    # The guideline as one figure: nodes needed against beamwidth for the targets, calibrated, one line for single beams
    # and one for arrays with sidelobes; the top axis is the same thing as aperture in wavelengths. mark = (beamwidth, nodes)
    def chart(self, out, method="RBF", targets=TARGETS, mark=None):
        width, nodes = self.width, self.nodes
        fig = Figure(figsize=(7.5, 4.6), layout="constrained")
        ax = fig.subplots()
        for family, sidelobes, color, label in ((self.types, False, "#00a6d6", "single beam"), (self.arrays, True, "#ec6842", "array with sidelobes")):  # the page's cyan and orange
            if family:
                widths = np.geomspace(width[family[0]], width[family[-1]], 60)
                n = [self.needed(method, True, h, targets, sidelobes) for h in widths]
                ax.plot(widths, [v if v else np.nan for v in n], color=color, lw=2, label=label)
        ax.axhline(OLD_DOME_NODES, color="gray", lw=0.9, ls="--")
        ax.text(width[self.types[-1]], OLD_DOME_NODES * 1.04, f"previous dome, {OLD_DOME_NODES} nodes", ha="right", va="bottom", fontsize=8, color="gray")
        if mark and mark[1]:
            ax.plot(mark[0], mark[1], "o", color="#0c2340", mec="white", mew=1.5, ms=11, label="your antenna", zorder=5)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_yticks(nodes); ax.set_yticklabels(nodes); ax.minorticks_off()
        ticks = [15, 20, 30, 45, 60, 90, 140]; ax.set_xticks(ticks); ax.set_xticklabels(ticks)
        top = ax.secondary_xaxis("top", functions=(lambda h: 60.0 / np.maximum(h, 1e-9), lambda a: 60.0 / np.maximum(a, 1e-9)))
        top.set_xticks([4, 3, 2, 1.5, 1, 0.5]); top.set_xticklabels([4, 3, 2, 1.5, 1, 0.5]); top.set_xlabel("Antenna aperture (wavelengths)"); top.minorticks_off()
        ax.set_xlabel("Half-power beamwidth of the antenna (degrees)"); ax.set_ylabel(f"Evenly spread nodes needed ({nodes[0]} is the fewest tested)")
        ax.grid(alpha=0.25); ax.legend(frameon=False, title=f"{method}, with calibration", fontsize=9)
        ax.set_title(f"Nodes needed for beamwidth within {targets['width']:g} %, direction within {targets['point']:g} % of the beamwidth,\n"
                     f"sidelobe level within {targets['sll']:g} dB", fontsize=10)
        fig.savefig(out, dpi=130, format="png")

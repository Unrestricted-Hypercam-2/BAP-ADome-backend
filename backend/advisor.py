# The advisor: how many evenly spread nodes the dome needs for an antenna of a given beamwidth to keep the
# interpolation error in the main lobe below a given level, read off the curves of the sampling study
# (scripts/sweep_nodes.py). Used by the command line (scripts/advise.py) and the page (scripts/advise_page.py).
import csv

import numpy as np
from matplotlib.figure import Figure

from backend.metrics import beamwidth_deg, hemisphere_grid
from backend.synthetic import ANTENNAS

CURVES = "docs/figures/nodes_sweep.csv"
CM_PER_GHZ = 29.9792458  # wavelength in cm = this / frequency in GHz


# Beamwidth in degrees from the aperture: about 60 degrees x wavelength / aperture, the textbook rule for a uniform aperture
def beamwidth_from(aperture=None, size_cm=None, freq_ghz=None):
    if aperture is None:
        aperture = size_cm * freq_ghz / CM_PER_GHZ
    return 60.0 / aperture


class Advisor:
    # Load the study's curves once: main-lobe error per (method, antenna type, node count, calibrated or not)
    def __init__(self, curves=CURVES):
        rows = list(csv.DictReader(open(curves)))
        self.methods = list(dict.fromkeys(r["method"] for r in rows))
        self.nodes = sorted({int(r["nodes"]) for r in rows})
        self.lookup = {(r["method"], r["type"], int(r["nodes"]), r["calibrated"]): float(r["lobe_mean"]) for r in rows}
        gt, gp = hemisphere_grid(0.5)  # fine enough to tell 20 degrees from 22
        self.width = {t: beamwidth_deg(f(gt, gp, 0, 0), gt, gp) for t, f in ANTENNAS.items()}  # reference beamwidth of every type
        # the sidelobe-free references, narrowest first; a beamwidth says nothing about sidelobes
        self.types = sorted((t for t in self.width if t not in ("array", "fan")), key=self.width.get)

    def _curve(self, method, t, calibrated):  # main-lobe error against nodes for one reference type
        return np.array([self.lookup[(method, t, n, str(int(calibrated)))] for n in self.nodes])

    # The two reference types that bracket a beamwidth, and the weight of the wider one, linear in log(beamwidth)
    def bracket(self, hpbw):
        w = self.width
        lo = max((t for t in self.types if w[t] <= hpbw), key=w.get, default=self.types[0])
        hi = min((t for t in self.types if w[t] >= hpbw), key=w.get, default=self.types[-1])
        return lo, hi, 0.0 if lo == hi else (np.log(hpbw) - np.log(w[lo])) / (np.log(w[hi]) - np.log(w[lo]))

    # Smallest node count where the interpolated curve drops below the target, log-interpolated; None if never
    def needed(self, method, calibrated, hpbw, error):
        lo, hi, w = self.bracket(hpbw)
        e = (1 - w) * self._curve(method, lo, calibrated) + w * self._curve(method, hi, calibrated)
        ok = np.where(e < error)[0]
        if not len(ok):
            return None
        i = ok[0]
        if i == 0:
            return self.nodes[0]
        x0, x1, e0, e1 = np.log(self.nodes[i - 1]), np.log(self.nodes[i]), e[i - 1], e[i]
        return int(round(np.exp(x0 + (x1 - x0) * (e0 - error) / (e0 - e1))))

    # Everything there is to say about one antenna and one target, as a dict the command line and the page both print
    def advise(self, hpbw, error, method="RBF"):
        lo, hi, _ = self.bracket(hpbw)
        reach = {m: self.needed(m, True, hpbw, error) for m in self.methods}
        best = min((m for m in self.methods if reach[m]), key=lambda m: reach[m], default=None)
        if not (best and best != method and reach[best] < (reach[method] or np.inf)):
            best = None
        return {"hpbw": hpbw, "error": error, "method": method, "lo": lo, "hi": hi, "max_nodes": self.nodes[-1],
                "calibrated": reach[method], "uncalibrated": self.needed(method, False, hpbw, error),
                "lower_bound": hpbw < self.width[self.types[0]] - 0.5,  # narrower than the narrowest reference
                "best": best, "best_nodes": reach[best] if best else None,
                # for narrow beams: what the study found for the array with sidelobes, False if it never reached the target
                "array": (min((n for n in self.nodes if self.lookup[(method, "array", n, "1")] < error), default=False)
                          if hpbw < self.width["horn"] else None)}

    # The guideline as one figure: nodes needed against beamwidth for three error targets, calibrated, over the range the
    # sidelobe-free references cover; the top axis is the same thing as aperture in wavelengths. mark = (beamwidth, nodes)
    def chart(self, out, method="RBF", mark=None):
        width, types, nodes = self.width, self.types, self.nodes
        widths = np.geomspace(width[types[0]], width[types[-1]], 60)
        fig = Figure(figsize=(7.5, 4.6), layout="constrained")
        ax = fig.subplots()
        for error, color in ((0.5, "#0c2340"), (1.0, "#00a6d6"), (2.0, "#ec6842")):  # the page's colours: navy, cyan, orange
            n = [self.needed(method, True, h, error) for h in widths]
            ax.plot(widths, [v if v else np.nan for v in n], color=color, lw=2, label=f"error below {error:g} dB")
        for t in types:
            ax.axvline(width[t], color="gray", lw=0.6, ls=":")
            ax.text(width[t], nodes[-1] * 1.05, t.replace("_", " "), rotation=90, va="top", ha="right", fontsize=8, color="gray")
        if mark and mark[1]:
            ax.plot(np.clip(mark[0], widths[0], widths[-1]), mark[1], "o", color="#0c2340", mec="white", mew=1.5, ms=11, label="your antenna", zorder=5)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_yticks(nodes); ax.set_yticklabels(nodes); ax.minorticks_off()
        ticks = [20, 30, 45, 60, 90, 140]; ax.set_xticks(ticks); ax.set_xticklabels(ticks)
        top = ax.secondary_xaxis("top", functions=(lambda h: 60.0 / np.maximum(h, 1e-9), lambda a: 60.0 / np.maximum(a, 1e-9)))
        top.set_xticks([3, 2, 1.5, 1, 0.5]); top.set_xticklabels([3, 2, 1.5, 1, 0.5]); top.set_xlabel("Antenna aperture (wavelengths)"); top.minorticks_off()
        ax.set_xlabel("Half-power beamwidth of the antenna (degrees)"); ax.set_ylabel("Evenly spread nodes needed (10 is the fewest tested)")
        ax.grid(alpha=0.25); ax.legend(frameon=False, title=f"{method}, with calibration", fontsize=9)
        ax.set_title("How many nodes the dome needs for a single-beam antenna", fontsize=11)
        fig.savefig(out, dpi=130, format="png")

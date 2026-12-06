# How the beamwidth and the sidelobe level are read from a cut through the beam: the 8 x 8 array pointing at the top,
# from MATLAB's pattern (step 3). Writes analysis/figures/cut.png.
#   python -m analysis.fig_cut
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.io import loadmat

from analysis.measures import cut_beamwidth, cut_sidelobe_level, main_lobe

angle = np.arange(-90, 90.25, 0.25)
cut = loadmat("analysis/data/true_patterns.mat")["cuts_8"][0, 0]
cut = cut - cut.max()
width, lobe = cut_beamwidth(angle, cut), main_lobe(angle, cut)
sidelobe = cut_sidelobe_level(angle, cut, lobe)
at = angle[(angle > lobe[1])][np.argmax(cut[angle > lobe[1]])]  # where the highest sidelobe is, on the right

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.axvspan(*lobe, color="#0072B2", alpha=0.08); ax.text(0, -37.5, "main lobe", ha="center", color="#0072B2", fontsize=9)
ax.axhspan(-45, -30, color="0.85", alpha=0.6); ax.text(-88, -33, "more than 30 dB below the peak: not judged", fontsize=9, color="0.3")
ax.plot(angle, np.maximum(cut, -45), "k", lw=1.5)
ax.annotate("", (-width / 2, -3), (width / 2, -3), arrowprops=dict(arrowstyle="<->", color="#D55E00", lw=1.5))
ax.plot([-30, 30], [-3, -3], ":", color="#D55E00", lw=1)
ax.text(width / 2 + 2, -3, f"half-power beamwidth {width:.1f}°\n(width 3 dB below the peak)", va="center", color="#D55E00", fontsize=9)
ax.annotate("", (at, sidelobe), (at, 0), arrowprops=dict(arrowstyle="<->", color="#009E73", lw=1.5))
ax.plot([0, at + 4], [0, 0], ":", color="#009E73", lw=1)
ax.text(at + 2, sidelobe / 2 - 3.5, f"sidelobe level {sidelobe:.1f} dB\n(highest level outside the main lobe)", va="center", color="#009E73", fontsize=9)
ax.set_xlabel("Angle from the beam direction along the cut (degrees)"); ax.set_ylabel("Power (dB below the peak)")
ax.set_xlim(-90, 90); ax.set_ylim(-40, 2); ax.set_xticks(range(-90, 91, 30))
ax.set_title("The two measures read from a cut through the beam", fontsize=11)
fig.savefig("analysis/figures/cut.png")

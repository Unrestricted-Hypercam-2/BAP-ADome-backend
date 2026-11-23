# Teaching figure: the pattern of an array is the pattern of one element times the array factor. Along a cut through
# the 4 x 4 array of the study, drawn against u = sin(theta), for the beam at the top and steered to 30 degrees: on the
# u axis the steered array factor is the same curve, shifted. python scripts/explain_array.py [output.png]
import sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from backend.synthetic import array_db

u = np.linspace(-0.995, 0.995, 800)
theta, phi = np.degrees(np.arcsin(np.abs(u))), np.where(u < 0, 180.0, 0.0)  # the cut through phi = 0, one side negative
element = 10 * np.log10(np.cos(np.radians(theta)))  # the cos(theta) element of the study's arrays
fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), layout="constrained", sharey=True)
for steer, style, label in ((0, "-", "beam at the top"), (30, "--", "steered to 30 degrees")):
    total = array_db(theta, phi, steer, 0, 4, 4) + 10 * np.log10(np.cos(np.radians(steer)))  # relative to the unsteered peak
    axes[1].plot(u, np.maximum(total - element, -40), style, color="#2a78d6", label=label)
    axes[2].plot(u, np.maximum(total, -40), style, color="#1baf7a", label=label)
axes[0].plot(u, element, color="#eda100")
for ax, title in zip(axes, ("Element pattern: one antenna of the array", "Array factor: 4 elements in a row, half a wavelength apart", "Total pattern = element pattern x array factor")):
    ax.set_title(title, fontsize=10); ax.set_xlabel("u = sin(theta) along the cut"); ax.grid(alpha=0.25); ax.set_ylim(-40, 3)
axes[0].set_ylabel("Power relative to the peak (dB)")
axes[1].legend(frameon=False, fontsize=9, loc="upper left"); axes[2].legend(frameon=False, fontsize=9, loc="upper left")
fig.suptitle("Pattern multiplication, 4 x 4 array: in dB the two curves add", fontsize=12)
out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/figures/array_explained.png")
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=120)
print(f"wrote {out}; open it to see the figure")

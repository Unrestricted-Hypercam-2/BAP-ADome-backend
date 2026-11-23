# MATLAB's patterns against our own formulas, along a cut through the top: the 4 x 4 array with its beam at the top and
# steered, where the two should be the same, and the patch and the horn, where our formula is a simplification. Prints
# the largest difference above -30 dB for every array and beam direction. E.g.
#   python scripts/compare_matlab.py                     # writes docs/figures/matlab_vs_formula.png
import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.metrics import hemisphere_grid
from backend.synthetic import FORMULAS, SIDELOBES, reference_patterns

p = argparse.ArgumentParser()
p.add_argument("--save", default="docs/figures/matlab_vs_formula.png")
args = p.parse_args()
ref = reference_patterns()
DIRECTIONS = [(0, 0), (20, 45), (20, 225), (40, 100), (40, 280), (55, 160)]

GT, GP = hemisphere_grid(2)
print("largest difference between MATLAB and our array formula where the pattern is above -30 dB, over the six beam directions:")
for name in SIDELOBES:
    worst = 0.0
    for t0, p0 in DIRECTIONS:
        ours = FORMULAS[name](GT, GP, t0, p0)
        ours = ours - ours.max()
        worst = max(worst, float(np.abs(ref[name](GT, GP, t0, p0) - ours)[ours > -30].max()))
    print(f"  {name:12} {worst:.2f} dB")

t = np.arange(-90, 90.01, 0.5)
cases = [("4 x 4 array, beam at the top", "array_4x4", 0, 0), ("4 x 4 array, steered to theta 40, phi 100", "array_4x4", 40, 100),
         ("Patch: MATLAB solves the real structure", "patch", 0, 0), ("Horn: ours is only a smooth beam of the same width", "horn", 0, 0)]
fig, axes = plt.subplots(1, 4, figsize=(19, 4.6), layout="constrained")
for ax, (title, name, t0, p0) in zip(axes, cases):
    theta, phi = np.abs(t), np.where(t < 0, p0 + 180.0, float(p0))
    ours, theirs = FORMULAS[name](theta, phi, t0, p0), ref[name](theta, phi, t0, p0)
    ax.plot(t, theirs - theirs.max(), color="#ec6842", lw=2.6, label="MATLAB")
    ax.plot(t, ours - ours.max(), "--", color="#0c2340", lw=1.3, label="our formula")
    ax.set_ylim(-45, 2); ax.set_xlim(-90, 90); ax.grid(alpha=0.25); ax.set_title(title, fontsize=10)
    ax.set_xlabel(f"Angle from the top along the cut phi = {p0} / {p0 + 180} (degrees)")
axes[0].set_ylabel("Power relative to the peak (dB)"); axes[0].legend(frameon=False)
fig.suptitle("MATLAB against our formulas", fontsize=13)
fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")

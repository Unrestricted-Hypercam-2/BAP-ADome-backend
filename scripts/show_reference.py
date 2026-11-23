# The test antennas from MATLAB (config/dome_reference_patterns.mat) side by side, widest first, each pointing at the
# top of the dome, with a table of their beamwidths and gains. E.g.
#   python scripts/show_reference.py --save out/reference_patterns.png
import argparse

import matplotlib.pyplot as plt
import numpy as np
from scipy.io import loadmat

from backend.metrics import hemisphere_grid
from backend.plot import plot_dome
from backend.synthetic import reference_patterns

p = argparse.ArgumentParser()
p.add_argument("--patterns", default="config/dome_reference_patterns.mat")
p.add_argument("--save", help="write the figure to this file instead of opening a window")
args = p.parse_args()


# Width in degrees of the part of a cut through the top that is within 3 dB of the peak (the half-power beamwidth in that plane)
def cut_width(pattern, phi):
    t = np.arange(-90, 90.01, 0.1)
    return 0.1 * np.count_nonzero(pattern(np.abs(t), np.where(t < 0, phi + 180, phi), 0, 0) >= -3)


# Gain in dBi from the pattern itself: the peak against the average over the whole sphere (MATLAB's table covers all of it)
def gain_dbi(table):
    el = np.radians(np.arange(-90, 90.01, 2))[:, None]
    power = 10 ** ((table - table.max()) / 10)
    return -10 * np.log10(np.sum(power[:, :-1] * np.cos(el)) / np.sum(np.cos(el) * np.ones_like(power[:, :-1])))


mat, ref = loadmat(args.patterns), reference_patterns(args.patterns)
rows = sorted(((cut_width(f, 0), cut_width(f, 90), gain_dbi(mat[name][:, :, 0] if mat[name].ndim == 3 else mat[name]), name) for name, f in ref.items()),
              key=lambda r: -min(r[0], r[1]))
print(f"{'antenna':18}{'beamwidth along x':>19}{'along y':>10}{'gain':>11}")
for wx, wy, gain, name in rows:
    print(f"{name:18}{wx:15.1f} deg{wy:6.1f} deg{gain:7.1f} dBi")

GT, GP = hemisphere_grid(2)
fig = plt.figure(figsize=(15, 16), layout="constrained")
fig.get_layout_engine().set(hspace=0.1)
for k, (wx, wy, gain, name) in enumerate(rows, 1):
    ax = fig.add_subplot(4, 4, k, projection="polar")
    mesh = plot_dome(ax, GT, GP, ref[name](GT, GP, 0, 0), title=f"{'array 8x8' if name == 'array' else name.replace('_', ' ')}\n{wx:.0f} x {wy:.0f} degrees, {gain:.1f} dBi")
    ax.tick_params(labelsize=7)
fig.colorbar(mesh, ax=fig.axes, shrink=0.4, label="Power relative to the peak (dB)")
fig.suptitle("MATLAB test antennas, 28 GHz", fontsize=13)
fig.supxlabel("Each antenna points at the top of the dome, widest first. Seen from above: angle around the circle = phi (degrees), radius = theta (degrees from the top).\n"
              "Under each name: half-power beamwidth along x and along y, and the gain", fontsize=9)
if args.save:
    fig.savefig(args.save, dpi=110); print(f"wrote {args.save}")
else:
    plt.show()

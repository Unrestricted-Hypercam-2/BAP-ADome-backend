# One test case from measurement to antenna measures: a synthetic antenna on a slot table, every node with its own gain
# error, calibrated, reconstructed. Prints the beamwidth, the beam direction and the sidelobe level of the true and of
# the reconstructed pattern, and draws the two side by side with the cut through the peak. The default is the case of
# the previous dome: its 36 node positions and a 4 x 4 array (17 dB gain) with sidelobes. E.g.
#   python scripts/show_case.py --save out/show_case.png
#   python scripts/show_case.py --type narrow_horn --theta0 20 --phi0 45
import argparse
from functools import partial

import matplotlib.pyplot as plt
import numpy as np

from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.interpolation import cubic_old, rbf
from backend.metrics import beam_direction, beamwidth_deg, hemisphere_grid, main_lobe, pointing_error, sidelobe_level
from backend.plot import plot_cut, plot_dome
from backend.positions import load_positions, locate
from backend.synthetic import ANTENNAS, beam_db, draw_node_errors, synthetic_frame

p = argparse.ArgumentParser()
p.add_argument("--type", default="array_4x4", choices=list(ANTENNAS), help="antenna under test")
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--theta0", type=float, default=0, help="where the beam points, degrees from the top")
p.add_argument("--phi0", type=float, default=0)
p.add_argument("--node-db", type=float, default=2.0, help="std of the gain error per node before calibration, dB")
p.add_argument("--seed", type=int, default=0)
p.add_argument("--save", help="write the figure to this file instead of opening a window")
args = p.parse_args()

positions = load_positions(args.positions)
pattern = lambda t, f: ANTENNAS[args.type](t, f, args.theta0, args.phi0)
reference = lambda t, f: beam_db(t, f, 0, 0, 2)  # the calibration source: a wide antenna at the top, as in the sampling study
node_err, chan_err = draw_node_errors(positions, args.node_db, 0.5, args.seed)
frame = synthetic_frame(positions, seed=args.seed, pattern=pattern, node_offsets=node_err, channel_offsets=chan_err)
cal_frame = synthetic_frame(positions, seed=args.seed + 1000, pattern=reference, node_offsets=node_err, channel_offsets=chan_err, pol_split=0.5)
offsets = offsets_from_frame(cal_frame, {k: float(reference(t, f)) for k, (t, f) in positions.items()})
located, _ = locate(frame, positions)
th, ph = np.array([r["theta_deg"] for r in located]), np.array([r["phi_deg"] for r in located])
vals = total_power_db(located) - np.array([offsets[r["pogo_ID"]] for r in located])  # calibrated readings, dB

GT, GP = hemisphere_grid(2)
truth = pattern(GT, GP)
lobe, rim = main_lobe(truth, GT, GP), th.max()  # sidelobes are looked for as far out as the outermost node
METHODS = {"RBF": rbf, "RBF in dB": partial(rbf, domain="db"), "Old cubic": cubic_old}
ests = {name: f(th, ph, vals, GT, GP) for name, f in METHODS.items()}

print(f"{args.type} on {len(th)} nodes ({args.positions}), beam at theta {args.theta0:g}, phi {args.phi0:g}; {args.node_db:g} dB gain error per node, calibrated")
print(f"{'':13}{'beamwidth':>12}{'direction off':>16}{'sidelobe level':>17}")
print(f"{'True pattern':13}{beamwidth_deg(truth, GT, GP):8.1f} deg{0:12.1f} deg{sidelobe_level(truth, lobe, GT, rim):14.1f} dB")
for name, est in ests.items():
    print(f"{name:13}{beamwidth_deg(est, GT, GP):8.1f} deg{pointing_error(est, truth, GT, GP):12.1f} deg{sidelobe_level(est, lobe, GT, rim):14.1f} dB")

fig = plt.figure(figsize=(15, 5), layout="constrained")
ax1, ax2, ax3 = (fig.add_subplot(1, 3, k, projection="polar") for k in (1, 2, 3))
plot_dome(ax1, GT, GP, truth, title="True pattern")
mesh = plot_dome(ax2, GT, GP, ests["RBF"] - ests["RBF"].max(), points=(th, ph), title=f"Reconstructed with RBF from {len(th)} nodes (white dots)")
fig.colorbar(mesh, ax=[ax1, ax2], shrink=0.75, label="Power relative to the peak (dB)")
cut_phi = args.phi0 if args.theta0 else 0.0  # the cut through the beam; any plane does for a beam at the top
plot_cut(ax3, {name: (lambda qt, qp, f=f: f(th, ph, vals, qt, qp)) for name, f in METHODS.items()}, th, ph, vals, cut_phi, truth=pattern)
ax3.set_title("Cut through the peak")
for ax in (ax1, ax2):
    ax.set_xlabel("Seen from above: angle = phi, radius = degrees from the top", fontsize=8)
fig.suptitle(f"Test case: {args.type.replace('_', ' ')} on {len(th)} nodes, {args.node_db:g} dB gain error per node, calibrated", fontsize=12)
if args.save:
    fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
else:
    plt.show()

# One test case from measurement to antenna measures: a synthetic antenna on a slot table, every node with its own gain
# error, calibrated, reconstructed. Prints the beamwidth, the beam direction and the sidelobe level of the true and of
# the reconstructed pattern, and draws the two side by side with the cut through the peak, once around the circle and
# once as a graph. The default is the case of
# the previous dome: its 36 node positions and a 4 x 4 array (17 dB gain) with sidelobes. E.g.
#   python scripts/show_case.py --save out/show_case.png
#   python scripts/show_case.py --type small_horn --theta0 20 --phi0 45
#   python scripts/show_case.py --mat out/case.mat --save out/case.png   # and the same case for MATLAB: matlab -batch "addpath('scripts'); show_case"
#   python scripts/show_case.py --azel                               # azimuth and elevation, like the previous dome's plots
#   python scripts/show_case.py --nodes 100 --uv                   # 100 evenly spread nodes, drawn on the u-v plane
import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.interpolation import cubic_old, rbf
from backend.metrics import beam_direction, beamwidth_deg, hemisphere_grid, main_lobe, pointing_error, sidelobe_level
from backend.plot import plot_azel, plot_cut, plot_dome, plot_uv
from backend.positions import load_positions, locate
from backend.synthetic import ANTENNAS, beam_db, candidate_grid, draw_node_errors, synthetic_frame, uniform_subset

p = argparse.ArgumentParser()
p.add_argument("--type", default="array_4x4", choices=list(ANTENNAS), help="antenna under test")
p.add_argument("--positions", help="slot table; the previous dome's 36 positions by default. With --nodes: that many slots of the table, evenly chosen")
p.add_argument("--nodes", type=int, help="this many nodes, evenly spread: chosen from the slot table if --positions is given, else on a Fibonacci spiral as in the sampling study")
p.add_argument("--theta-max", type=float, default=75, help="with --nodes: how far from the top the nodes go, degrees")
p.add_argument("--uv", action="store_true", help="draw the two patterns on the u-v plane instead of as seen from above in angles")
p.add_argument("--azel", action="store_true", help="draw the two patterns in azimuth and elevation, as the previous dome's MATLAB code does")
p.add_argument("--theta0", type=float, default=0, help="where the beam points, degrees from the top")
p.add_argument("--phi0", type=float, default=0)
p.add_argument("--node-db", type=float, default=2.0, help="std of the gain error per node before calibration, dB")
p.add_argument("--seed", type=int, default=0)
p.add_argument("--save", help="write the figure to this file instead of opening a window")
p.add_argument("--mat", help="also save the case to this .mat file, for scripts/show_case.m to draw in MATLAB")
args = p.parse_args()

if args.nodes and args.positions:  # a real slot table: the nodes go into that many of its slots, as evenly spread as the table allows
    table = {k: v for k, v in load_positions(args.positions).items() if v[0] <= args.theta_max}
    positions = {k: table[k] for k in sorted(uniform_subset(table, args.nodes))}
    layout = f"{args.nodes} of the {len(table)} slots of {args.positions} within {args.theta_max:g} degrees"
elif args.nodes:
    positions, layout = candidate_grid(args.nodes, args.theta_max), f"{args.nodes} evenly spread"
else:
    layout = args.positions or "config/slots_old36.csv"
    positions = load_positions(layout)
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
METHODS = {"Old cubic": cubic_old, "RBF": rbf}  # the old dome's method and ours
ests = {name: f(th, ph, vals, GT, GP) for name, f in METHODS.items()}

print(f"{args.type} on {len(th)} nodes ({layout}), beam at theta {args.theta0:g}, phi {args.phi0:g}; {args.node_db:g} dB gain error per node, calibrated")
print(f"{'':13}{'beamwidth':>12}{'direction off':>16}{'sidelobe level':>17}")
print(f"{'True pattern':13}{beamwidth_deg(truth, GT, GP):8.1f} deg{0:12.1f} deg{sidelobe_level(truth, lobe, GT, rim):14.1f} dB")
for name, est in ests.items():
    print(f"{name:13}{beamwidth_deg(est, GT, GP):8.1f} deg{pointing_error(est, truth, GT, GP):12.1f} deg{sidelobe_level(est, lobe, GT, rim):14.1f} dB")

cut_phi = args.phi0 if args.theta0 else 0.0  # the cut through the beam; any plane does for a beam at the top
if args.mat:  # nodes, calibrated readings, the RBF pattern on the grid, the beam direction and the three curves of the cut through the beam
    from scipy.io import savemat
    t = np.arange(-90, 90.5, 0.5); qt, qp = np.abs(t), np.where(t >= 0, cut_phi, cut_phi + 180) % 360
    savemat(args.mat, {"node_theta": th, "node_phi": ph, "node_db": vals, "theta": GT, "phi": GP, "rbf_db": ests["RBF"], "cut_theta": t,
                       "theta0": float(args.theta0), "phi0": float(args.phi0), "cut_phi": float(cut_phi),
                       "cut_true": pattern(qt, qp), **{f"cut_{k}": f(th, ph, vals, qt, qp) for k, f in (("cubic", cubic_old), ("rbf", rbf))}})
    print(f"wrote {args.mat}")

flat = args.uv or args.azel  # ordinary axes with their own labels, not the view from above
fig = plt.figure(figsize=(13, 10.5), layout="constrained")
ax1, ax2 = (fig.add_subplot(2, 2, k, projection=None if flat else "polar") for k in (1, 2))
ax3 = fig.add_subplot(2, 2, 3, projection="polar")
draw = plot_uv if args.uv else plot_azel if args.azel else plot_dome
draw(ax1, GT, GP, truth, title="True pattern")
mesh = draw(ax2, GT, GP, ests["RBF"] - ests["RBF"].max(), points=(th, ph), title="Reconstructed with RBF")
fig.colorbar(mesh, ax=[ax1, ax2], shrink=0.75, label="Power relative to the peak (dB)")
curves = {name: (lambda qt, qp, f=f: f(th, ph, vals, qt, qp)) for name, f in METHODS.items()}
plot_cut(ax3, curves, th, ph, vals, cut_phi, truth=pattern)
ax3.set_title("Cut through the peak")
ax4 = fig.add_subplot(2, 2, 4)
plot_cut(ax4, curves, th, ph, vals, cut_phi, truth=pattern)
ax4.set_title("The same cut as a graph")
if flat:
    fig.get_layout_engine().set(w_pad=0.3)  # room for the v label of the left panel, which the equal-aspect axes push off the page
for ax in () if flat else (ax1, ax2):
    ax.set_xlabel("Seen from above: angle = phi, radius = degrees from the top. White dots: the nodes", fontsize=8)
steered = f", beam steered to theta {args.theta0:g}°, phi {args.phi0:g}°" if args.theta0 else ""
fig.suptitle(f"Test case: {args.type.replace('_', ' ')} on {len(th)} nodes{steered}", fontsize=13)
if args.save:
    fig.savefig(args.save, dpi=130); print(f"wrote {args.save}")
else:
    plt.show()

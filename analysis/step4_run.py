# Step 4: the one run of the analysis. For every test array, number of nodes, beam direction, turn of the antenna and random draw: the nodes
# read the true pattern with their errors, each is corrected with its one offset, the pattern is reconstructed with
# RBF, and the reconstruction is compared with the true pattern. One row per case in analysis/data/cases.csv.
#   python -m analysis.step4_run            # everything, about 39 000 cases
#   python -m analysis.step4_run --draws 2  # a quick look
#   python -m analysis.step4_run --sizes 4 6 8 --errors none noise channel double uncorrected --draws 10 --out analysis/data/cases_errors.csv
#   python -m analysis.step4_run --schemes fibonacci spiral igloo --nodes 100 200 300 500 747 --out analysis/data/cases_schemes.csv
import argparse
import csv
from multiprocessing import Pool

import numpy as np
from scipy.io import loadmat

from analysis.measures import beam_direction, cut_beamwidth, cut_sidelobe_level, main_lobe, rmse_linear
from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.geom import sph2cart
from backend.interpolation import rbf
from backend.positions import locate
from backend.synthetic import draw_node_errors, synthetic_frame, uniform_subset

NODES = [60, 100, 200, 300, 400, 500, 747]  # spread evenly over the 747 slots
FLOOR_DB = -60                               # below the true peak: the lowest level a node is given to read
ANGLE = np.arange(-90, 90.25, 0.25)          # along a cut, degrees from the beam direction
# What the nodes are off by, in dB: the spread between nodes, between the two channels of one node, the noise of one
# reading, and whether each node is corrected with its offset from the reference measurement. "standard" is the run of
# the tables; the others separate what the sampling costs from what the nodes cost
ERRORS = {"none": {"node_db": 0.0, "channel_db": 0.0, "noise_db": 0.0, "correct": True},
          "noise": {"node_db": 0.0, "channel_db": 0.0, "noise_db": 0.3, "correct": True},
          "channel": {"node_db": 0.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True},
          "standard": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True},
          "double": {"node_db": 4.0, "channel_db": 1.0, "noise_db": 0.6, "correct": True},
          "uncorrected": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": False}}
COLUMNS = ["scheme", "size", "nodes", "theta0", "phi0", "turn", "draw", "rmse_pct", "width_along_pct", "width_across_pct", "sidelobe_db", "peak_db", "direction_deg", "errors"]


# What stays the same over the draws of one array size, number of nodes, beam direction (number d of the list) and
# turn of the antenna about the vertical (number t): the filled slots, what each node should read, the true pattern
# and its measures, and where the reconstruction is asked for. The true pattern is kept in the antenna's own frame.
# scheme: "slots" fills the dome's own slots; "fibonacci", "spiral" or "igloo" places the nodes freely (analysis/layouts.py)
def setting(size, n, d, t=0, scheme="slots"):
    pts, true = loadmat("analysis/data/points.mat"), loadmat("analysis/data/true_patterns.mat")
    slots = {int(k): (float(t), float(p)) for k, (t, p) in zip(pts["slot_id"].ravel(), pts["slots"])}
    index = {k: i for i, k in enumerate(slots)}
    if scheme == "slots":
        positions = {k: slots[k] for k in sorted(uniform_subset(slots, n))}
        reading = lambda k: true[f"slots_{size}"][index[k], d, t]
        reference = lambda k: true["reference_slots"][index[k], 0]
    else:  # the placements lie one after the other in the file, in the order of layouts.npz
        lay = np.load("analysis/data/layouts.npz")
        start = sum(len(lay[k]) for k in lay.files[:lay.files.index(f"{scheme}_{n}")])
        positions = {i + 1: (float(a), float(b)) for i, (a, b) in enumerate(lay[f"{scheme}_{n}"])}
        reading = lambda k: true[f"placed_{size}"][start + k - 1, d, t]
        reference = lambda k: true["reference_placed"][start + k - 1, 0]
    even, cut_tp, turn = pts["even"], pts["cuts"][d], float(pts["turns"].ravel()[t])
    on = ~np.isnan(cut_tp[:, :, 0])  # the part of each cut above the antenna's plane
    truth_even, truth_cuts = true[f"even_{size}"][:, d], true[f"cuts_{size}"][d]
    peak = max(truth_even.max(), np.nanmax(truth_cuts))
    lobes = [main_lobe(ANGLE, c) for c in truth_cuts]
    top = true["reference_slots"].max()  # the reference antenna: MATLAB's patch pointing at the top, in dB below its peak
    return {"positions": positions, "reference": {positions[k]: max(float(reference(k) - top), FLOOR_DB) for k in positions}, "even": even, "even_xyz": np.column_stack(sph2cart(even[:, 0], even[:, 1])), "on": on,
            "at_node": {positions[k]: max(reading(k) - peak, FLOOR_DB) for k in positions},
            "truth_even": truth_even - peak, "truth_cuts": truth_cuts - peak, "lobes": lobes,
            "true_width": [cut_beamwidth(ANGLE, c) for c in truth_cuts],
            "true_sidelobe": np.nanmax([cut_sidelobe_level(ANGLE, c, l) for c, l in zip(truth_cuts, lobes)]),
            "q_theta": np.concatenate([even[:, 0], cut_tp[0][on[0], 0], cut_tp[1][on[1], 0]]),
            "q_phi": np.concatenate([even[:, 1], cut_tp[0][on[0], 1], cut_tp[1][on[1], 1]]) + turn}  # on the dome, the turned antenna's directions


# The error a node's reading is taken to have left, in dB, which the spline is smoothed to: the larger of the channel
# error and the noise when the nodes are corrected, and the spread between nodes on top of that when they are not
def residual(e):
    left = max(e["channel_db"], e["noise_db"])
    return left if e["correct"] else float(np.hypot(e["node_db"], left))


# One random draw: where the filled slots are (theta, phi) and what each node reads in dBm, after its offset is taken
# off when the nodes are corrected
def node_values(s, draw, e=ERRORS["standard"]):
    positions = s["positions"]
    reference = lambda t, f: s["reference"][(t, f)]  # the wide antenna at the top that the offsets are taken from
    expected = {k: s["reference"][v] for k, v in positions.items()}
    node_err, chan_err = draw_node_errors(positions, e["node_db"], e["channel_db"], seed=draw)
    frame = synthetic_frame(positions, seed=draw, noise_db=e["noise_db"], pattern=lambda t, f: s["at_node"][(t, f)], node_offsets=node_err, channel_offsets=chan_err)
    located, _ = locate(frame, positions)
    values = total_power_db(located)
    if e["correct"]:
        cal_frame = synthetic_frame(positions, seed=draw + 1000, noise_db=e["noise_db"], pattern=reference, node_offsets=node_err, channel_offsets=chan_err, pol_split=0.5)
        offsets = offsets_from_frame(cal_frame, expected)
        common = float(np.median(list(offsets.values())))  # a node too far down for the reference antenna takes the common offset
        values = values - [offsets.get(r["pogo_ID"], common) for r in located]
    return [r["theta_deg"] for r in located], [r["phi_deg"] for r in located], values


# The reconstruction `est` at the directions asked for, split into the even directions and the two cuts
def split(s, est):
    n, on = len(s["even"]), s["on"]
    cuts = np.full(s["truth_cuts"].shape, np.nan)
    cuts[0][on[0]], cuts[1][on[1]] = est[n:n + on[0].sum()], est[n + on[0].sum():]
    return est[:n], cuts


# One random draw: the reconstruction in dBm at the even directions and along the two cuts (the true peak is 0 dBm)
def reconstruct(s, draw, e=ERRORS["standard"]):
    theta, phi, values = node_values(s, draw, e)
    return split(s, rbf(theta, phi, values, s["q_theta"], s["q_phi"], noise_db=residual(e)))


# The errors of one reconstruction: RMSE in % of the peak, beamwidth in % on the cut along the steering plane and on the
# one across it, sidelobe level in dB, peak level in dB, beam direction in degrees
def errors(s, est_even, est_cuts):
    width = [100 * abs(cut_beamwidth(ANGLE, c) / w - 1) for c, w in zip(est_cuts, s["true_width"])]
    sidelobe = np.nanmax([cut_sidelobe_level(ANGLE, c, l) for c, l in zip(est_cuts, s["lobes"])])
    turn = np.clip(beam_direction(s["even_xyz"], est_even) @ beam_direction(s["even_xyz"], s["truth_even"]), -1, 1)
    return [100 * rmse_linear(est_even, s["truth_even"]), *width, abs(sidelobe - s["true_sidelobe"]),
            max(est_even.max(), np.nanmax(est_cuts)), float(np.degrees(np.arccos(turn)))]


# All cases of one array size and one number of nodes
def cases(job):
    scheme, size, n, draws, name = job
    rows = []
    pts = loadmat("analysis/data/points.mat")
    for d, (theta0, phi0) in enumerate(pts["directions"]):
        for t, turn in enumerate(pts["turns"].ravel()):
            s = setting(size, n, d, t, scheme)
            rows += [[scheme, size, n, int(theta0), int(phi0), turn, draw, *errors(s, *reconstruct(s, draw + 10000 * t, ERRORS[name])), name] for draw in range(draws)]
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--draws", type=int, default=25, help="random draws per beam direction and turn of the antenna")
    p.add_argument("--sizes", type=lambda v: int(v) if v.isdigit() else v, nargs="*", default=[3, 4, 5, 6, 7, 8, 10, 12], help="elements along a side of the square array, or the name of another antenna of step3b")
    p.add_argument("--nodes", type=int, nargs="*", default=NODES)
    p.add_argument("--schemes", nargs="*", default=["slots"], help="slots (the dome's own), fibonacci, spiral, igloo")
    p.add_argument("--errors", nargs="*", default=["standard"], choices=list(ERRORS), help="what the nodes are off by, see ERRORS")
    p.add_argument("--out", default="analysis/data/cases.csv")
    args = p.parse_args()
    jobs = [(k, s, n, 1 if e == "none" else args.draws, e) for n in sorted(args.nodes, reverse=True) for s in args.sizes for k in args.schemes for e in args.errors]  # the slowest first; without errors every draw is the same
    with Pool() as pool, open(args.out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLUMNS)
        for done, rows in enumerate(pool.imap_unordered(cases, jobs), start=1):
            w.writerows(rows); f.flush()
            print(f"{done}/{len(jobs)}: {rows[0][0]}, {rows[0][1]}x{rows[0][1]}, {rows[0][2]} nodes, errors {rows[0][-1]}", flush=True)

# The one run of the sampling_study. For every test array, number of nodes, beam direction, turn of the antenna and random draw: the nodes
# read the true pattern with their errors, each is corrected with its one offset, the pattern is reconstructed with
# RBF, and the reconstruction is compared with the true pattern. One row per case in sampling_study/data/cases.csv.
#   python -m sampling_study.simulate_measurements            # everything, about 39 000 cases
#   python -m sampling_study.simulate_measurements --draws 2  # a quick look
#   python -m sampling_study.simulate_measurements --sizes 4 6 8 --errors none noise channel double uncorrected --draws 10 --out sampling_study/data/cases_errors.csv
#   python -m sampling_study.simulate_measurements --within 60 --cuts sampling_study/data/cuts --out sampling_study/data/cases_within60.csv   # nodes within 60 degrees of the top only
import argparse
import csv
import re
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from sampling_study.pattern_measures import beam_direction, cut_beamwidth, cut_sidelobe_level, main_lobe, rmse_linear
from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.geom import cart2sph, sph2cart
from backend.interpolation import rbf
from backend.interpolation.rbf_averaging import rbf_averaging
from backend.positions import locate
from backend.synthetic import displaced, draw_node_errors, synthetic_frame, uniform_subset
from sampling_study.advisor import BEAMWIDTH

NODES = [36, 50, 75, 100, 150, 200, 300, 400, 500, 600, 700, 802]  # spread evenly over the slots within the coverage angle; 802 is every slot above the antenna's plane
DOME_RADIUS_MM = 785.0
FLOOR_DB = -60                               # below the true peak: the lowest level a node is given to read
ANGLE = np.arange(-90, 90.25, 0.25)          # along a cut, degrees from the beam direction
# What the nodes are off by, in dB: the spread between nodes, between the two channels of one node, the noise of one
# reading, and whether each node is corrected with its offset from the reference measurement. "standard" is the run of
# the tables; the others separate what the sampling costs from what the nodes cost
ERRORS = {"none": {"node_db": 0.0, "channel_db": 0.0, "noise_db": 0.0, "correct": True},
          "noise": {"node_db": 0.0, "channel_db": 0.0, "noise_db": 0.3, "correct": True},
          "channel": {"node_db": 0.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True},
          "standard": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True},
          "standard_slot": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "per_slot": True},  # the same, with a node's errors tied to its slot (the two-step cone keeps nodes in place)
          "double": {"node_db": 4.0, "channel_db": 1.0, "noise_db": 0.6, "correct": True},
          "uncorrected": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": False},
          "position1": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "position_deg": 1.0},  # nodes mounted 1 degree RMS off their slots
          "offset_x10": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "offset_mm": (10.0, 0.0, 0.0)},  # antenna 10 mm off the centre, sideways
          "offset_z10": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "offset_mm": (0.0, 0.0, 10.0)},  # and upwards
          "dropout10": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "dropout": 0.1},  # one reading in ten lost
          "floor35": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "floor_db": -35.0},
          **{f"floor{f}": {"node_db": 2.0, "channel_db": 0.5, "noise_db": 0.3, "correct": True, "floor_db": -float(f)} for f in (25, 30, 40)}}  # other detector ranges  # the tables' errors, and a node reads nothing lower than 35 dB below the peak
COLUMNS = ["scheme", "size", "nodes", "theta0", "phi0", "turn", "draw", "rmse_pct", "width_along_pct", "width_across_pct", "sidelobe_db", "peak_db", "direction_deg", "errors",
           "within", "rmse60_pct", "rmse_abs_pct", "power_db", "power60_db", "rmse_cone_pct", "out20_rms_db", "out20_max_db", "out30_rms_db", "out30_max_db", "ees_main_ms", "ees_out_ms", "ees_outmask_ms", "main_frac", "outmask_frac", "mask_db", "uncorrected"]


# What stays the same over the draws of one array size, number of nodes, beam direction (number d of the list) and
# turn of the antenna about the vertical (number t): the filled slots, what each node should read, the true pattern
# and its measures, and where the reconstruction is asked for. The true pattern is kept in the antenna's own frame.
# scheme: "slots" fills the dome's own slots; "fibonacci", "spiral" or "igloo" places the nodes freely (sampling_study/node_placements.py)
# within: the coverage angle, degrees from the top. Nodes are placed only in slots within it, and the reconstruction
# is scored only within it and never below the antenna's plane
def setting(size, n, d, t=0, scheme="slots", within=180, filled=None):  # filled: the slots, when chosen elsewhere (the two-step cone)
    pts, true = _data()
    slots = {int(k): (float(t), float(p)) for k, (t, p) in zip(pts["slot_id"].ravel(), pts["slots"])}
    index = {k: i for i, k in enumerate(slots)}
    limit = min(within, 90)
    theta0, phi0 = (float(v) for v in pts["directions"][d])
    beam_phi = phi0 + float(pts["turns"].ravel()[t])  # where the turned antenna's beam points on the dome
    alpha = cone_deg(size, theta0)
    if filled is not None or scheme == "slots" or (cone := CONE.fullmatch(scheme)):
        if filled is not None:
            pass
        elif scheme == "slots":
            filled = _filled(n, within)
        else:
            wrong, share, off, k = cone.groups()
            width = BEAMWIDTH[int(re.search(r"(\d+)x", size).group(1))] if wrong else None
            a_theta, a_phi = aimed(theta0, beam_phi, int(off or 0) / 10 * true_hpbw(size), int(k or 0))
            filled = _cone(n, within, round(a_theta, 6), round(a_phi % 360, 6), size, width, int(share or 75) / 100)
        positions = {k: slots[k] for k in filled}
        reading = lambda k: true[f"slots_{size}"][index[k], d, t]
        reference = lambda k: true["reference_slots"][index[k], 0]
    else:  # the placements lie one after the other in the file, in the order of layouts.npz
        lay = np.load("sampling_study/data/layouts.npz")
        start = sum(len(lay[k]) for k in lay.files[:lay.files.index(f"{scheme}_{n}")])
        positions = {i + 1: (float(a), float(b)) for i, (a, b) in enumerate(lay[f"{scheme}_{n}"])}
        reading = lambda k: true[f"placed_{size}"][start + k - 1, d, t]
        reference = lambda k: true["reference_placed"][start + k - 1, 0]
    even, cut_tp, turn = pts["even"], pts["cuts"][d], float(pts["turns"].ravel()[t])
    on = np.nan_to_num(cut_tp[:, :, 0], nan=999.0) <= limit  # the part of each cut that is scored
    truth_even, truth_cuts = true[f"even_{size}"][:, d], true[f"cuts_{size}"][d]
    peak = max(truth_even.max(), np.nanmax(truth_cuts))
    truth_cuts = np.where(on, truth_cuts, np.nan)
    ref = np.array([reference(k) for k in positions])
    lobes = [main_lobe(ANGLE, c) for c in truth_cuts]
    top = true["reference_slots"].max()  # the reference antenna: MATLAB's patch pointing at the top, in dB below its peak
    beam, on_dome = np.array(sph2cart(theta0, beam_phi)), np.column_stack(sph2cart(even[:, 0], even[:, 1] + turn))
    in_cone = on_dome @ beam >= np.cos(np.radians(alpha))  # even directions near the beam, on the dome
    tb, pb = np.radians(theta0), np.radians(beam_phi)  # the tangents of the two cuts at the beam, as in evaluation_directions.cuts
    along, across = np.array([np.cos(tb) * np.cos(pb), np.cos(tb) * np.sin(pb), -np.sin(tb)]), np.array([-np.sin(pb), np.cos(pb), 0.0])
    (a, b), front = (lobe_half_width(c, l) for c, l in zip(truth_cuts, lobes)), on_dome @ beam
    in_main = (front > 0) & ((np.degrees(np.arctan2(on_dome @ along, front)) / a) ** 2 + (np.degrees(np.arctan2(on_dome @ across, front)) / b) ** 2 <= 1)
    sidelobe = np.nanmax([cut_sidelobe_level(ANGLE, c, l) for c, l in zip(truth_cuts, lobes)])
    return {"scored": even[:, 0] <= limit, "scored60": even[:, 0] <= 60, "cone": in_cone & (even[:, 0] <= limit), "outside": ~in_cone & (even[:, 0] <= limit), "main": in_main & (even[:, 0] <= limit),
            "mask_db": min(-30.0, sidelobe - 10) if np.isfinite(sidelobe) else -30.0, "uncorrected": int((ref < ref.max() - 20).sum()),  # 20: weak_db of offsets_from_frame, such a node takes the common offset
            "positions": positions, "reference": {positions[k]: max(float(reference(k) - top), FLOOR_DB) for k in positions}, "even": even, "even_xyz": np.column_stack(sph2cart(even[:, 0], even[:, 1])), "on": on,
            "at_node": {positions[k]: max(reading(k) - peak, FLOOR_DB) for k in positions},
            "truth_even": truth_even - peak, "truth_cuts": truth_cuts - peak, "lobes": lobes,
            "true_width": [cut_beamwidth(ANGLE, c) for c in truth_cuts],
            "true_sidelobe": sidelobe,
            "q_theta": np.concatenate([even[:, 0], cut_tp[0][on[0], 0], cut_tp[1][on[1], 0]]),
            "q_phi": np.concatenate([even[:, 1], cut_tp[0][on[0], 1], cut_tp[1][on[1], 1]]) + turn}  # on the dome, the turned antenna's directions


# Half the width of the main lobe on a true cut, degrees: between its first nulls, or between its -15 dB points when the
# lobe runs to the end of the cut without a null (a wide beam such as the horn's)
def lobe_half_width(c, lobe):
    ok = np.flatnonzero(np.isfinite(c))
    if ANGLE[ok[0]] < lobe[0] and lobe[1] < ANGLE[ok[-1]]:
        return (lobe[1] - lobe[0]) / 2
    i = j = int(np.nanargmax(c))
    while i > ok[0] and c[i - 1] >= np.nanmax(c) - 15:
        i -= 1
    while j < ok[-1] and c[j + 1] >= np.nanmax(c) - 15:
        j += 1
    return (ANGLE[j] - ANGLE[i]) / 2


# The two files of evaluation_directions.py and antenna_patterns_arrays.m, read once per process
@lru_cache(maxsize=None)
def _data():
    return loadmat("sampling_study/data/points.mat"), loadmat("sampling_study/data/true_patterns.mat")


# The n slots that are filled: farthest first among the slots within the coverage angle
@lru_cache(maxsize=None)
def _filled(n, within):
    pts = _data()[0]
    inside = {int(k): (float(t), float(p)) for k, (t, p) in zip(pts["slot_id"].ravel(), pts["slots"]) if t <= within}
    return tuple(sorted(uniform_subset(inside, n)))


# Half-angle of the cone around the beam that holds the main lobe and the first sidelobes: out to the second null of a
# uniform array, 2.26 HPBW from the axis, widened by 1/cos of the steering angle. Capped at 60 degrees
SECOND_NULL = 2.26
SIDELOBE_SPACING = 0.55  # node spacing over HPBW for the first sidelobes, sampling_study/results/node_spacing_rule.md


def cone_deg(size, theta0, width=None):  # width: the HPBW assumed, in degrees; the antenna's own when not given
    hpbw = width or true_hpbw(size)
    return min(SECOND_NULL * hpbw / np.cos(np.radians(theta0)), 60.0)


# The antenna's half-power beamwidth at broadside, degrees: the table of the square arrays, else the mean of the two true cuts
@lru_cache(maxsize=None)
def true_hpbw(size):
    if size in BEAMWIDTH:
        return BEAMWIDTH[size]
    cuts = _data()[1][f"cuts_{size}"][0]  # beam direction 0 is the top
    return float(np.mean([cut_beamwidth(ANGLE, c - np.nanmax(c)) for c in cuts]))


# Variants of the cone, by name: "cone" is the antenna's own beam and width; "w" sizes it with the uniform array of the
# same side instead (a wrong width), "f90" puts 90 % of the nodes in it at most, "o05a1" aims it 0.5 HPBW off the beam
# at the second of CONE_AZIMUTHS directions around it (a0 points away from the top, along the steering plane)
CONE = re.compile(r"cone(w?)(?:f(\d+))?(?:o(\d+)a(\d))?")
CONE_AZIMUTHS = 4


# The direction delta degrees from (theta0, phi0), at the k-th of CONE_AZIMUTHS azimuths around it
def aimed(theta0, phi0, delta, k):
    b, out = np.array(sph2cart(theta0, phi0)), np.array(sph2cart(theta0 + 90, phi0))  # out: along increasing theta
    psi, d = np.radians(360 * k / CONE_AZIMUTHS), np.radians(delta)
    v = np.cos(d) * b + np.sin(d) * (np.cos(psi) * out + np.sin(psi) * np.cross(b, out))
    return tuple(float(a) for a in cart2sph(*v))


# Beam-adaptive placement: the cone around the known beam is filled first, farthest first, up to the density the
# sidelobe rule asks for (or every slot in it, or three quarters of the nodes); the other nodes are then spread farthest
# first over the rest of the coverage, measured from the nodes already placed, so that none piles up at the cone's edge
@lru_cache(maxsize=None)
def _cone(n, within, theta0, phi_b, size, width=None, share=0.75):
    pts = _data()[0]
    ids = [int(k) for k, (t, _) in zip(pts["slot_id"].ravel(), pts["slots"]) if t <= within]
    tp = {int(k): (float(t), float(p)) for k, (t, p) in zip(pts["slot_id"].ravel(), pts["slots"])}
    xyz = np.array([sph2cart(*tp[k]) for k in ids])
    dist = np.arccos(np.clip(xyz @ xyz.T, -1, 1))
    from_beam = np.degrees(np.arccos(np.clip(xyz @ np.array(sph2cart(theta0, phi_b)), -1, 1)))
    alpha = cone_deg(size, theta0, width)
    inside = np.flatnonzero(from_beam <= alpha)
    solid = np.degrees(1) ** 2 * 2 * np.pi * (1 - np.cos(np.radians(alpha)))
    n_cone = min(len(inside), int(np.ceil(solid / (SIDELOBE_SPACING * (width or true_hpbw(size))) ** 2)), round(share * n))
    chosen = [int(np.argmin(from_beam))]
    nearest = dist[chosen[0]].copy()
    while len(chosen) < n:
        pool = inside if len(chosen) < n_cone else np.arange(len(ids))
        nxt = int(pool[np.argmax(nearest[pool])])
        chosen.append(nxt)
        nearest = np.minimum(nearest, dist[nxt])
    return tuple(sorted(ids[i] for i in chosen))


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
    node_err, chan_err = draw_node_errors(positions, e["node_db"], e["channel_db"], seed=draw, per_slot=e.get("per_slot", False))
    frame = synthetic_frame(positions, seed=draw + 5_000_000, noise_db=e["noise_db"], pattern=lambda t, f: max(s["at_node"][(t, f)], e.get("floor_db", FLOOR_DB)),  # the noise has its own random stream
                            node_offsets=node_err, channel_offsets=chan_err)
    located, _ = locate(frame, positions)
    values = total_power_db(located)
    if e["correct"]:
        cal_frame = synthetic_frame(positions, seed=draw + 1000, noise_db=e["noise_db"], pattern=reference, node_offsets=node_err, channel_offsets=chan_err, pol_split=0.5)
        offsets = offsets_from_frame(cal_frame, expected)
        common = float(np.median(list(offsets.values())))  # a node too far down for the reference antenna takes the common offset
        values = values - [offsets.get(r["pogo_ID"], common) for r in located]
    theta, phi, values = np.array([r["theta_deg"] for r in located]), np.array([r["phi_deg"] for r in located]), np.asarray(values, float)
    if e.get("position_deg"):  # each node mounted off its slot: the reading is where it is, the software takes the slot
        moved = displaced(dict(enumerate(zip(theta, phi))), e["position_deg"], seed=draw + 7_000_000)
        theta, phi = np.array([moved[i][0] for i in range(len(theta))]), np.array([moved[i][1] for i in range(len(theta))])
    if e.get("offset_mm") is not None:  # the antenna off the centre: each node seen in another direction and at another distance
        o, u = np.array(e["offset_mm"]) / DOME_RADIUS_MM, np.column_stack(sph2cart(theta, phi))
        reach = -(u @ o) + np.sqrt((u @ o) ** 2 - o @ o + 1)  # from the antenna to the node along u, in dome radii
        theta, phi = cart2sph(*(o + reach[:, None] * u).T)[:2]
        values = values - 20 * np.log10(reach)  # a nearer node reads more
    if e.get("dropout"):  # readings lost on the way
        keep = np.random.default_rng(draw + 8_000_000).random(len(values)) >= e["dropout"]
        theta, phi, values = theta[keep], phi[keep], values[keep]
    return theta, phi, values


# The reconstruction `est` at the directions asked for, split into the even directions and the two cuts
def split(s, est):
    n, on = len(s["even"]), s["on"]
    cuts = np.full(s["truth_cuts"].shape, np.nan)
    cuts[0][on[0]], cuts[1][on[1]] = est[n:n + on[0].sum()], est[n + on[0].sum():]
    return est[:n], cuts


# One random draw: the reconstruction in dBm at the even directions and along the two cuts (the true peak is 0 dBm)
def reconstruct(s, draw, e=ERRORS["standard"], method="rbf"):  # method: rbf, or rbf_averaging (smoothing weighted per node, amount from the readings)
    theta, phi, values = node_values(s, draw, e)
    f = rbf_averaging if method == "rbf_averaging" else rbf
    return split(s, f(theta, phi, values, s["q_theta"], s["q_phi"], noise_db=residual(e)))


# The errors of one reconstruction: RMSE in % of the peak, beamwidth in % on the cut along the steering plane and on the
# one across it, sidelobe level in dB, peak level in dB, beam direction in degrees
def errors(s, est_even, est_cuts):
    width = [100 * abs(cut_beamwidth(ANGLE, c) / w - 1) for c, w in zip(est_cuts, s["true_width"])]
    sidelobe = np.nanmax([cut_sidelobe_level(ANGLE, c, l) for c, l in zip(est_cuts, s["lobes"])])
    m = s["scored"]
    turn = np.clip(beam_direction(s["even_xyz"][m], est_even[m]) @ beam_direction(s["even_xyz"][m], s["truth_even"][m]), -1, 1)
    return [100 * rmse_linear(est_even[m], s["truth_even"][m]), *width, abs(sidelobe - s["true_sidelobe"]),
            max(est_even[m].max(), np.nanmax(est_cuts)), float(np.degrees(np.arccos(turn)))]


# More errors of one reconstruction, on the even directions: the RMSE within 60 degrees of the top (% of the peak,
# each pattern divided by its own peak), the RMSE of the scored part without that division (% of the true peak, so a
# wrong level counts), the radiated power in the scored part and within 60 degrees (dB, reconstructed over true), the
# RMSE in the cone around the true beam, and outside that cone the RMS and largest |error| in dB where the true level is
# at least 20 and at least 30 dB below the peak; and the equivalent error signal (mean squared amplitude error, the
# amplitudes against the true peak) in the main lobe, outside it, and outside it where the true level is above mask_db,
# with the share of the scored directions in the main lobe and in that masked outside part
def extras(s, est_even):
    lin = lambda v: 10 ** (np.asarray(v) / 10)
    m, m60, truth = s["scored"], s["scored60"], s["truth_even"]
    power = lambda mask: float(10 * np.log10(lin(est_even[mask]).mean() / lin(truth[mask]).mean()))  # the directions are spread evenly, so the mean is the integral
    c, err = s["cone"], est_even - truth
    outside = [f(np.abs(err[o])) if o.any() else float("nan") for o in (s["outside"] & (truth >= -20), s["outside"] & (truth >= -30)) for f in (lambda a: float(np.sqrt(np.mean(a * a))), np.max)]
    dA2 = (10 ** (est_even / 20) - 10 ** (truth / 20)) ** 2  # equivalent error signal, squared: amplitudes against the true peak
    main, out = s["main"] & m, ~s["main"] & m
    masked = out & (truth >= s["mask_db"])
    ees = [float(dA2[r].mean()) if r.any() else float("nan") for r in (main, out, masked)] + [float(main.sum() / m.sum()), float(masked.sum() / m.sum()), s["mask_db"]]
    return [100 * rmse_linear(est_even[m60], truth[m60]), 100 * float(np.sqrt(np.mean((lin(est_even[m]) - lin(truth[m])) ** 2))), power(m), power(m60),
            100 * rmse_linear(est_even[c], truth[c]) if c.any() else float("nan"), *outside, *ees]


# All cases of one array size and one number of nodes
# turns: which of the turns of evaluation_directions.py, by number. cuts_dir: where the reconstructed cuts of every case are kept (dBm,
# the true peak is 0), in the order of the rows, so that a measure can be read from them again without another run
def cases(job):
    scheme, size, n, draws, name, within, turns, cuts_dir, *rest = job
    method = rest[0] if rest else "rbf"
    rows, kept = [], []
    pts = _data()[0]
    for d, (theta0, phi0) in enumerate(pts["directions"]):
        if within < 90 and theta0 > 30:  # a beam steered further than 30 degrees does not fit within a smaller coverage
            continue
        for t in turns:
            s, turn = setting(size, n, d, t, scheme, within), float(pts["turns"].ravel()[t])
            for draw in range(draws):
                est_even, est_cuts = reconstruct(s, draw + 10000 * t, ERRORS[name], method)
                rows.append([scheme, size, n, int(theta0), int(phi0), turn, draw, *errors(s, est_even, est_cuts), name, within, *extras(s, est_even), s["uncorrected"]])
                kept.append(est_cuts.astype(np.float32))
    if cuts_dir:
        np.savez_compressed(Path(cuts_dir) / f"{scheme}_{size}_{n}_{within:g}_{name}_{turns[0]}.npz", cuts=np.array(kept), rows=np.array([r[3:7] for r in rows], float))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--draws", type=int, default=8, help="random draws per beam direction and turn of the antenna")
    p.add_argument("--sizes", type=lambda v: int(v) if v.isdigit() else v, nargs="*", default=[3, 4, 5, 6, 7, 8, 10, 12], help="elements along a side of the square array, or the name of another antenna of step3b")
    p.add_argument("--nodes", type=int, nargs="*", default=NODES)
    p.add_argument("--schemes", nargs="*", default=["slots"], help="slots (the dome's own), cone and its variants (CONE), fibonacci, spiral, igloo")
    p.add_argument("--errors", nargs="*", default=["standard"], choices=list(ERRORS), help="what the nodes are off by, see ERRORS")
    p.add_argument("--out", default="sampling_study/data/cases.csv")
    p.add_argument("--within", type=float, default=90, help="coverage angle: nodes only in slots within this many degrees from the top; 180 for every slot")
    p.add_argument("--turns", choices=["all", "even", "odd"], default="all", help="which of the antenna's turns of evaluation_directions.py: all, or every second one")
    p.add_argument("--cuts", help="folder to keep the reconstructed cuts of every case in")
    p.add_argument("--method", choices=["rbf", "rbf_averaging"], default="rbf", help="the reconstruction: the backend's RBF, or the averaging RBF")
    args = p.parse_args()
    turns = tuple(range(len(_data()[0]["turns"].ravel())))[{"all": slice(None), "even": slice(0, None, 2), "odd": slice(1, None, 2)}[args.turns]]
    if args.cuts:
        Path(args.cuts).mkdir(parents=True, exist_ok=True)
    jobs = [(k, s, n, 1 if e == "none" else args.draws, e, args.within, turns, args.cuts, args.method) for n in sorted(args.nodes, reverse=True) for s in args.sizes for k in args.schemes for e in args.errors]  # the slowest first; without errors every draw is the same
    with Pool() as pool, open(args.out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLUMNS)
        for done, rows in enumerate(pool.imap_unordered(cases, jobs), start=1):
            w.writerows(rows); f.flush()
            print(f"{done}/{len(jobs)}: {rows[0][0]}, {rows[0][1]}x{rows[0][1]}, {rows[0][2]} nodes, errors {rows[0][13]}", flush=True)

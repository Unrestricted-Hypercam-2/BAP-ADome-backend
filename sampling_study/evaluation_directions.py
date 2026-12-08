# Every direction in which the true patterns are needed, written to sampling_study/data/points.mat for MATLAB:
# the slots of the dome (what the nodes read) for every turn of the antenna, 20 000 directions evenly spread over the upper half (for the RMSE), and two
# cuts through every beam direction in steps of 0.25 degrees (for the beamwidth and the sidelobe level).
#   python sampling_study/evaluation_directions.py
import numpy as np
from scipy.io import savemat

from sampling_study.node_placements import SCHEMES
from backend.geom import cart2sph, sph2cart
from backend.positions import load_positions
from backend.synthetic import candidate_grid, uniform_subset

SLOTS = "config/slots_dome_1107.csv"  # the final layout of 7 Dec 2026
DIRECTIONS = [(0, 0), (30, 0), (45, 0), (60, 0), (30, 45), (45, 45), (60, 45), (5, 0), (10, 0)]  # theta0, phi0: along the array's side and along its diagonal; the last two just off the top, where turning the antenna does move the beam over the slots
TURNS = [2.25 * k for k in range(16)]  # how the antenna is turned about the vertical, degrees: not given, and it decides how a beam falls on the slots.
# The dome looks the same after 72 degrees and in a mirror, so only turns between 0 and 36 degrees differ
N_EVEN = 20000  # evenly spread, so about 1 degree apart and every direction counts the same in a plain RMSE
CUT_STEP = 0.25
COUNTS = [100, 200, 400, 802]             # nodes placed freely within the coverage angle, to compare with as many slots of the panels
DENSER = []


# Every placement to compare with the dome's own slots: {"scheme_n": (n, 2) theta and phi}, down to theta_max
def layouts(theta_max):
    out = {f"{name}_{n}": f(n, theta_max) for name, f in SCHEMES.items() for n in COUNTS}
    out.update({f"fibonacci_{n}": SCHEMES["fibonacci"](n, theta_max) for n in DENSER})
    out.update(old_and_new())  # added last, so the places of the earlier ones in the file do not move
    return out


# The previous dome against the new one with the same number of nodes: the 36 positions of the previous dome, as many
# slots of the new dome within the same reach from the top, and as many over the whole new dome
def old_and_new():
    old, new = load_positions("config/slots_old36.csv"), load_positions(SLOTS)
    reach = max(t for t, _ in old.values())
    top = {k: v for k, v in new.items() if v[0] <= reach}
    pick = lambda slots: np.array([slots[k] for k in sorted(uniform_subset(slots, len(old)))])
    return {f"old_{len(old)}": np.array(list(old.values())), f"newtop_{len(old)}": pick(top), f"new_{len(old)}": pick(new)}


# The two cuts through the beam direction: great circles, one in the plane of steering and one across it. Returns
# (2, K, 2) theta and phi against the angle along the cut; nan where the cut goes below the antenna's plane
def cuts(theta0, phi0):
    t, p = np.radians(theta0), np.radians(phi0)
    beam = np.array(sph2cart(theta0, phi0))
    along = np.array([np.cos(t) * np.cos(p), np.cos(t) * np.sin(p), -np.sin(t)])  # towards larger theta
    across = np.array([-np.sin(p), np.cos(p), 0.0])                              # towards larger phi
    a = np.radians(np.arange(-90, 90 + CUT_STEP, CUT_STEP))[:, None]
    out = []
    for tangent in (along, across):
        xyz = np.cos(a) * beam + np.sin(a) * tangent
        th, ph = cart2sph(xyz[:, 0], xyz[:, 1], xyz[:, 2])
        th[th > 90] = np.nan
        out.append(np.column_stack([th, ph]))
    return np.array(out)


if __name__ == "__main__":
    slots = load_positions(SLOTS)
    even = candidate_grid(N_EVEN, 90)
    lay = layouts(90)  # the free placements cover what the nodes of the main run cover: down to the antenna's plane
    placed = np.vstack(list(lay.values()))
    np.savez("sampling_study/data/layouts.npz", **lay)
    savemat("sampling_study/data/points.mat", {"placed_turned": np.array([np.column_stack([placed[:, 0], (placed[:, 1] - turn) % 360]) for turn in TURNS]),
                                         "slot_id": np.array(list(slots)), "slots": np.array(list(slots.values())), "turns": np.array(TURNS),
                                         "slots_turned": np.array([[(t, (p - turn) % 360) for t, p in slots.values()] for turn in TURNS]),  # the slots as the turned antenna sees them
                                         "even": np.array(list(even.values())), "directions": np.array(DIRECTIONS, float),
                                         "cuts": np.array([cuts(*d) for d in DIRECTIONS])})
    print(f"{len(lay)} placements with {len(placed)} points in all")
    print(f"{len(slots)} slots, {len(even)} even directions, {len(DIRECTIONS)} beam directions with 2 cuts each")

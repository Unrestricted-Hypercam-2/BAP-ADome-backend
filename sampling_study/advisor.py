# The advisor: how many nodes the dome needs for an antenna, read from the table of the analysis
# (config/advisor_table.csv of errors_vs_number_of_nodes.py: the square arrays on the final layout, nodes within 90 degrees of the
# top). Three steps: antenna size and frequency give a beamwidth, the beamwidth is placed between the two nearest test
# antennas, and the answer is the fewest nodes at which the three errors are within the targets.
import csv

import numpy as np

from backend.positions import load_positions
from backend.synthetic import uniform_subset

TARGET = {"width_pct": 10, "peak_db": 0.5, "sidelobe_db": 1.5}  # what counts as accurate unless the user says otherwise: our own choice
NAME = {"width_pct": "beamwidth", "peak_db": "peak level", "sidelobe_db": "sidelobe level"}
UNIT = {"width_pct": "%", "peak_db": "dB", "sidelobe_db": "dB"}
BEAMWIDTH = {3: 34.94, 4: 25.84, 5: 20.52, 6: 17.04, 7: 14.58, 8: 12.74, 9: 11.24, 10: 10.18, 11: 9.20, 12: 8.48}  # degrees, the test antennas, from MATLAB's beamwidth()
SLOTS, COVERAGE = "config/slots_dome_1107.csv", 90  # the final layout; nodes only in slots within this many degrees of the top
COLUMN = {"width_pct": "cut_width_pct", "peak_db": "peak_db", "sidelobe_db": "first_db"}  # where each error stands in the table: the beamwidth per cut, the first sidelobes
SPACING = {"width_pct": 0.70, "sidelobe_db": 0.54}  # largest distance between nodes in beamwidths, for the standard targets and the mean error over the 3x3 to 10x10 arrays, as in the thesis (node_spacing_rule.md with 11 and 12 gives 0.71 and 0.55)
SPACING_RANGE = (0.61, 0.83)  # the same ratio for the beamwidth, lowest and highest of the test antennas (node_spacing_rule.md)
# Nodes that meet the standard targets on average, checked in a separate run at the interpolated count and 10 % below it
# (same beam directions, turns and draws as the table; 9 December): 4x4 fails at 100, 6x6 at 210 (230 is 1.49 dB, at the
# target), 7x7 at 400, 8x8 at 370. For 9x9 the interpolation was too low: 720 nodes still fail
VERIFIED = {4: 110, 6: 230, 7: 420, 8: 410}
TOO_FEW = {9: 720}  # checked the same way and not enough: the requirement lies between this and the tested number above it
DOME_SR = 2 * np.pi * (1 - np.cos(np.radians(COVERAGE)))  # the part of the sphere the nodes cover, steradians
CM_PER_GHZ = 29.9792458             # wavelength in cm = this / frequency in GHz
BEAM_DEG = 50.8                     # beamwidth x size in wavelengths for an evenly fed antenna: 0.886 rad (standard; textbook reference to add)


# Half-power beamwidth in degrees of an evenly fed antenna of this size
def beamwidth(size_cm, freq_ghz):
    return BEAM_DEG * CM_PER_GHZ / freq_ghz / size_cm


DOME_RADIUS_CM = 78.5  # the slots are 78.2 to 78.8 cm from the centre


# Distance in cm beyond which an antenna whose largest dimension is size_cm is in its far field: 2 D^2 / wavelength
# (the usual rule; textbook reference to add)
def far_field_cm(size_cm, freq_ghz):
    return 2 * size_cm ** 2 * freq_ghz / CM_PER_GHZ


# Nodes by the spacing rule, for a beam of `width` degrees and the standard targets: evenly spread over a dome of this
# shape, no further apart than SPACING beamwidths. {"width_pct": for the beamwidth alone, "sidelobe_db": for the sidelobe level as well}
def rule(width):
    return {k: DOME_SR / np.radians(c * width) ** 2 for k, c in SPACING.items()}


# The fewest and the most nodes the rule gives for the beamwidth, over the spread of the ratio between the test antennas
def rule_range(width):
    return tuple(DOME_SR / np.radians(c * width) ** 2 for c in reversed(SPACING_RANGE))


# The table: {(size, nodes): {error: its mean over all cases, or the value that nine in ten combinations of beam
# direction and turn of the antenna stay under}}, for the square arrays with the assumed node errors
def table(path="config/advisor_table.csv", worst=False):
    return {(int(r["size"]), int(r["nodes"])): {**{k: float(r[f"{c}_{'high' if worst else 'mean'}"]) for k, c in COLUMN.items()}, "unresolved": float(r["first_db_failed"])}  # the share of first sidelobes not resolved: the sidelobe error is the mean over the others
            for r in csv.DictReader(open(path)) if r["size"].isdigit() and float(r["within"]) == COVERAGE and r["errors"] == "standard"}


# The answer for a beam of `width` degrees: the nodes needed for the errors to be within `targets` (None if all slots
# within the coverage are too few), the expected errors at that number (or with all of them), and notes on where the beam lies against the test antennas
def advise(width, targets=TARGET, tab=None, every_direction=False):
    tab = tab or table(worst=every_direction)  # every_direction: the targets hold for nine in ten combinations of beam direction and turn, not only on average
    sizes, nodes = sorted({s for s, _ in tab}, key=BEAMWIDTH.get), sorted({n for _, n in tab})  # the test antennas in the table, narrowest beam first
    w = float(np.clip(width, BEAMWIDTH[sizes[0]], BEAMWIDTH[sizes[-1]]))
    lo = max((s for s in sizes if BEAMWIDTH[s] <= w), key=BEAMWIDTH.get)
    hi = min((s for s in sizes if BEAMWIDTH[s] >= w), key=BEAMWIDTH.get)
    share = 0.0 if lo == hi else (np.log(w) - np.log(BEAMWIDTH[lo])) / (np.log(BEAMWIDTH[hi]) - np.log(BEAMWIDTH[lo]))  # of the wider one
    errors = {n: {k: (1 - share) * tab[(lo, n)][k] + share * tab[(hi, n)][k] for k in (*TARGET, "unresolved")} for n in nodes}
    enough = [n for n in nodes if all(errors[n][k] <= targets[k] for k in TARGET)]
    n = enough[0] if enough else None
    below = nodes[nodes.index(n) - 1] if n and n != nodes[0] else None  # the tested number below: the requirement lies between the two
    return {"nodes": n, "below": below, "estimate": estimate(nodes, errors, targets), "curve": errors, "errors": errors[n or nodes[-1]], "all_slots": nodes[-1], "unresolved": errors[n or nodes[-1]]["unresolved"],
            "narrower": width < BEAMWIDTH[sizes[0]] - 0.3,   # narrower than any test antenna: the answer is a lower bound
            "wider": width > BEAMWIDTH[sizes[-1]] + 0.3}     # wider than any test antenna: the answer is on the safe side


# The interpolated number of nodes at which all errors are within the targets, rounded up to 10 (None if all slots are too
# few): per error the crossing of its target on log-log axes between the tested numbers, as for the spacing rule
def estimate(nodes, errors, targets):
    from sampling_study.node_spacing_rule import crossing
    need = []
    for k in TARGET:
        e = [errors[n][k] for n in nodes]
        if all(v <= targets[k] for v in e):  # met already with the fewest tested
            need.append(nodes[0]); continue
        c = crossing(nodes, e, targets[k])
        if c is None:
            return None
        need.append(c)
    return int(np.ceil(max(need) / 10) * 10)


# The slots to fill for n nodes: {slot id: (theta, phi)}, spread evenly within the coverage angle, each one the slot farthest from those before it
def slots_to_fill(n, path=SLOTS, within=COVERAGE):
    slots = {k: v for k, v in load_positions(path).items() if v[0] <= within}
    return {k: slots[k] for k in sorted(uniform_subset(slots, n))}

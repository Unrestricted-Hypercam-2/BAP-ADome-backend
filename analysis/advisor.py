# The advisor: how many nodes the dome needs for an antenna, read from the table of the analysis
# (analysis/figures/table_summary.csv of step 14, the square arrays on the dome's own slots). Three steps: antenna size and frequency
# give a beamwidth, the beamwidth is placed between the two nearest test antennas, and the answer is the fewest nodes
# at which the three errors are within the targets.
import csv

import numpy as np

from backend.positions import load_positions
from backend.synthetic import uniform_subset

TARGET = {"width_pct": 10, "peak_db": 0.5, "sidelobe_db": 1.5}  # what counts as accurate unless the user says otherwise: our own choice
NAME = {"width_pct": "beamwidth", "peak_db": "peak level", "sidelobe_db": "sidelobe level"}
UNIT = {"width_pct": "%", "peak_db": "dB", "sidelobe_db": "dB"}
BEAMWIDTH = {3: 34.94, 4: 25.84, 5: 20.52, 6: 17.04, 7: 14.58, 8: 12.74, 9: 11.24, 10: 10.18, 11: 9.20, 12: 8.48}  # degrees, the test antennas, from MATLAB's beamwidth()
SPACING = {"width_pct": 0.75, "sidelobe_db": 0.57}  # largest distance between nodes in beamwidths, for the standard targets (beamwidth: analysis/figures/table_spacing.md, 8 orientations, 16 numbers of nodes; sidelobes: table_rule.md; 0.57 is the value of the narrower beams, on the safe side for wider ones)
SPACING_RANGE = (0.63, 0.82)  # the same ratio for the beamwidth, lowest and highest of the ten test antennas (analysis/figures/table_spacing.md)
DOME_SR = 2 * np.pi * (1 - np.cos(np.radians(116.75)))  # the part of the sphere the dome covers, steradians
CM_PER_GHZ = 29.9792458             # wavelength in cm = this / frequency in GHz
BEAM_DEG = 50.8                     # beamwidth x size in wavelengths for an evenly fed antenna: 0.886 rad (standard; textbook reference to add)


# Half-power beamwidth in degrees of an evenly fed antenna of this size
def beamwidth(size_cm, freq_ghz):
    return BEAM_DEG * CM_PER_GHZ / freq_ghz / size_cm


DOME_RADIUS_CM = 77  # the slots are 76 to 78 cm from the centre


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


# The table: {(size, nodes): {error: its mean over all beam directions, or over the worst beam direction}}
def table(path="analysis/figures/table_summary.csv", worst=False):
    return {(int(r["size"]), int(r["nodes"])): {k: float(r[f"{k}_{'worst' if worst else 'mean'}"]) for k in TARGET} for r in csv.DictReader(open(path))}


# The answer for a beam of `width` degrees: the nodes needed for the errors to be within `targets` (None if all 747 slots
# are too few), the expected errors at that number (or at 747), and notes on where the beam lies against the test antennas
def advise(width, targets=TARGET, tab=None, every_direction=False):
    tab = tab or table(worst=every_direction)  # every_direction: the targets hold in the worst of the tested beam directions, not only on average
    sizes, nodes = sorted({s for s, _ in tab}, key=BEAMWIDTH.get), sorted({n for _, n in tab})  # the test antennas in the table, narrowest beam first
    w = float(np.clip(width, BEAMWIDTH[sizes[0]], BEAMWIDTH[sizes[-1]]))
    lo = max((s for s in sizes if BEAMWIDTH[s] <= w), key=BEAMWIDTH.get)
    hi = min((s for s in sizes if BEAMWIDTH[s] >= w), key=BEAMWIDTH.get)
    share = 0.0 if lo == hi else (np.log(w) - np.log(BEAMWIDTH[lo])) / (np.log(BEAMWIDTH[hi]) - np.log(BEAMWIDTH[lo]))  # of the wider one
    errors = {n: {k: (1 - share) * tab[(lo, n)][k] + share * tab[(hi, n)][k] for k in TARGET} for n in nodes}
    enough = [n for n in nodes if all(errors[n][k] <= targets[k] for k in TARGET)]
    n = enough[0] if enough else None
    denser = None if n or targets != TARGET else int(round(rule(width)["sidelobe_db"], -2))  # by the spacing rule, which holds for the standard targets only
    return {"nodes": n, "errors": errors[n or nodes[-1]], "all_slots": nodes[-1], "denser": denser,
            "narrower": width < BEAMWIDTH[sizes[0]] - 0.3,   # narrower than any test antenna: the answer is a lower bound
            "wider": width > BEAMWIDTH[sizes[-1]] + 0.3}     # wider than any test antenna: the answer is on the safe side


# The slots to fill for n nodes: {slot id: (theta, phi)}, spread evenly, each one the slot farthest from those before it
def slots_to_fill(n, path="config/slots_dome.csv"):
    slots = load_positions(path)
    return {k: slots[k] for k in sorted(uniform_subset(slots, n))}

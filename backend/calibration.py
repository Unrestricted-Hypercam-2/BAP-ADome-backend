# Per-node calibration: one frame with a known source gives an offset per node, stored with the session and taken off
# every later frame before reconstruction. How the expected levels are obtained (reference antenna, beam aimed at
# each node, or equal illumination as a first check) is up to the lab; this only needs the numbers.
import numpy as np

from backend.detector import total_power_db


# offset = measured minus expected (dB) for every node that is in both the frame and `expected_db`, except nodes more
# than `weak_db` below the strongest expected level: there the detector floor sets the reading, not the node's gain
# shortcut: one offset per node on the summed power; per-channel offsets need a reference with known polarisation, upgrade then
def offsets_from_frame(measurement_data, expected_db, weak_db=20):
    floor = max(expected_db.values()) - weak_db if weak_db is not None and expected_db else -np.inf
    pogo_ids = [p for p in measurement_data if p in expected_db and expected_db[p] >= floor]
    measured = total_power_db([measurement_data[p] for p in pogo_ids])
    return {p: float(m - expected_db[p]) for p, m in zip(pogo_ids, measured)}


# Expected levels for the equal-illumination check: every node is expected to read the frame's mean
def equal_expected(measurement_data):
    mean = float(np.mean(total_power_db(list(measurement_data.values()))))
    return {p: mean for p in measurement_data}

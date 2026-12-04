# One measurement frame from the hub's dict to a pattern on the dome: store raw, check who answered, convert, reconstruct.
# process_frame is what the hub / GUI calls after each measurement; reprocess_frame re-runs a stored one.
import numpy as np

from backend.detector import total_power_db  # placeholder constants until subgroup 2 gives the measured curve
from backend.positions import check_frame, locate
from backend.metrics import hemisphere_grid, rbf

GRID_STEP = 2  # degrees, the reconstruction grid


# Live frame: store the raw data first, so nothing is lost if a later step fails, then reconstruct
def process_frame(measurement_data, positions, active, storage, session, frame_id, method=rbf):
    storage.add_frame(session, frame_id, measurement_data)
    return reconstruct_frame(measurement_data, positions, active, method, storage.load_offsets(session))


# Stored frame again, e.g. with another method or after a calibration change; the session's own slot table is used
def reprocess_frame(storage, session, frame_id, method=rbf):
    positions, active, _ = storage.load_session(session)
    return reconstruct_frame(storage.load_frame(session, frame_id), positions, active, method, storage.load_offsets(session))


# Check who answered, convert counts to dB, take off the per-node calibration offsets, reconstruct the pattern on the grid
def reconstruct_frame(measurement_data, positions, active, method=rbf, offsets=None):
    received, missing, unexpected = check_frame(measurement_data, active)
    located, unknown = locate(measurement_data, positions)
    theta = np.array([r["theta_deg"] for r in located])
    phi = np.array([r["phi_deg"] for r in located])
    values = total_power_db(located) - [(offsets or {}).get(r["pogo_ID"], 0.0) for r in located] if located else np.array([])
    grid_theta, grid_phi = hemisphere_grid(GRID_STEP)
    pattern = method(theta, phi, values, grid_theta, grid_phi) if len(located) >= 4 else None  # RBF needs 4 points in 3D
    return {"pattern": pattern, "theta": grid_theta, "phi": grid_phi,
            "point_theta": theta, "point_phi": phi, "values_db": values,
            "received": received, "missing": missing, "unexpected": unexpected, "unknown": unknown,
            "off_slot": [r["pogo_ID"] for r in located if "off_slot_deg" in r]}  # reported a position that is not near any slot


# Mean of several frames of one measurement: averaged counts per node over the frames it answered (the log detector is
# linear in dB, so this is a dB average), plus the spread per node as the std of its summed power in dB
def average_frames(frames):
    by_node = {}
    for frame in frames:
        for pogo_id, reading in frame.items():
            by_node.setdefault(pogo_id, []).append(reading)
    mean, spread = {}, {}
    for pogo_id, readings in by_node.items():
        mean[pogo_id] = {**readings[0], **{k: float(np.mean([r[k] for r in readings])) for k in ("antenna_1_avg", "antenna_2_avg")}}
        spread[pogo_id] = float(np.std(total_power_db(readings))) if len(readings) > 1 else 0.0
    return mean, spread

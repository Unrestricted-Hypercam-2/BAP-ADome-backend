# Node-to-position mapping: slot table from CSV, active slot set, and sorting a frame into received / missing / unexpected.
import csv

import numpy as np

from backend.geom import angular_distance, cart2sph

SLOT_TOLERANCE_DEG = 3.0  # our own choice: about half the 5.9 degrees between neighbouring slots of the new dome


# Read the position table (pogo_id, theta_deg, phi_deg) into {pogo_id: (theta, phi)}
def load_positions(path):
    positions = {}
    with open(path, newline="") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):  # start=2: line 1 is the header
            pogo_id = int(row["pogo_id"])
            theta = float(row["theta_deg"])
            phi = float(row["phi_deg"]) % 360  # e.g. -36 -> 324, same direction
            if pogo_id in positions:  # same pogo ID twice means the table is wrong
                raise ValueError(f"{path}:{line}: pogo_id {pogo_id} appears twice")
            if not 0 <= theta <= 180:  # negative theta is ambiguous, so reject it
                raise ValueError(f"{path}:{line}: theta out of range ({theta})")
            positions[pogo_id] = (theta, phi)
    return positions


# Read the active set (slots holding a node) from a CSV with one pogo_id per row
def load_active(path, positions=None):
    with open(path, newline="") as f:
        active = {int(row["pogo_id"]) for row in csv.DictReader(f)}
    if positions is not None:
        unknown = sorted(active - set(positions))  # an active slot must exist in the slot table
        if unknown:
            raise ValueError(f"{path}: active pogo_id {unknown} not in the position table")
    return active


# Split one frame by the active set: slots with data, active slots that stayed silent, data from non-active slots
def check_frame(measurement_data, active):
    received = sorted(p for p in measurement_data if p in active)
    missing = sorted(p for p in active if p not in measurement_data)
    unexpected = sorted(p for p in measurement_data if p not in active)
    return received, missing, unexpected


# Add theta/phi to every reading: from the reading's own x, y, z when the node reports them, otherwise from the slot
# table; pogo IDs with neither are returned separately. The x, y, z are taken to be in subgroup 1's CAD frame (y up,
# origin at the centre of the sphere; an assumption until subgroup 2 confirms it), turned to ours as in import_slots.py.
# A reported position further than SLOT_TOLERANCE_DEG from every slot of the table is kept and marked with off_slot_deg
def locate(measurement_data, positions):
    located, unknown = [], []
    slots = np.array(list(positions.values())).reshape(-1, 2)
    for pogo_id, reading in measurement_data.items():
        extra = {}
        if all(k in reading for k in ("x", "y", "z")):
            theta, phi = cart2sph(float(reading["x"]), -float(reading["z"]), float(reading["y"]))
            nearest = float(angular_distance(theta, phi, slots[:, 0], slots[:, 1]).min()) if len(slots) else 0.0
            if nearest > SLOT_TOLERANCE_DEG:
                extra = {"off_slot_deg": nearest}
        elif pogo_id in positions:
            theta, phi = positions[pogo_id]
        else:
            unknown.append(pogo_id)  # report it instead of silently dropping it
            continue
        located.append({**reading, "theta_deg": float(theta), "phi_deg": float(phi), **extra})  # copy reading + add angles
    return located, unknown

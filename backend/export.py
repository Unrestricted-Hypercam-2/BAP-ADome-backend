# Export of stored frames for people who do not use this code: CSV (one row per node per frame) or MATLAB .mat
# (arrays frames x nodes), both with the raw counts, the converted power in dBm and the calibration offsets applied.
import csv

import numpy as np
from scipy.io import savemat

from backend.detector import total_power_db
from backend.positions import locate


# Rows of one session: frame, pogo_id (the slot), node_id (the board in it), theta, phi, counts, max devs, power_db (converted, offsets taken off)
def session_rows(storage, session, frames=None):
    positions, _, _ = storage.load_session(session)
    offsets = storage.load_offsets(session)
    rows = []
    for frame in frames or storage.list_frames(session):
        located, _ = locate(storage.load_frame(session, frame), positions)
        power = total_power_db(located) - [offsets.get(r["pogo_ID"], 0.0) for r in located] if located else []
        for r, p in zip(located, power):
            rows.append({"frame": frame, "pogo_id": r["pogo_ID"], "node_id": r.get("node_ID", ""), "theta_deg": r["theta_deg"], "phi_deg": r["phi_deg"],
                         "antenna_1_avg": r["antenna_1_avg"], "antenna_2_avg": r["antenna_2_avg"],
                         "antenna_1_max_dev": r["antenna_1_max_dev"], "antenna_2_max_dev": r["antenna_2_max_dev"], "power_db": float(p)})
    return rows


def export_csv(storage, session, path, frames=None):
    rows = session_rows(storage, session, frames)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    return len(rows)


# .mat: frame ids, pogo ids, theta/phi per slot, and frames x slots arrays (node_id included); NaN where a node did not answer
def export_mat(storage, session, path, frames=None):
    rows = session_rows(storage, session, frames)
    frame_ids = sorted({r["frame"] for r in rows}); pogo_ids = sorted({r["pogo_id"] for r in rows})
    fi, pi = {f: i for i, f in enumerate(frame_ids)}, {p: i for i, p in enumerate(pogo_ids)}
    arrays = {k: np.full((len(frame_ids), len(pogo_ids)), np.nan) for k in ("node_id", "antenna_1_avg", "antenna_2_avg", "power_db")}
    theta, phi = np.full(len(pogo_ids), np.nan), np.full(len(pogo_ids), np.nan)
    for r in rows:
        for k in arrays:
            arrays[k][fi[r["frame"]], pi[r["pogo_id"]]] = r[k] if r[k] != "" else np.nan
        theta[pi[r["pogo_id"]]], phi[pi[r["pogo_id"]]] = r["theta_deg"], r["phi_deg"]
    savemat(path, {"session": session, "frame_id": np.array(frame_ids, dtype=np.int64), "pogo_id": np.array(pogo_ids),
                   "theta_deg": theta, "phi_deg": phi, **arrays})
    return len(rows)

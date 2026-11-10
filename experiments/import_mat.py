# Store old-dome .mat frames (valuesdB, 2 x 36 in dBm) as sessions in the database, one session per file, e.g.
#   python experiments/import_mat.py measurements/old_dome/*.mat
# Afterwards: hub.py sessions, hub.py reprocess --session N --frame 1 --cut
import argparse
from pathlib import Path

from scipy.io import loadmat

from dome.synthetic import dbm_to_counts  # the pipeline converts counts to dBm, so dBm goes in as the matching counts
from dome.positions import load_positions
from dome.storage import Storage


# One .mat file to the hub's frame dict; sensor i of the file is pogo_id i + 1
def frame_from_mat(path):
    v = loadmat(path)["valuesdB"]
    return {i + 1: {"pogo_ID": i + 1, "node_ID": i + 1, "antenna_1_avg": float(dbm_to_counts(v[0, i])), "antenna_2_avg": float(dbm_to_counts(v[1, i])),
                    "antenna_1_max_dev": 0, "antenna_2_max_dev": 0} for i in range(v.shape[1])}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="+")
    p.add_argument("--positions", default="slot_tables/slots_old36.csv")
    p.add_argument("--db", default="measurements.db")
    args = p.parse_args()
    positions = load_positions(args.positions)
    storage = Storage(args.db)
    for f in args.files:
        frame = frame_from_mat(f)
        if set(frame) != set(positions):
            raise SystemExit(f"{f}: {len(frame)} sensors, but {args.positions} has {len(positions)} slots")
        session = storage.new_session(positions, set(positions), note=Path(f).stem)
        storage.add_frame(session, 1, frame)
        print(f"session {session} frame 1: {Path(f).name}, {len(frame)} nodes")

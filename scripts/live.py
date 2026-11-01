# Live loop for the hub: request a frame over MQTT, run it through the backend, store it, redraw the dome, e.g.
#   python scripts/live.py --broker localhost --active config/active_example.csv
# Stop with Ctrl-C. Every frame lands in the SQLite file, so the session can be reprocessed later with reprocess_frame.
import argparse

import matplotlib.pyplot as plt
import numpy as np

import mqtt_measure  # scripts/ is on the path when this file is run directly
from backend.pipeline import process_frame
from backend.plot import plot_dome
from backend.positions import load_active, load_positions
from backend.storage import Storage

p = argparse.ArgumentParser()
p.add_argument("--broker", default="localhost")
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--active", help="CSV of the pogo IDs that hold a node; default: every slot in the position table")
p.add_argument("--db", default="measurements.db")
p.add_argument("--note", default="", help="free text stored with the session")
args = p.parse_args()

positions = load_positions(args.positions)
active = load_active(args.active, positions) if args.active else set(positions)
storage = Storage(args.db)
session = storage.new_session(positions, active, args.note)
print(f"session {session} in {args.db}, {len(active)} active slots, broker {args.broker}; Ctrl-C to stop")

plt.ion()
fig, ax = plt.subplots(subplot_kw={"projection": "polar"})
bar = None
while True:
    data, frame_id = mqtt_measure.run(active, broker=args.broker)
    out = process_frame(data, positions, active, storage, session, frame_id)
    print(f"frame {frame_id:.3f}: {len(out['received'])} received, missing {out['missing']}, unexpected {out['unexpected']}")
    ax.clear()
    pattern = out["pattern"] if out["pattern"] is not None else np.full(out["theta"].shape, np.nan)  # under 4 nodes: points only
    mesh = plot_dome(ax, out["theta"], out["phi"], np.maximum(pattern, -40), points=(out["point_theta"], out["point_phi"]),
                     title=f"frame {frame_id:.0f}: {len(out['received'])}/{len(active)} nodes")
    if bar is None:
        bar = fig.colorbar(mesh, ax=ax, label="dB")
    plt.pause(0.1)

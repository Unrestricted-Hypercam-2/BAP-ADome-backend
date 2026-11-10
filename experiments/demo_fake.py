# Fake a measurement on the old 36 positions and plot it, e.g.
#   python experiments/demo_fake.py --theta0 30 --phi0 45 --missing 3 17 --active-file slot_tables/active_example.csv
import argparse

import matplotlib.pyplot as plt

from dome.detector import total_power_db
from dome.synthetic import synthetic_frame
from dome.plot import plot_points
from dome.positions import check_frame, load_active, load_positions, locate

p = argparse.ArgumentParser()
p.add_argument("--positions", default="slot_tables/slots_old36.csv")
p.add_argument("--theta0", type=float, default=0, help="beam direction")
p.add_argument("--phi0", type=float, default=0)
p.add_argument("--n", type=float, default=20, help="beam sharpness (cos^n)")
p.add_argument("--missing", type=int, nargs="*", default=[], help="active pogo IDs that send nothing")
p.add_argument("--active", type=int, nargs="*", default=None, help="pogo IDs holding a node (default: all)")
p.add_argument("--active-file", default=None, help="CSV with one pogo_id per row, instead of --active")
args = p.parse_args()

positions = load_positions(args.positions)
if args.active_file:
    active = load_active(args.active_file, positions)
else:
    active = set(positions) if args.active is None else set(args.active)
data = synthetic_frame(positions, args.theta0, args.phi0, args.n, missing=args.missing, active=active)
located, unknown = locate(data, positions)
received, missing, unexpected = check_frame(data, active)
print(f"received {len(received)}, missing {missing}, unexpected {unexpected}, unknown position {unknown}")

total_db = total_power_db(located)
total_db -= total_db.max()

plot_points(located, positions, total_db, unknown, active, title=f"Fake beam at theta={args.theta0}, phi={args.phi0}")
plt.show()

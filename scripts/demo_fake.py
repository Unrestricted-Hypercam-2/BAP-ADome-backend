import argparse

import matplotlib.pyplot as plt
import numpy as np

from backend.fake import fake_measurement, total_power_db
from backend.plot import plot_points
from backend.positions import load_positions, locate

# Fake a measurement on the old 36 positions and plot it, e.g.
#   python scripts/demo_fake.py --theta0 30 --phi0 45 --missing 3 17
p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--theta0", type=float, default=0, help="beam direction")
p.add_argument("--phi0", type=float, default=0)
p.add_argument("--n", type=float, default=20, help="beam sharpness (cos^n)")
p.add_argument("--missing", type=int, nargs="*", default=[], help="pogo IDs that send nothing")
args = p.parse_args()

positions = load_positions(args.positions)
data = fake_measurement(positions, args.theta0, args.phi0, args.n, missing=args.missing)
located, unknown = locate(data, positions)

total_db = total_power_db(located)
total_db -= total_db.max()

plot_points(located, positions, total_db, unknown, title=f"Fake beam at theta={args.theta0}, phi={args.phi0}")
plt.show()

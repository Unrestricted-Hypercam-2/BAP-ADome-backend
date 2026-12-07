# Subgroup 1's CAD export of the dome (every place on the panels where a node can be mounted) into our slot table.
# The CAD's own theta and phi are measured from its z axis and are not used: the top of the dome is the CAD's +y axis.
# Our frame: z up (CAD +y), x along CAD +x (phi = 0), y along CAD -z, which keeps the frame right-handed. Which way
# the antenna under test faces around the vertical is not in the file, so phi = 0 is provisional. E.g.
#   python scripts/import_slots.py data/subgroup1/dome_points_spherical_def.csv        # writes config/slots_dome.csv
#   python scripts/import_slots.py data/subgroup1/dome_points_spherical_oversampled.csv --out config/slots_dome_1107.csv
import argparse
import csv
from collections import Counter

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("source", help="CAD export with the columns occurrence, point, r_mm and either dx_mm, dy_mm, dz_mm or theta_deg, phi_deg")
p.add_argument("--out", default="config/slots_dome.csv")
args = p.parse_args()

rows = list(csv.DictReader(open(args.source, encoding="utf-8-sig")))  # the export starts with a byte-order mark
col = lambda k: np.array([float(q[k]) for q in rows])
r = col("r_mm")
if "dx_mm" in rows[0]:
    x, up, minus_y = col("dx_mm"), col("dy_mm"), col("dz_mm")
else:  # the export of 7 Dec 2026 gives the points in the CAD's own origin; its r, theta, phi are about the centre of the sphere
    t, f = np.radians(col("theta_deg")), np.radians(col("phi_deg"))
    x, up, minus_y = r * np.sin(t) * np.cos(f), r * np.sin(t) * np.sin(f), r * np.cos(t)
theta = np.degrees(np.arccos(np.clip(up / r, -1, 1)))
phi = np.degrees(np.arctan2(-minus_y, x)) % 360
with open(args.out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pogo_id", "theta_deg", "phi_deg", "r_mm", "panel", "point"])  # pogo_id: the row number in the CAD file, until the panels have their own numbering
    for k, q in enumerate(rows):
        w.writerow([k + 1, f"{theta[k]:.3f}", f"{phi[k]:.3f}", f"{r[k]:.1f}", q["occurrence"], q["point"]])
panels = Counter(q["occurrence"] for q in rows)
print(f"{len(rows)} slots on {len(panels)} panels ({', '.join(f'{n} with {c}' for c, n in sorted(Counter(panels.values()).items(), reverse=True))}), "
      f"radius {r.min():.0f} to {r.max():.0f} mm")
print(f"from the top: {theta.min():.1f} to {theta.max():.1f} degrees; within 60 degrees {int((theta <= 60).sum())}, 75 degrees {int((theta <= 75).sum())}, "
      f"above the horizon {int((theta <= 90).sum())}")
print(f"wrote {args.out}")

# Write the expected level per slot for a calibration frame, from a beam pattern with known direction, width and peak, e.g.
#   python scripts/expected_levels.py --theta0 20 --phi0 214 --n 5 --peak -19.6 > expected_wr28.csv
#   python scripts/hub.py calibrate --expected expected_wr28.csv
# Use the datasheet or simulation of the reference antenna to pick n (cos^n) or ka (Airy) and the peak level in dBm.
import argparse

from backend.synthetic import airy_db, beam_db
from backend.positions import load_positions

p = argparse.ArgumentParser()
p.add_argument("--positions", default="config/slots_old36.csv")
p.add_argument("--theta0", type=float, required=True, help="beam direction, degrees from the top")
p.add_argument("--phi0", type=float, required=True)
p.add_argument("--peak", type=float, required=True, help="level at the beam peak, dBm, as the nodes should read it")
p.add_argument("--n", type=float, help="cos^n beam exponent (HPBW 30 deg ~ n=20, 60 deg ~ n=5)")
p.add_argument("--ka", type=float, help="Airy aperture size instead of cos^n")
args = p.parse_args()
if (args.n is None) == (args.ka is None):
    p.error("give exactly one of --n or --ka")
print("pogo_id,expected_db")
for pogo_id, (theta, phi) in load_positions(args.positions).items():
    gain = beam_db(theta, phi, args.theta0, args.phi0, args.n) if args.n else airy_db(theta, phi, args.theta0, args.phi0, args.ka)
    print(f"{pogo_id},{args.peak + gain:.2f}")

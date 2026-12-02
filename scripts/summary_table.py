# The summary table for someone who wants to measure an antenna with the dome: per antenna and number of nodes, the
# errors of the reconstruction over all scan states and random draws of a node study. Reads the tables that
# scripts/sweep_nodes.py writes (several are put under each other) and prints a Markdown table: mean ± spread
# (1 standard deviation) over the cases. E.g.
#   python scripts/summary_table.py                                     # RBF, from docs/figures/dome/summary_sweep.csv
#   python scripts/summary_table.py --method "Old cubic"
#   python scripts/summary_table.py --tables docs/figures/dome/why_sweep.csv --method "SH fit"
#   python scripts/summary_table.py --verdict                           # yes or no per antenna and node count, and which measure fails
import argparse
import csv

p = argparse.ArgumentParser()
p.add_argument("--tables", nargs="+", default=["docs/figures/dome/summary_sweep.csv"])
p.add_argument("--method", default="RBF")
p.add_argument("--uncalibrated", action="store_true", help="the rows without the per-node calibration")
p.add_argument("--verdict", action="store_true", help="instead: per antenna and node count, yes or the measures that miss their target")
p.add_argument("--width", type=float, default=10, help="target for the beamwidth error, %%")
p.add_argument("--sidelobes", type=float, default=1.5, help="target for the sidelobe level error, dB")
p.add_argument("--peak", type=float, default=0.5, help="target for the mean peak power error, dB either way")
p.add_argument("--save", help="also write the table to this Markdown file")
args = p.parse_args()

NAME = {"array_4x4": "4 x 4 array", "array_5x5": "5 x 5 array", "array_6x6": "6 x 6 array", "array": "8 x 8 array", "array_10x10": "10 x 10 array", "array_12x12": "12 x 12 array"}
# column, heading, decimals; the peak power error is signed, so its mean is the bias
COLUMNS = [("rms", "RMSE over the dome (dB)", 1), ("lobe", "RMSE in the main lobe (dB)", 1), ("weighted", "RMSE weighted by power (dB)", 1), ("level", "Linear RMSE (dB re peak)", 1),
           ("level_w", "Linear RMSE weighted by power (dB re peak)", 1), ("nmse", "Normalised MSE (dB)", 1), ("peak_db", "Peak power error (dB)", 2),
           ("point", "Beam direction error (°)", 1), ("width", "Beamwidth error (%)", 0), ("width_db", "Beamwidth error (dB)", 2), ("sll", "Sidelobe level error (dB)", 1)]
rows = [r for t in args.tables for r in csv.DictReader(open(t)) if r["method"] == args.method and r["calibrated"] == ("0" if args.uncalibrated else "1")]
if not rows:
    raise SystemExit(f"no rows for {args.method} in {args.tables}")
COLUMNS = [c for c in COLUMNS if f"{c[0]}_mean" in rows[0]]  # a table made before a column existed simply lacks it
order = lambda r: (list(NAME).index(r["type"]) if r["type"] in NAME else -1, int(r["nodes"]))
if args.verdict:  # the targets against the means; the peak power error is signed, so its size counts
    checks = [("beamwidth", "width", " %", args.width, 0), ("sidelobe level", "sll", " dB", args.sidelobes, 1), ("peak power", "peak_db", " dB", args.peak, 1)]
    print(f"{args.method}: measured accurately when the beamwidth is within {args.width:g} %, the sidelobe level within {args.sidelobes:g} dB and the peak power within {args.peak:g} dB\n")
    print("| Antenna | Nodes | Measured accurately? |\n|---|---|---|")
    for r in sorted(rows, key=order):
        miss = [f"{name} {float(r[f'{k}_mean']):{'+' if k == 'peak_db' else ''}.{d}f}{unit}" for name, k, unit, target, d in checks
                if r[f"{k}_mean"] != "nan" and abs(float(r[f"{k}_mean"])) > target]
        print(f"| {NAME.get(r['type'], r['type'])} | {r['nodes']} | " + ("no: " + ", ".join(miss) if miss else "yes") + " |")
    raise SystemExit
cell = lambda r, k, d: "n/a" if r[f"{k}_mean"] == "nan" else f"{float(r[f'{k}_mean']):.{d}f} ± {float(r[f'{k}_std']):.{d}f}"
lines = ["| Antenna | Nodes | " + " | ".join(h for _, h, _ in COLUMNS) + " |", "|---|---|" + "---|" * len(COLUMNS)]
for r in sorted(rows, key=order):
    lines.append(f"| {NAME.get(r['type'], r['type'])} | {r['nodes']} | " + " | ".join(cell(r, k, d) for k, _, d in COLUMNS) + " |")
print(f"{args.method}, {'without' if args.uncalibrated else 'with'} calibration: mean ± spread (1 standard deviation) over all scan states and draws\n")
print("\n".join(lines))
if args.save:
    open(args.save, "w").write("\n".join(lines) + "\n"); print(f"\nwrote {args.save}")

# The sampling study: reconstruction error against the number of evenly spread nodes, per antenna type, for the four
# candidate methods, with every node carrying a random gain error, with and without relative calibration. One figure
# per antenna type and a CSV of every curve, which the advisor reads. E.g.
#   python scripts/sweep_nodes.py                       # all five types, ~5 minutes
#   python scripts/sweep_nodes.py --types horn --nodes 20 40 80 --seeds 1
#   python scripts/sweep_nodes.py --set variants        # the same study for the variants of RBF and Slepian
import argparse
import csv
from functools import partial
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.interpolation import cubic_old, lobe_rbf, rbf, slepian
from backend.metrics import beamwidth_deg, hemisphere_grid, peak_error, rms_error_db, rms_error_lin
from backend.positions import locate
from backend.plot import METHOD_STYLE
from backend.synthetic import ANTENNAS, beam_db, candidate_grid, displaced, draw_node_errors, nonuniform_subset, synthetic_frame, uniform_subset

SETS = {"methods": {"Old cubic": cubic_old, "RBF": rbf, "Slepian": slepian, "Lobe+RBF": lobe_rbf},
        "rbf": {"RBF": rbf},
        # the building block of the spline: the thin plate we use against the simpler linear and the stiffer cubic one
        "kernels": {"RBF": rbf, "RBF, linear kernel": partial(rbf, kernel="linear"), "RBF, cubic kernel": partial(rbf, kernel="cubic")},  # the chosen method alone: fast, for the placement study
        # what the spline is fitted to, whether it is smoothed to the known node error, and the harmonic fit without the horizon ring
        "variants": {"RBF": rbf, "RBF, smoothed": rbf, "RBF in power": partial(rbf, domain="power"),
                     "RBF in amplitude": partial(rbf, domain="amplitude"), "RBF in amplitude, smoothed": partial(rbf, domain="amplitude"),
                     "Slepian": slepian, "Slepian, no ring": partial(slepian, pad_db=None)}}
VARIANT_STYLE = {"RBF, linear kernel": ("#2a78d6", "o"), "RBF, cubic kernel": ("#eda100", "D"), "RBF, smoothed": ("#1baf7a", "s"), "RBF in power": ("#2a78d6", "o"), "RBF in amplitude": ("#eda100", "D"),
                 "RBF in amplitude, smoothed": ("#eda100", "s"), "Slepian, no ring": ("#008300", "s")}
DIRECTIONS = [(0, 0), (20, 45), (20, 225), (40, 100), (40, 280), (55, 160)]  # where the beam points

p = argparse.ArgumentParser()
p.add_argument("--set", default="methods", choices=list(SETS), help="which candidates to compare")
p.add_argument("--smooth-db", type=float, default=0.5, help="node error left after calibration, dB; the smoothed variants are matched to it")
p.add_argument("--types", nargs="*", default=list(ANTENNAS), choices=list(ANTENNAS))
p.add_argument("--nodes", type=int, nargs="*", default=[10, 15, 20, 30, 40, 60, 80, 120, 160, 200])
p.add_argument("--seeds", type=int, default=2, help="random draws of node errors and noise per direction")
p.add_argument("--noise", type=float, default=0.3, help="noise per reading, dB")
p.add_argument("--node-db", type=float, default=2.0, help="std of the gain error per node, dB")
p.add_argument("--channel-db", type=float, default=0.5, help="std of the extra error per channel, dB")
p.add_argument("--step", type=float, default=3, help="evaluation grid step, degrees")
p.add_argument("--theta-max", type=float, default=75, help="outermost slot ring, degrees; errors are scored up to here")
p.add_argument("--focus", type=float, default=0, help="fraction of the nodes placed nearest the beam direction; 0 = all evenly spread")
p.add_argument("--pos-deg", type=float, default=0, help="RMS error of the node positions, degrees: where a node sits against where the table says")
p.add_argument("--out", type=Path, default=Path("docs/figures"))
p.add_argument("--replot", action="store_true", help="skip the sweep, redraw the figures from the CSV in --out")
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
CANDIDATES = SETS[args.set]
prefix = "nodes" if args.set == "methods" else args.set  # nodes_sweep.csv, nodes_<type>.png as before; variants_... for the variants

GT, GP = hemisphere_grid(args.step)
grid = candidate_grid(200, args.theta_max)
rows = []
if args.replot:
    rows = [{k: (v if k in ("type", "method") else float(v)) for k, v in r.items()} for r in csv.DictReader(open(args.out / f"{prefix}_sweep.csv"))]
    rows = [{**r, "nodes": int(r["nodes"]), "calibrated": int(r["calibrated"])} for r in rows]
    args.types = [t for t in ANTENNAS if any(r["type"] == t for r in rows)]
    args.nodes = sorted({r["nodes"] for r in rows})
    CANDIDATES = {m: None for m in dict.fromkeys(r["method"] for r in rows)}
  # one per (type, nodes, method, calibrated): mean and std over directions x seeds
for name in ([] if args.replot else args.types):
    pattern = ANTENNAS[name]
    for n in args.nodes:
        err = {(m, cal): {"rms": [], "lobe": [], "level": [], "peak": [], "hpbw": []} for m in CANDIDATES for cal in (False, True)}
        L = min(12, int(np.sqrt(2 * n)) - 1)  # harmonic degree for the Slepian fit grows with the nodes: (L+1)^2 / 2 concentrated functions <= n
        for t0, p0 in DIRECTIONS:
            chosen = nonuniform_subset(grid, n, t0, p0, args.focus) if args.focus else uniform_subset(grid, n)
            positions = {k: grid[k] for k in sorted(chosen)}  # where the slot table says the nodes are
            truth = pattern(GT, GP, t0, p0)
            # the calibration source is a wide low-gain antenna at the zenith, as in the 2021 dome paper, so every node to 75 degrees
            # is within 12 dB of its peak and gets an offset; the antenna under test itself would leave the nodes behind its beam uncalibrated
            reference = lambda t, f: beam_db(t, f, 0, 0, 2)
            expected = {k: float(reference(t, f)) for k, (t, f) in positions.items()}  # true level at every node, for the calibration frame
            for seed in range(args.seeds):
                node_err, chan_err = draw_node_errors(positions, args.node_db, args.channel_db, seed)
                pat = lambda t, f: pattern(t, f, t0, p0)
                real = displaced(positions, args.pos_deg, seed)  # where the nodes really are; the processing keeps using the table
                frame = synthetic_frame(real, noise_db=args.noise, seed=seed, pattern=pat, node_offsets=node_err, channel_offsets=chan_err)
                cal_frame = synthetic_frame(real, noise_db=args.noise, seed=seed + 1000, pattern=reference, node_offsets=node_err, channel_offsets=chan_err,
                                            pol_split=0.5)  # the calibration source is polarised differently from the antenna under test, so the channel error is only partly removed
                offsets = offsets_from_frame(cal_frame, expected)
                located, _ = locate(frame, positions)
                th, ph = [r["theta_deg"] for r in located], [r["phi_deg"] for r in located]
                raw = total_power_db(located)
                for m, f in CANDIDATES.items():
                    for cal in (False, True):
                        vals = raw - [offsets[r["pogo_ID"]] for r in located] if cal else raw  # same conversion as the pipeline, on this grid
                        kw = {"L": L} if m.startswith("Slepian") else {}
                        if "smoothed" in m:  # the error per node the spline may miss the samples by: small after calibration, the full node error without
                            kw["noise_db"] = args.smooth_db if cal else float(np.hypot(args.node_db, args.smooth_db))
                        est = f(th, ph, vals, GT, GP, **kw)
                        err[(m, cal)]["rms"].append(rms_error_db(est, truth, GT, theta_max=args.theta_max))
                        err[(m, cal)]["lobe"].append(rms_error_db(est, truth, GT, theta_max=args.theta_max, above_db=20))  # main lobe only
                        err[(m, cal)]["level"].append(10 * np.log10(rms_error_lin(est, truth, GT, theta_max=args.theta_max)))  # error level re peak, dB
                        err[(m, cal)]["peak"].append(peak_error(est, truth, GT, GP)[0])
                        err[(m, cal)]["hpbw"].append(beamwidth_deg(est, GT, GP) - beamwidth_deg(truth, GT, GP))
        for (m, cal), e in err.items():
            rows.append({"type": name, "nodes": n, "method": m, "calibrated": int(cal),
                         **{f"{k}_mean": float(np.mean(v)) for k, v in e.items()}, **{f"{k}_std": float(np.std(v)) for k, v in e.items()}})
        best = min((r for r in rows if r["type"] == name and r["nodes"] == n and r["calibrated"]), key=lambda r: r["lobe_mean"])
        print(f"{name:11} {n:4d} nodes: best main-lobe {best['method']:9} {best['lobe_mean']:.2f} dB; "
              + "  ".join(f"{m} {np.mean(err[(m, True)]['lobe']):.2f}/{np.mean(err[(m, False)]['lobe']):.2f}" for m in CANDIDATES))

if not args.replot:
    with open(args.out / f"{prefix}_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# One figure per antenna type, two panels: error in the main lobe and error of the beam direction, against the number
# of nodes. The four methods with calibration as solid lines, RBF without calibration as the one dashed line.
TITLE = {"dipole": "Short dipole, doughnut pattern", "half_wave_dipole": "Half-wave dipole, doughnut pattern", "patch": "Patch antenna, 60 degree beam", "horn": "Horn-like antenna, 30 degree beam",
         "narrow_horn": "Narrow horn-like antenna, 20 degree beam",
         "array": "8 x 8 array, 13 degree beam with sidelobes", "fan": "8 x 2 array, fan beam 13 x 50 degrees"}
for name in args.types:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
    sel = lambda m, cal: sorted((r for r in rows if r["type"] == name and r["method"] == m and r["calibrated"] == int(cal)), key=lambda r: r["nodes"])
    for m in CANDIDATES:
        color, marker = METHOD_STYLE.get(m) or VARIANT_STYLE[m]
        c = sel(m, True)
        ax1.plot([r["nodes"] for r in c], [r["lobe_mean"] for r in c], "-", color=color, marker=marker, ms=5, lw=1.8, label=m)
        if m == "RBF":  # the method the dome uses: its spread over beam directions and random draws, one standard deviation each way
            ax1.fill_between([r["nodes"] for r in c], [r["lobe_mean"] - r["lobe_std"] for r in c], [r["lobe_mean"] + r["lobe_std"] for r in c],
                             color=color, alpha=0.2, lw=0, label="RBF, spread over directions and draws")
        ax2.plot([r["nodes"] for r in c], [r["peak_mean"] for r in c], "-", color=color, marker=marker, ms=5, lw=1.8, label=m)
    u = sel("RBF", False)
    ax1.plot([r["nodes"] for r in u], [r["lobe_mean"] for r in u], "--", color="black", lw=1.2, label="RBF without calibration")
    ax2.plot([r["nodes"] for r in u], [r["peak_mean"] for r in u], "--", color="black", lw=1.2, label="RBF without calibration")
    ax1.axhline(1.0, color="gray", lw=1); ax1.text(args.nodes[-1], 1.05, "1 dB target", ha="right", va="bottom", fontsize=9, color="gray")
    ax1.set_ylabel("RMS error in the main lobe (dB)"); ax2.set_ylabel("Error of the beam direction (degrees)")
    ax1.set_ylim(0, min(12, ax1.get_ylim()[1])); ax2.set_ylim(0, None)
    for ax in (ax1, ax2):
        ax.set_xlabel("Number of nodes, evenly spread over the dome"); ax.set_xscale("log"); ax.set_xticks(args.nodes); ax.set_xticklabels(args.nodes)
        ax.minorticks_off(); ax.grid(alpha=0.25)
    ax1.legend(fontsize=9, frameon=False)
    fig.suptitle(f"{TITLE.get(name, name)}: reconstruction error against number of nodes (with calibration unless stated)", fontsize=11)
    fig.savefig(args.out / f"{prefix}_{name}.png", dpi=130); plt.close(fig)

# First node count where a curve of (nodes, error) drops below the target, interpolated over log(nodes) between the two
# tested counts on either side, as the advisor does: the first tested count alone flips when a curve sits on the target
def crossing(curve, target):
    for k, (n, e) in enumerate(curve):
        if e < target:
            if k == 0:
                return n
            n0, e0 = curve[k - 1]
            return int(round(np.exp(np.log(n0) + (np.log(n) - np.log(n0)) * (e0 - target) / (e0 - e))))
    return "-"


for key, label in (("lobe_mean", "main-lobe RMS < 1 dB"), ("level_mean", "error level < -20 dB re peak")):
    print(f"\nnodes needed for {label}, calibrated: where the mean curve crosses the target, interpolated between the tested counts (- = not reached):")
    print(f"{'type':12}" + "".join(f"{m:>{max(11, len(m) + 2)}}" for m in CANDIDATES))
    for name in args.types:
        line = f"{name:12}"
        for m in CANDIDATES:
            curve = sorted((r["nodes"], r[key]) for r in rows if r["type"] == name and r["method"] == m and r["calibrated"])
            line += f"{crossing(curve, 1.0 if key == 'lobe_mean' else -20.0):>{max(11, len(m) + 2)}}"
        print(line)

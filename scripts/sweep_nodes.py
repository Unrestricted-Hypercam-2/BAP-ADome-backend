# The sampling study: reconstruction error against the number of evenly spread nodes, per antenna type (the patterns
# come from MATLAB, see backend/synthetic.py), for the
# candidate methods, with every node carrying a random gain error, with and without relative calibration. The errors
# are those of the antenna measures: beam direction, beamwidth and sidelobe level. One figure per antenna type and a
# CSV of every curve, which the advisor reads; the same errors are also kept per steering angle, per random draw and per
# beam direction. E.g.
#   python scripts/sweep_nodes.py                       # all types
#   python scripts/sweep_nodes.py --types horn --nodes 20 40 80 --seeds 1
#   python scripts/sweep_nodes.py --set variants        # the same study for the variants of RBF and Slepian
#   python scripts/sweep_nodes.py --positions config/slots_old36.csv   # on a real slot table instead of the study's own grid
#   python scripts/sweep_nodes.py --steer-u 0 0.2 0.4 0.6 0.8          # beam directions in equal steps of u = sin(theta), 8 around the dome at each
#   python scripts/sweep_nodes.py --steer-grid 0.1                     # beam directions on a square grid in u and v, out to sin(theta) = 0.8: for the scan map
import argparse
import csv
from functools import partial
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from backend.advisor import reach
from backend.calibration import offsets_from_frame
from backend.detector import total_power_db
from backend.interpolation import cubic_old, lobe_rbf, rbf, sh_fit, slepian
from backend.metrics import beamwidth_deg, hemisphere_grid, main_lobe, peak_error, pointing_error, shape_errors, sidelobe_level
from backend.positions import load_positions, locate
from backend.plot import METHOD_STYLE, SHOWN
from backend.synthetic import ANTENNAS, POL_SPLIT, beam_db, candidate_grid, displaced, draw_node_errors, nonuniform_subset, synthetic_frame, uniform_subset

SETS = {"methods": {"Old cubic": cubic_old, "RBF": rbf, "SH fit": sh_fit, "RBF in dB": partial(rbf, domain="db"), "Slepian": slepian, "Lobe+RBF": lobe_rbf},  # RBF as the dome uses it, and fitted to the dB values as it was before
        "rbf": {"RBF": rbf},
        "summary": {"Old cubic": cubic_old, "RBF": rbf, "SH fit": sh_fit},  # for the summary table: the previous dome's method, ours and the textbook one
        # can the harmonic fit be tuned? Fitted to the root of the amplitude as RBF is, with a weaker or a stronger penalty on
        # the fine shapes, and with no more shapes than there are nodes
        "harmonics": {"RBF": rbf, "SH fit": sh_fit, "SH fit, weak penalty": partial(sh_fit, reg=1e-4), "SH fit, strong penalty": partial(sh_fit, reg=1e-2),
                      "SH fit, root amplitude": partial(sh_fit, domain="root_amplitude"),
                      "SH fit, root amplitude, weak penalty": partial(sh_fit, domain="root_amplitude", reg=1e-4),
                      "SH fit, root amplitude, strong penalty": partial(sh_fit, domain="root_amplitude", reg=1e-2),
                      "SH fit, root amplitude, fewer shapes": partial(sh_fit, domain="root_amplitude")},
        # second round: the strong penalty came out best, so stronger still, and with the cap on the degree raised from 12 to 20
        "harmonics2": {"RBF": rbf, "SH fit, root amplitude, strong penalty": partial(sh_fit, domain="root_amplitude", reg=1e-2),
                       "SH fit, root amplitude, penalty 0.1": partial(sh_fit, domain="root_amplitude", reg=1e-1),
                       "SH fit, root amplitude, penalty 1": partial(sh_fit, domain="root_amplitude", reg=1.0),
                       "SH fit, root amplitude, strong penalty, more shapes": partial(sh_fit, domain="root_amplitude", reg=1e-2),
                       "SH fit, root amplitude, penalty 0.1, more shapes": partial(sh_fit, domain="root_amplitude", reg=1e-1),
                       "SH fit, root amplitude, penalty 1, more shapes": partial(sh_fit, domain="root_amplitude", reg=1.0)},
        # the comparison for "why RBF": the previous dome's method, ours, the harmonic fit as it was and its two best tuned versions
        "why": {"Old cubic": cubic_old, "RBF": rbf, "SH fit": sh_fit, "SH fit, root amplitude, strong penalty": partial(sh_fit, domain="root_amplitude", reg=1e-2),
                "SH fit, root amplitude, penalty 0.1, more shapes": partial(sh_fit, domain="root_amplitude", reg=1e-1)},
        "shown": {"Old cubic": cubic_old, "RBF": rbf},  # the two the figures show: the previous dome's method and ours
        # the building block of the spline: the thin plate we use against the simpler linear and the stiffer cubic one
        "kernels": {"RBF": rbf, "RBF, linear kernel": partial(rbf, kernel="linear"), "RBF, cubic kernel": partial(rbf, kernel="cubic")},  # the chosen method alone: fast, for the placement study
        # what the spline is fitted to, whether it is smoothed to the known node error, and the harmonic fit without the horizon ring
        "variants": {"RBF": rbf, "RBF, smoothed": rbf, "RBF in dB": partial(rbf, domain="db"), "RBF in power": partial(rbf, domain="power"),
                     "RBF in amplitude": partial(rbf, domain="amplitude"), "RBF in amplitude, smoothed": partial(rbf, domain="amplitude"),
                     "Slepian": slepian, "Slepian, no ring": partial(slepian, pad_db=None)}}
VARIANT_STYLE = {"RBF, linear kernel": ("#2a78d6", "o"), "RBF, cubic kernel": ("#eda100", "D"), "RBF, smoothed": ("#1baf7a", "s"), "RBF in power": ("#2a78d6", "o"), "RBF in amplitude": ("#eda100", "D"),                 "RBF in amplitude, smoothed": ("#eda100", "s"), "Slepian, no ring": ("#008300", "s")}
DIRECTIONS = [(0, 0), (20, 45), (20, 225), (40, 100), (40, 280), (55, 160)]  # where the beam points

p = argparse.ArgumentParser()
p.add_argument("--set", default="methods", choices=list(SETS), help="which candidates to compare")
p.add_argument("--smooth-db", type=float, default=0.5, help="node error left after calibration, dB; the smoothed variants are matched to it")
p.add_argument("--types", nargs="*", default=list(ANTENNAS), choices=list(ANTENNAS))
p.add_argument("--nodes", type=int, nargs="*", default=[10, 15, 20, 30, 40, 60, 80, 120, 160, 200, 300, 400])
p.add_argument("--seeds", type=int, default=2, help="random draws of node errors and noise per direction")
p.add_argument("--noise", type=float, default=0.3, help="noise per reading, dB")
p.add_argument("--node-db", type=float, default=2.0, help="std of the gain error per node, dB")
p.add_argument("--channel-db", type=float, default=0.5, help="std of the extra error per channel, dB")
p.add_argument("--step", type=float, default=2, help="evaluation grid step, degrees")
p.add_argument("--theta-max", type=float, help="how far from the top the nodes go, degrees: 75 by default, the outermost slot with --positions")
p.add_argument("--score-max", type=float, help="how far from the top the errors are scored, degrees; as far as the nodes go by default")
p.add_argument("--pol-split", type=float, default=POL_SPLIT, help="fraction of the power of the antenna under test that lands on a node's first antenna; an assumption of ours, the default is 0.8")
p.add_argument("--focus", type=float, default=0, help="fraction of the nodes placed nearest the beam direction; 0 = all evenly spread")
p.add_argument("--pos-deg", type=float, default=0, help="RMS error of the node positions, degrees: where a node sits against where the table says")
p.add_argument("--positions", help="slot table CSV (pogo_id, theta_deg, phi_deg) to place the nodes on, instead of the study's own 200 evenly spread positions")
p.add_argument("--steer-u", type=float, nargs="*", help="steer the beam in these steps of u = sin(theta) instead of the six fixed directions; an array's pattern shifts by u when steered")
p.add_argument("--steer-grid", type=float, help="steer the beam to every point of a square grid in u and v with this step, evenly spread, for scripts/scan_map.py")
p.add_argument("--steer-max", type=float, default=0.8, help="with --steer-grid: how far the grid goes, as sin(theta)")
p.add_argument("--around", type=int, default=8, help="with --steer-u: beam directions around the dome per steering angle")
p.add_argument("--turn", action="store_true", help="fill another even selection of the slots in every random draw, instead of the same slots every time")
p.add_argument("--out", type=Path, default=Path("docs/figures"))
p.add_argument("--replot", action="store_true", help="skip the sweep, redraw the figures from the CSV in --out")
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
CANDIDATES = SETS[args.set]
prefix = "nodes" if args.set == "methods" else args.set  # nodes_sweep.csv, nodes_<type>.png as before; variants_... for the variants

if args.steer_u is not None:  # the top once; each further ring turned a quarter step on, so the beam does not always lie in the same plane of the array
    DIRECTIONS = [(float(np.degrees(np.arcsin(u))), (k + 0.25 * i) * 360 / args.around) for i, u in enumerate(args.steer_u) for k in range(args.around if u else 1)]
    print(f"{len(DIRECTIONS)} beam directions, steered to {', '.join(f'{t:.1f}' for t in sorted({t for t, _ in DIRECTIONS}))} degrees from the top")
if args.steer_grid:  # counted in whole steps, so the grid is exact and its outermost points are kept
    k = int(round(args.steer_max / args.steer_grid))
    DIRECTIONS = [(float(np.degrees(np.arcsin(np.hypot(i, j) * args.steer_grid))), float(np.degrees(np.arctan2(j, i)) % 360))
                  for i in range(-k, k + 1) for j in range(-k, k + 1) if np.hypot(i, j) <= k + 1e-9]
    print(f"{len(DIRECTIONS)} beam directions on a grid of {args.steer_grid:g} in u and v, out to sin(theta) = {args.steer_max:g}")
GT, GP = hemisphere_grid(args.step)
if args.positions:  # a real slot table: the nodes can only sit where it has a slot, as far from the top as --theta-max allows
    grid = {k: (t, f) for k, (t, f) in load_positions(args.positions).items() if args.theta_max is None or t <= args.theta_max}
    args.theta_max = args.theta_max or max(t for t, _ in grid.values())
    print(f"{args.positions}: {len(grid)} positions out to {args.theta_max:.0f} degrees; node counts left out: {[n for n in args.nodes if n > len(grid)]}")
    args.nodes = [n for n in args.nodes if n <= len(grid)]
else:
    args.theta_max = args.theta_max or 75
    grid = candidate_grid(200, args.theta_max)
score = args.score_max or args.theta_max  # the part of the dome the errors are taken over
if args.score_max:
    print(f"errors scored out to {score:.0f} degrees")
rows, by_steer, by_draw, by_way = [], [], [], []  # the same errors per steering angle, per random draw and per beam direction
if args.replot:
    rows = [{k: (v if k in ("type", "method") else float(v)) for k, v in r.items()} for r in csv.DictReader(open(args.out / f"{prefix}_sweep.csv"))]
    rows = [{**r, "nodes": int(r["nodes"]), "calibrated": int(r["calibrated"])} for r in rows]
    args.types = [t for t in ANTENNAS if any(r["type"] == t for r in rows)]
    args.nodes = sorted({r["nodes"] for r in rows})
    CANDIDATES = {m: None for m in dict.fromkeys(r["method"] for r in rows)}
    if (args.out / f"{prefix}_draws.csv").exists():
        by_draw = [{k: (v if k in ("type", "method") else float(v)) for k, v in r.items()} for r in csv.DictReader(open(args.out / f"{prefix}_draws.csv"))]
  # one per (type, nodes, method, calibrated): mean and std over directions x seeds
for name in ([] if args.replot else args.types):
    pattern = ANTENNAS[name]
    for n in args.nodes:
        err = {(m, cal): {k: [] for k in ("rms", "lobe", "level", "nmse", "weighted", "level_w", "peak", "peak_db", "hpbw", "point", "point_rel", "width", "width_db", "sll")} for m in CANDIDATES for cal in (False, True)}
        steer, draw, way, layouts = [], [], [], {}  # the steering angle, the random draw and the beam direction of every case, in the order the errors are appended
        L = min(12, int(np.sqrt(2 * n)) - 1)  # harmonic degree for the harmonic fits grows with the nodes: (L+1)^2 / 2 concentrated functions <= n
        for t0, p0 in DIRECTIONS:
            pool = grid if n <= len(grid) else candidate_grid(n, args.theta_max)  # more nodes than the 200 candidates: that many evenly spread positions of their own
            chosen = nonuniform_subset(pool, n, t0, p0, args.focus) if args.focus else uniform_subset(pool, n)
            positions = {k: pool[k] for k in sorted(chosen)}  # where the slot table says the nodes are
            truth = pattern(GT, GP, t0, p0)
            width, lobe = beamwidth_deg(truth, GT, GP), main_lobe(truth, GT, GP)  # the true beamwidth, and where the true main lobe ends
            sidelobes = sidelobe_level(truth, lobe, GT, score)                    # nan for a pattern without sidelobes
            # the calibration source is a wide low-gain antenna at the zenith, as in the 2021 dome paper, so every node to 75 degrees
            # is within 12 dB of its peak and gets an offset; the antenna under test itself would leave the nodes behind its beam uncalibrated
            reference = lambda t, f: beam_db(t, f, 0, 0, 2)
            expected = {k: float(reference(t, f)) for k, (t, f) in positions.items()}  # true level at every node, for the calibration frame
            for seed in range(args.seeds):
                steer.append((round(t0, 1),)); draw.append((seed,)); way.append((round(t0, 1), round(p0 % 360, 2)))
                if args.turn:  # this draw's own selection of the slots, the same for every beam direction
                    if seed not in layouts:
                        layouts[seed] = {k: pool[k] for k in sorted(uniform_subset(pool, n, seed=seed))}
                    positions = layouts[seed]
                    expected = {k: float(reference(t, f)) for k, (t, f) in positions.items()}
                node_err, chan_err = draw_node_errors(positions, args.node_db, args.channel_db, seed)
                pat = lambda t, f: pattern(t, f, t0, p0)
                real = displaced(positions, args.pos_deg, seed)  # where the nodes really are; the processing keeps using the table
                frame = synthetic_frame(real, noise_db=args.noise, seed=seed, pattern=pat, node_offsets=node_err, channel_offsets=chan_err, pol_split=args.pol_split)
                cal_frame = synthetic_frame(real, noise_db=args.noise, seed=seed + 1000, pattern=reference, node_offsets=node_err, channel_offsets=chan_err,
                                            pol_split=0.5)  # the calibration source is polarised differently from the antenna under test, so the channel error is only partly removed
                offsets = offsets_from_frame(cal_frame, expected)
                common = float(np.median(list(offsets.values())))  # a node too far down for the reference antenna gets no offset of its own: it keeps its own error
                offsets = {k: offsets.get(k, common) for k in positions}
                located, _ = locate(frame, positions)
                th, ph = [r["theta_deg"] for r in located], [r["phi_deg"] for r in located]
                raw = total_power_db(located)
                for m, f in CANDIDATES.items():
                    for cal in (False, True):
                        vals = raw - [offsets[r["pogo_ID"]] for r in located] if cal else raw  # same conversion as the pipeline, on this grid
                        kw = {"L": L} if m.startswith("Slepian") or m.startswith("SH fit") else {}
                        if "more shapes" in m:
                            kw["L"] = min(20, int(np.sqrt(2 * n)) - 1)  # the same rule, with the cap raised from degree 12 to 20
                        if "fewer shapes" in m:
                            kw["L"] = min(12, int(np.sqrt(n)) - 1)  # (L+1)^2 shapes <= n nodes
                        if "smoothed" in m:  # the error per node the spline may miss the samples by: small after calibration, the full node error without
                            kw["noise_db"] = args.smooth_db if cal else float(np.hypot(args.node_db, args.smooth_db))
                        est = f(th, ph, vals, GT, GP, **kw)
                        for k, v in shape_errors(est, truth, GT, theta_max=score).items():  # rms, lobe, level, nmse, weighted, level_w: the shapes, each relative to its own peak
                            err[(m, cal)][k].append(v)
                        off, high = peak_error(est, truth, GT, GP)
                        err[(m, cal)]["peak"].append(off)
                        err[(m, cal)]["peak_db"].append(high)  # peak power of the reconstruction minus the true one, signed: the mean is the bias
                        err[(m, cal)]["hpbw"].append(beamwidth_deg(est, GT, GP) - width)
                        # the antenna measures: beam direction in degrees and in % of the beamwidth, beamwidth in %, sidelobe level in dB
                        err[(m, cal)]["point"].append(pointing_error(est, truth, GT, GP))
                        err[(m, cal)]["point_rel"].append(100 * err[(m, cal)]["point"][-1] / width)
                        err[(m, cal)]["width"].append(100 * abs(err[(m, cal)]["hpbw"][-1]) / width)
                        err[(m, cal)]["width_db"].append(abs(10 * np.log10(1 + err[(m, cal)]["hpbw"][-1] / width)))  # the same as a ratio of the two beamwidths, in dB
                        err[(m, cal)]["sll"].append(abs(sidelobe_level(est, lobe, GT, score) - sidelobes))
        over = lambda f, v: float(f(v)) if np.isfinite(v).any() else float("nan")  # a type without sidelobes has no sidelobe error to average
        for (m, cal), e in err.items():
            rows.append({"type": name, "nodes": n, "method": m, "calibrated": int(cal),
                         **{f"{k}_mean": over(np.nanmean, v) for k, v in e.items()}, **{f"{k}_std": over(np.nanstd, v) for k, v in e.items()}})
            for table, columns, labels in ((by_steer, ("steer_deg",), steer), (by_draw, ("draw",), draw), (by_way, ("steer_deg", "around_deg"), way)):
                for t in sorted(set(labels)):
                    at = np.array([x == t for x in labels])
                    table.append({"type": name, "nodes": n, "method": m, "calibrated": int(cal), **dict(zip(columns, t)), "cases": int(at.sum()),
                                  **{f"{k}_mean": over(np.nanmean, np.array(v)[at]) for k, v in e.items()}, **{f"{k}_std": over(np.nanstd, np.array(v)[at]) for k, v in e.items()}})
        print(f"{name:11} {n:4d} nodes, calibrated, beamwidth % / direction % of beamwidth / sidelobes dB:  "
              + "  ".join(f"{m} {r['width_mean']:.0f}/{r['point_rel_mean']:.0f}/{r['sll_mean']:.1f}" for m in CANDIDATES
                          for r in rows[-2 * len(CANDIDATES):] if r["method"] == m and r["calibrated"]))

if not args.replot:
    with open(args.out / f"{prefix}_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for table, name in ((by_steer, "steering"), (by_draw, "draws"), (by_way, "directions")):
        with open(args.out / f"{prefix}_{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)

# One figure per antenna type: the error of the beamwidth, of the beam direction and, for a type with sidelobes, of the
# sidelobe level, against the number of nodes. The methods with calibration as solid lines, RBF without as the one dashed
# line. Of the methods set only those of SHOWN are drawn; the CSV and the tables below keep every method.
TITLE = {"dipole": "Dipole lying flat, doughnut pattern", "waveguide": "Open waveguide, 121 x 56 degree beam", "vivaldi": "Vivaldi antenna, 74 x 56 degree beam",
         "patch": "Patch antenna, 58 degree beam", "corner_reflector": "Corner reflector, 50 degree beam", "small_horn": "Small horn, 41 degree beam",
         "horn": "Horn, 29 degree beam", "dish": "Dish, 9 degree beam", "array_3x3": "3 x 3 array, 35 degree beam with sidelobes",
         "array_4x4": "4 x 4 array, 26 degree beam with sidelobes", "array_5x5": "5 x 5 array, 21 degree beam with sidelobes", "array_6x6": "6 x 6 array, 17 degree beam with sidelobes",
         "array": "8 x 8 array, 13 degree beam with sidelobes", "array_10x10": "10 x 10 array, 10 degree beam with sidelobes",
         "array_12x12": "12 x 12 array, 8 degree beam with sidelobes", "fan": "8 x 2 array, fan beam 13 x 55 degrees"}
PANELS = [("width", "Error of the half-power beamwidth (%)"), ("point", "Error of the beam direction (degrees)"), ("sll", "Error of the sidelobe level (dB)")]
for name in args.types:
    sel = lambda m, cal: sorted((r for r in rows if r["type"] == name and r["method"] == m and r["calibrated"] == int(cal)), key=lambda r: r["nodes"])
    panels = [(k, label) for k, label in PANELS if any(np.isfinite(r[f"{k}_mean"]) for r in rows if r["type"] == name)]
    fig, axes = plt.subplots(1, len(panels), figsize=(5.5 * len(panels), 4.2), layout="constrained", squeeze=False)
    drawn = [m for m in CANDIDATES if m in SHOWN] if args.set == "methods" else list(CANDIDATES)
    for ax, (k, label) in zip(axes[0], panels):
        for m in drawn:
            color, marker = METHOD_STYLE.get(m) or VARIANT_STYLE.get(m) or ("#888888", "o")  # a variant without a style of its own is drawn grey
            c = sel(m, True)
            ax.plot([r["nodes"] for r in c], [r[f"{k}_mean"] for r in c], "-", color=color, marker=marker, ms=5, lw=1.8, label=m)
        u = sel("RBF", False)
        ax.plot([r["nodes"] for r in u], [r[f"{k}_mean"] for r in u], "--", color="black", lw=1.2, label="RBF without calibration")
        ax.set_ylabel(label); ax.set_ylim(0, None)
        ax.set_xlabel("Number of nodes, evenly spread over the dome"); ax.set_xscale("log"); ax.set_xticks(args.nodes); ax.set_xticklabels(args.nodes)
        ax.minorticks_off(); ax.grid(alpha=0.25)
    fig.legend(*axes[0][0].get_legend_handles_labels(), loc="outside lower center", ncol=6, fontsize=9, frameon=False)  # below the panels, clear of the curves
    fig.suptitle(TITLE.get(name, name), fontsize=12)
    fig.savefig(args.out / f"{prefix}_{name}.png", dpi=130); plt.close(fig)

for key, target, label in (("width_mean", 10.0, "beamwidth within 10 %"), ("point_rel_mean", 10.0, "beam direction within 10 % of the beamwidth"),
                           ("sll_mean", 2.0, "sidelobe level within 2 dB")):
    print(f"\nnodes needed for {label}, calibrated: from where the mean curve stays below the target, interpolated between the tested counts (- = not reached, n/a = no sidelobes):")
    print(f"{'type':12}" + "".join(f"{m:>{max(11, len(m) + 2)}}" for m in CANDIDATES))
    for name in args.types:
        line = f"{name:12}"
        for m in CANDIDATES:
            curve = sorted((r["nodes"], r[key]) for r in rows if r["type"] == name and r["method"] == m and r["calibrated"])
            need = reach([n for n, _ in curve], [e for _, e in curve], target) if np.isfinite([e for _, e in curve]).any() else "n/a"
            line += f"{need or '-':>{max(11, len(m) + 2)}}"
        print(line)

# The nodes needed for all three targets at once, per random draw: the mean and the spread over the draws say how sure the count is
TARGET = {"width_mean": 10.0, "point_rel_mean": 10.0, "sll_mean": 2.0}
draws = sorted({r["draw"] for r in by_draw})
if len(draws) > 1:
    print(f"\nnodes needed for all targets, calibrated: mean ± spread over the {len(draws)} draws (1 standard deviation); in brackets the draws that reach the targets:")
    for name in args.types:
        line = f"{name:12}"
        for m in CANDIDATES:
            counts = []
            for d in draws:
                curve = sorted((r["nodes"], [r[k] for k in TARGET]) for r in by_draw if r["type"] == name and r["method"] == m and r["calibrated"] and r["draw"] == d)
                per = [reach([n for n, _ in curve], [e[i] for _, e in curve], t) for i, t in enumerate(TARGET.values()) if np.isfinite([e[i] for _, e in curve]).any()]
                counts.append(None if None in per else max(per))
            got = [c for c in counts if c is not None]
            line += f"   {m}: " + (f"{np.mean(got):.0f} ± {np.std(got):.0f}" if got else "-") + f" ({len(got)}/{len(draws)})"
        print(line)

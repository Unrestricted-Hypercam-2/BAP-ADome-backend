# The advisor on the command line: antenna size (or beamwidth) and the acceptable errors of the antenna measures in,
# number of evenly spread nodes out. The calculation is backend/advisor.py; the same thing as a page is scripts/advise_page.py. E.g.
#   python scripts/advise.py --size-cm 5 --freq-ghz 28            # nodes over the whole new dome
#   python scripts/advise.py --size-cm 5 --freq-ghz 28 --layout ideal   # on the ideal even layout instead
#   python scripts/advise.py --aperture 4 --width 5 --pointing 5  # aperture in wavelengths, tighter targets
#   python scripts/advise.py --beamwidth 22 --sidelobes 1 --method "Lobe+RBF"
#   python scripts/advise.py --nodes 41 --freq-ghz 28             # the other way round: what can 41 nodes measure
#   python scripts/advise.py --chart docs/figures/guideline_dome.png   # the whole guideline as one figure
#   python scripts/advise.py --beamwidth 17 --coverage 75         # the nodes only down to 75 degrees from the top
#   python scripts/advise.py --beamwidth 26 --positions config/active_dome60.csv   # what exactly these filled slots measure
import argparse
import csv
import subprocess
import sys
import tempfile

import numpy as np

from backend.advisor import BEAM_DEG, CM_PER_GHZ, COVERAGE_TESTED, DOME_DISTANCE_CM, LAYOUTS, OLD_DOME_NODES, TARGETS, WHOLE_DOME_DEG, Advisor, beamwidth_from, coverage_factor, far_field_cm
from backend.positions import load_positions

p = argparse.ArgumentParser()
p.add_argument("--beamwidth", type=float, help="half-power beamwidth of the antenna under test, degrees")
p.add_argument("--aperture", type=float, help="aperture size in wavelengths, used as 50.8 / aperture degrees of beamwidth")
p.add_argument("--size-cm", type=float, help="aperture size in centimetres, needs --freq-ghz")
p.add_argument("--freq-ghz", type=float, help="measurement frequency, GHz")
p.add_argument("--distance-cm", type=float, default=DOME_DISTANCE_CM, help="distance from the antenna to the nodes, for the far-field check; default the new dome's 77 cm")
p.add_argument("--nodes", type=int, help="the other way round: the narrowest beam this many nodes can measure to the targets")
p.add_argument("--width", type=float, default=TARGETS["width"], help="acceptable error of the half-power beamwidth, %%")
p.add_argument("--pointing", type=float, default=TARGETS["point"], help="acceptable error of the beam direction, %% of the beamwidth")
p.add_argument("--sidelobes", type=float, default=TARGETS["sll"], help="acceptable error of the sidelobe level, dB")
p.add_argument("--method", default="RBF")
p.add_argument("--chart", help="write the guideline figure (nodes needed against beamwidth, for the targets) to this file")
p.add_argument("--layout", default="dome", choices=list(LAYOUTS), help="which study to read: the whole new dome, its top part down to 75 degrees, or the ideal even layout")
p.add_argument("--coverage", type=float, help="how far from the top the nodes are spread, degrees; without it the whole dome. Read from the study down to 75 degrees and scaled with the surface")
p.add_argument("--positions", help="CSV of the filled slots (pogo_id, theta_deg, phi_deg): simulate the measurement on exactly these positions instead of reading the study")
p.add_argument("--draws", type=int, default=20, help="with --positions: random draws of the node errors per beam direction")
p.add_argument("--curves", help="another output of scripts/sweep_nodes.py to read instead")
args = p.parse_args()
if not args.chart and not args.nodes and sum(v is not None for v in (args.beamwidth, args.aperture, args.size_cm)) != 1:
    p.error("give exactly one of --beamwidth, --aperture or --size-cm (or --nodes for the reverse question)")
if args.size_cm is not None and not args.freq_ghz:
    p.error("--size-cm needs --freq-ghz")

if args.coverage and args.layout == "dome":  # a coverage angle is answered from the study with the nodes down to 75 degrees
    args.layout = "dome75"
adv = Advisor(args.curves or args.layout)
if args.method not in adv.methods:
    raise SystemExit(f"no curves for method {args.method!r} in this study; it has {', '.join(adv.methods)}")
targets = {"width": args.width, "point": args.pointing, "sll": args.sidelobes}
goal = f"beamwidth within {args.width:g} %, beam direction within {args.pointing:g} % of the beamwidth, sidelobe level within {args.sidelobes:g} dB"
if args.chart:
    adv.chart(args.chart, args.method, targets)
    print(f"wrote {args.chart}")
    raise SystemExit

if args.nodes:
    print(f"{args.nodes} nodes {adv.place}, targets: {goal}; method {args.method}")
    for label, cal in (("calibrated  ", True), ("uncalibrated", False)):
        h, s = adv.narrowest(args.method, cal, args.nodes, targets), adv.narrowest(args.method, cal, args.nodes, targets, sidelobes=True)
        size = f", an antenna up to {BEAM_DEG / h * CM_PER_GHZ / args.freq_ghz:.1f} cm at {args.freq_ghz:g} GHz" if h and args.freq_ghz else ""
        print(f"  {label}: " + (f"single beams down to about {h:.0f} deg wide ({BEAM_DEG / h:.1f} wavelengths across{size})" if h else "targets not reached for any single beam in the study")
              + "; " + (f"arrays with sidelobes down to about {s:.0f} deg" if s else f"arrays with sidelobes: none of the study, the widest ({adv.width[adv.arrays[-1]]:.0f} deg) needs "
                        + (f"about {wide}" if (wide := adv.needed(args.method, cal, adv.width[adv.arrays[-1]], targets, True)) else f"more than {adv.nodes[-1]}") + " nodes"))
    raise SystemExit

hpbw = args.beamwidth or beamwidth_from(args.aperture, args.size_cm, args.freq_ghz)
if args.positions:  # the given layout itself, simulated for the array of the study nearest in beamwidth
    positions = load_positions(args.positions)
    if len(positions) < 4:
        print(f"{len(positions)} nodes in {args.positions}: at least 4 nodes are needed to reconstruct a pattern, the hub then only shows the readings")
        raise SystemExit
    kind = min(adv.arrays, key=lambda t: abs(np.log(adv.width[t] / hpbw)))
    steer = ["0", "0.2", "0.4", "0.6", "0.8"]  # sin of the steering angles, as in the summary run: 33 beam directions
    with tempfile.TemporaryDirectory() as tmp:
        run = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--types", kind, "--nodes", str(len(positions)), "--positions", args.positions,
                              "--seeds", str(args.draws), "--steer-u", *steer, "--out", tmp], capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(run.stderr)
        r = next(x for x in csv.DictReader(open(f"{tmp}/rbf_sweep.csv")) if x["calibrated"] == "1")
    name = {"array": "8 x 8 array"}.get(kind, kind.replace("array_", "").replace("x", " x ") + " array")
    got = {k: float(r[f"{c}_mean"]) for k, c in (("width", "width"), ("point", "point_rel"), ("sll", "sll"))}
    print(f"antenna: beamwidth {hpbw:.0f} deg, simulated as the {name} of the study ({adv.width[kind]:.0f} deg beam, the nearest); method RBF, calibrated")
    print(f"{len(positions)} nodes at the positions of {args.positions}, down to {max(t for t, _ in positions.values()):.0f} degrees from the top; 33 beam directions x {args.draws} draws")
    print(f"  beamwidth off by about {got['width']:.0f} %, beam direction by about {float(r['point_mean']):.1f} deg, sidelobe level off by about {got['sll']:.1f} dB, "
          f"peak power by {float(r['peak_db_mean']):+.1f} dB")
    missed = [f"{label} ({got[k]:.1f} against {targets[k]:g})" for k, label in (("width", "beamwidth %"), ("point", "beam direction % of the beamwidth"), ("sll", "sidelobe level dB")) if got[k] > targets[k]]
    print("  targets: " + ("missed for " + ", ".join(missed) if missed else "all met") + f" ({goal})")
    raise SystemExit

a, w = adv.advise(hpbw, targets, args.method), adv.width
size = "" if args.beamwidth else f"aperture {BEAM_DEG / hpbw:.1f} wavelengths, "
print(f"antenna: {size}beamwidth {hpbw:.0f} deg; method {args.method}\ntargets: {goal}")
s = a["sidelobes"]
if s:  # first: the arrays of the study lie close together in beamwidth, so this answer is the better founded one
    print("  if the antenna has sidelobes: " + (f"{'more than' if s['lower_bound'] else 'about'} {s['nodes']} nodes, sidelobe level then off by about {s['errors']['sll']:.1f} dB"
                                                if s["nodes"] else f"not reached with up to {a['max_nodes']} nodes"))
print(f"  single beam without sidelobes, read between the reference types {a['lo']} ({w[a['lo']]:.0f} deg)" + (f" and {a['hi']} ({w[a['hi']]:.0f} deg)" if a["hi"] != a["lo"] else "") + ":")
for label, n in (("calibrated  ", a["calibrated"]), ("uncalibrated", a["uncalibrated"])):
    print(f"    {label}: " + (f"use {'more than' if a['lower_bound'] else 'about'} {n} nodes" if n else f"not reached with up to {a['max_nodes']} nodes"))
if a["errors"]:
    print(f"    at that count: beamwidth off by about {a['errors']['width']:.0f} %, beam direction by about {a['errors']['point'] * hpbw / 100:.1f} deg")
if args.coverage:  # another coverage than the study's 75 degrees: the same spacing over a larger or smaller surface
    f = coverage_factor(args.coverage)
    for label, n in (("single beam", a["calibrated"]), ("with sidelobes", s["nodes"] if s else None)):
        if n:
            print(f"  {label}, nodes spread down to {args.coverage:g} degrees: about {round(n * f)} nodes ({f:.2f} times the surface down to 75 degrees)")
    if args.coverage < COVERAGE_TESTED[0]:
        print(f"  WARNING: below {COVERAGE_TESTED[0]:g} degrees this count is too low for steered beams: in the runs a beam steered to 53 degrees was measured worse with nodes down to 60 degrees")
    elif args.coverage > COVERAGE_TESTED[1]:
        print(f"  note: the surface rule is checked against runs for {COVERAGE_TESTED[0]:g} to {COVERAGE_TESTED[1]:g} degrees only")
best = (s["nodes"] if s else None) or a["calibrated"]  # the array answer if there is one
if best and args.layout in ("dome", "dome75"):  # which slots to fill for that count: the evenly spread selection of scripts/show_slots.py
    cover = args.coverage or (WHOLE_DOME_DEG if args.layout == "dome" else 75)
    count = round(best * coverage_factor(args.coverage)) if args.coverage else best
    print(f"  the slots to fill: python scripts/show_slots.py --nodes {count} --theta-max {cover:g} --save-active config/active_{count}.csv")
if a["old_dome"]:
    print(f"  the previous dome's {OLD_DOME_NODES} nodes reach these targets for single beams wider than about {a['old_dome']:.0f} deg")
print(f"  valid for nodes {adv.place}")
if a["lower_bound"]:
    print(f"  note: narrower than the narrowest single beam of the study ({adv.types[0]}, {w[adv.types[0]]:.0f} deg), so that count is a lower bound")
if args.size_cm:  # the far-field rule needs the real size and the wavelength
    need = far_field_cm(args.size_cm, args.freq_ghz)
    if need > args.distance_cm:
        print(f"  WARNING: far field starts at {need:.0f} cm for this antenna (2 D^2 / wavelength), the nodes are at {args.distance_cm:g} cm. "
              f"At this distance the largest antenna is {(args.distance_cm * CM_PER_GHZ / args.freq_ghz / 2) ** 0.5:.1f} cm; the pattern measured is not the far-field one.")

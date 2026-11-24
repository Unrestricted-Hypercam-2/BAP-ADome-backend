# The advisor on the command line: antenna size (or beamwidth) and the acceptable errors of the antenna measures in,
# number of evenly spread nodes out. The calculation is backend/advisor.py; the same thing as a page is scripts/advise_page.py. E.g.
#   python scripts/advise.py --size-cm 5 --freq-ghz 28            # on the new dome's real slots
#   python scripts/advise.py --size-cm 5 --freq-ghz 28 --layout ideal   # on the ideal even layout: more antennas, up to 400 nodes
#   python scripts/advise.py --aperture 4 --width 5 --pointing 5  # aperture in wavelengths, tighter targets
#   python scripts/advise.py --beamwidth 22 --sidelobes 1 --method "Lobe+RBF"
#   python scripts/advise.py --nodes 41 --freq-ghz 28             # the other way round: what can 41 nodes measure
#   python scripts/advise.py --chart docs/figures/guideline_dome.png   # the whole guideline as one figure
import argparse

from backend.advisor import CM_PER_GHZ, DOME_DISTANCE_CM, LAYOUTS, OLD_DOME_NODES, TARGETS, Advisor, beamwidth_from, far_field_cm

p = argparse.ArgumentParser()
p.add_argument("--beamwidth", type=float, help="half-power beamwidth of the antenna under test, degrees")
p.add_argument("--aperture", type=float, help="aperture size in wavelengths, used as 60 / aperture degrees of beamwidth")
p.add_argument("--size-cm", type=float, help="aperture size in centimetres, needs --freq-ghz")
p.add_argument("--freq-ghz", type=float, help="measurement frequency, GHz")
p.add_argument("--distance-cm", type=float, default=DOME_DISTANCE_CM, help="distance from the antenna to the nodes, for the far-field check; default the new dome's 77 cm")
p.add_argument("--nodes", type=int, help="the other way round: the narrowest beam this many nodes can measure to the targets")
p.add_argument("--width", type=float, default=TARGETS["width"], help="acceptable error of the half-power beamwidth, %%")
p.add_argument("--pointing", type=float, default=TARGETS["point"], help="acceptable error of the beam direction, %% of the beamwidth")
p.add_argument("--sidelobes", type=float, default=TARGETS["sll"], help="acceptable error of the sidelobe level, dB")
p.add_argument("--method", default="RBF")
p.add_argument("--chart", help="write the guideline figure (nodes needed against beamwidth, for the targets) to this file")
p.add_argument("--layout", default="dome", choices=list(LAYOUTS), help="which study to read: the new dome's real slots, or the ideal even layout")
p.add_argument("--curves", help="another output of scripts/sweep_nodes.py to read instead")
args = p.parse_args()
if not args.chart and not args.nodes and sum(v is not None for v in (args.beamwidth, args.aperture, args.size_cm)) != 1:
    p.error("give exactly one of --beamwidth, --aperture or --size-cm (or --nodes for the reverse question)")
if args.size_cm is not None and not args.freq_ghz:
    p.error("--size-cm needs --freq-ghz")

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
        size = f", an antenna up to {60.0 / h * CM_PER_GHZ / args.freq_ghz:.1f} cm at {args.freq_ghz:g} GHz" if h and args.freq_ghz else ""
        print(f"  {label}: " + (f"single beams down to about {h:.0f} deg wide ({60.0 / h:.1f} wavelengths across{size})" if h else "targets not reached for any single beam in the study")
              + "; " + (f"arrays with sidelobes down to about {s:.0f} deg" if s else f"arrays with sidelobes: none of the study, the widest ({adv.width[adv.arrays[-1]]:.0f} deg) needs "
                        + (f"about {wide}" if (wide := adv.needed(args.method, cal, adv.width[adv.arrays[-1]], targets, True)) else f"more than {adv.nodes[-1]}") + " nodes"))
    raise SystemExit

hpbw = args.beamwidth or beamwidth_from(args.aperture, args.size_cm, args.freq_ghz)
a, w = adv.advise(hpbw, targets, args.method), adv.width
size = "" if args.beamwidth else f"aperture {60.0 / hpbw:.1f} wavelengths, "
print(f"antenna: {size}beamwidth {hpbw:.0f} deg; method {args.method}\ntargets: {goal}")
print(f"reference types: {a['lo']} ({w[a['lo']]:.0f} deg)" + (f" and {a['hi']} ({w[a['hi']]:.0f} deg)" if a["hi"] != a["lo"] else ""))
for label, n in (("calibrated  ", a["calibrated"]), ("uncalibrated", a["uncalibrated"])):
    print(f"  {label}: " + (f"use {'more than' if a['lower_bound'] else 'about'} {n} nodes" if n else f"not reached with up to {a['max_nodes']} nodes"))
if a["errors"]:
    print(f"  at that count: beamwidth off by about {a['errors']['width']:.0f} %, beam direction by about {a['errors']['point'] * hpbw / 100:.1f} deg")
s = a["sidelobes"]
if s:
    print("  if the antenna has sidelobes: " + (f"{'more than' if s['lower_bound'] else 'about'} {s['nodes']} nodes, sidelobe level then off by about {s['errors']['sll']:.1f} dB"
                                                if s["nodes"] else f"not reached with up to {a['max_nodes']} nodes"))
if a["old_dome"]:
    print(f"  the previous dome's {OLD_DOME_NODES} nodes reach these targets for single beams wider than about {a['old_dome']:.0f} deg")
print(f"  valid for nodes {adv.place}")
if a["lower_bound"]:
    print(f"  note: narrower than the narrowest single beam of the study ({adv.types[0]}, {w[adv.types[0]]:.0f} deg), so that count is a lower bound"
          + ("; --layout ideal has narrower single beams" if args.layout == "dome" and not args.curves else ""))
if args.size_cm:  # the far-field rule needs the real size and the wavelength
    need = far_field_cm(args.size_cm, args.freq_ghz)
    if need > args.distance_cm:
        print(f"  WARNING: far field starts at {need:.0f} cm for this antenna (2 D^2 / wavelength), the nodes are at {args.distance_cm:g} cm. "
              f"At this distance the largest antenna is {(args.distance_cm * CM_PER_GHZ / args.freq_ghz / 2) ** 0.5:.1f} cm; the pattern measured is not the far-field one.")

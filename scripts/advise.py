# The advisor on the command line: antenna size (or beamwidth) and acceptable error in, number of evenly spread
# nodes out. The calculation is backend/advisor.py; the same thing as a page is scripts/advise_page.py. E.g.
#   python scripts/advise.py --size-cm 5 --freq-ghz 28 --error 1
#   python scripts/advise.py --aperture 4 --error 0.5          # aperture in wavelengths
#   python scripts/advise.py --beamwidth 30 --error 1 --method "Lobe+RBF"
#   python scripts/advise.py --nodes 41 --error 1 --freq-ghz 28   # the other way round: what can 41 nodes measure
#   python scripts/advise.py --chart docs/figures/guideline.png   # the whole guideline as one figure
import argparse

from backend.advisor import CM_PER_GHZ, CURVES, OLD_DOME_DISTANCE_CM, OLD_DOME_NODES, Advisor, beamwidth_from, far_field_cm

p = argparse.ArgumentParser()
p.add_argument("--beamwidth", type=float, help="half-power beamwidth of the antenna under test, degrees")
p.add_argument("--aperture", type=float, help="aperture size in wavelengths, used as 60 / aperture degrees of beamwidth")
p.add_argument("--size-cm", type=float, help="aperture size in centimetres, needs --freq-ghz")
p.add_argument("--freq-ghz", type=float, help="measurement frequency, GHz")
p.add_argument("--distance-cm", type=float, default=OLD_DOME_DISTANCE_CM, help="distance from the antenna to the nodes, for the far-field check; default the previous dome's 53 cm")
p.add_argument("--nodes", type=int, help="the other way round: the narrowest beam this many nodes can measure to --error")
p.add_argument("--error", type=float, default=1.0, help="acceptable main-lobe RMS error, dB")
p.add_argument("--method", default="RBF")
p.add_argument("--chart", help="write the guideline figure (nodes needed against beamwidth, for 0.5, 1 and 2 dB) to this file")
p.add_argument("--curves", default=CURVES, help="output of scripts/sweep_nodes.py")
args = p.parse_args()
if not args.chart and not args.nodes and sum(v is not None for v in (args.beamwidth, args.aperture, args.size_cm)) != 1:
    p.error("give exactly one of --beamwidth, --aperture or --size-cm (or --nodes for the reverse question)")
if args.size_cm is not None and not args.freq_ghz:
    p.error("--size-cm needs --freq-ghz")

adv = Advisor(args.curves)
if args.method not in adv.methods:
    raise SystemExit(f"no curves for method {args.method!r} in {args.curves}; it has {', '.join(adv.methods)}")
if args.chart:
    adv.chart(args.chart, args.method)
    print(f"wrote {args.chart}")
    raise SystemExit

if args.nodes:
    print(f"{args.nodes} evenly spread nodes, target main-lobe interpolation error below {args.error:g} dB, method {args.method}")
    for label, cal in (("calibrated  ", True), ("uncalibrated", False)):
        h = adv.narrowest(args.method, cal, args.nodes, args.error)
        size = f", an antenna up to {60.0 / h * CM_PER_GHZ / args.freq_ghz:.1f} cm at {args.freq_ghz:g} GHz" if h and args.freq_ghz else ""
        print(f"  {label}: " + (f"single beams down to about {h:.0f} deg wide ({60.0 / h:.1f} wavelengths across{size})" if h else "target not reached for any antenna in the study"))
    raise SystemExit

hpbw = args.beamwidth or beamwidth_from(args.aperture, args.size_cm, args.freq_ghz)
a, w = adv.advise(hpbw, args.error, args.method), adv.width
size = "" if args.beamwidth else f"aperture {60.0 / hpbw:.1f} wavelengths, "
print(f"antenna: {size}beamwidth {hpbw:.0f} deg; target: main-lobe interpolation error below {args.error:g} dB; method {args.method}")
print(f"reference types: {a['lo']} ({w[a['lo']]:.0f} deg)" + (f" and {a['hi']} ({w[a['hi']]:.0f} deg)" if a["hi"] != a["lo"] else ""))
for label, n in (("calibrated  ", a["calibrated"]), ("uncalibrated", a["uncalibrated"])):
    print(f"  {label}: " + (f"use {'more than' if a['lower_bound'] else 'about'} {n} nodes" if n else f"not reached with up to {a['max_nodes']} nodes"))
if a["beam_errors"]:
    print(f"  at that count: beam direction off by about {a['beam_errors'][0]:.1f} deg, beamwidth by about {a['beam_errors'][1]:.1f} deg")
if a["old_dome"]:
    print(f"  the previous dome's {OLD_DOME_NODES} nodes reach this target for beams wider than about {a['old_dome']:.0f} deg")
if a["best"]:
    print(f"  fewest nodes: {a['best']} reaches the target with about {a['best_nodes']}" + (" (it assumes one clean beam)" if a["best"] == "Lobe+RBF" else ""))
print("  valid for nodes spread evenly over the dome down to 75 degrees from the top")
if a["lower_bound"]:
    print(f"  note: narrower than the narrowest reference ({adv.types[0]}, {w[adv.types[0]]:.0f} deg), so the count is a lower bound; not covered by the study")
if a["array"] is not None:
    print(f"  if the antenna is an array with sidelobes ({w['array']:.0f} deg in the study): " + (f"about {a['array']} nodes" if a["array"] else f"not reached with up to {a['max_nodes']} nodes"))
if args.size_cm:  # the far-field rule needs the real size and the wavelength
    need = far_field_cm(args.size_cm, args.freq_ghz)
    if need > args.distance_cm:
        print(f"  WARNING: far field starts at {need:.0f} cm for this antenna (2 D^2 / wavelength), the nodes are at {args.distance_cm:g} cm. "
              f"At this distance the largest antenna is {(args.distance_cm * CM_PER_GHZ / args.freq_ghz / 2) ** 0.5:.1f} cm; the pattern measured is not the far-field one.")

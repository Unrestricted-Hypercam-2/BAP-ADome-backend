# Command line for the hub: find nodes, measure one frame, run the live loop, list sessions, reprocess a stored frame.
# Every frame that draws is saved as a PNG in --out (default out/); --show also opens it on screen. Examples:
#   python scripts/hub.py find-nodes
#   python scripts/hub.py measure --active config/active_example.csv --show
#   python scripts/hub.py live
#   python scripts/hub.py sessions
#   python scripts/hub.py reprocess --session 1 --frame <frame id>                   # ids: hub.py sessions; default method rbf
#   python scripts/hub.py reprocess --session 1 --frame <frame id> --method sh_fit   # or cubic_old, slepian, lobe_rbf
#   python scripts/hub.py reprocess --session 1 --frame <frame id> --cut            # also a cut through the peak, second PNG
# Flags such as --broker, --db, --out, --show go after the verb; hub.py <verb> -h lists them.
import argparse
import csv
import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import mqtt_find_nodes
import mqtt_measure
import sys

from backend import detector
from backend.calibration import equal_expected, offsets_from_frame
from backend.export import export_csv, export_mat
from backend.pipeline import average_frames, process_frame, reconstruct_frame, reprocess_frame
from backend.plot import POWER_LABEL, draw_frame, frame_caption, plot_cut, plot_lobe, save_frame
from backend.positions import load_active, load_positions
from backend.metrics import METHODS
from backend.storage import Storage

LIVE_HTML = """<!doctype html><meta charset="utf-8"><title>Antenna dome live</title>
<body style="font-family:sans-serif;margin:16px;background:#fafafa"><h2>Antenna dome live</h2>
<p id="s">waiting for the first frame</p><img id="i" src="PNG" style="max-width:100%">
<script>setInterval(async()=>{const t=Date.now();document.getElementById("i").src="PNG?"+t;
try{const j=await (await fetch("status.json?"+t)).json();
document.getElementById("s").textContent=`session ${j.session}, frame ${j.frame} at ${j.time}: ${j.received}/${j.active} nodes, missing ${JSON.stringify(j.missing)}`}catch(e){}},2000)</script>"""

BY_NAME = {f.__name__: f for f in METHODS.values()}  # rbf, sh_fit, cubic_old, slepian, lobe_rbf
LABEL = {f.__name__: name for name, f in METHODS.items()}  # back to the display name, for the chart colours


# The active set: the CSV if given, otherwise whoever answers a ping on the network
def active_set(args, positions):
    if args.active:
        return load_active(args.active, positions)
    nodes = mqtt_find_nodes.run(broker=args.broker)
    unknown = sorted(nodes - set(positions))
    if unknown:
        print(f"warning: nodes {unknown} answered but have no slot in {args.positions}, they will be ignored")
    if not nodes & set(positions):
        raise SystemExit("no nodes answered the ping; is the broker running, or pass --active with a CSV")
    return nodes & set(positions)


# Store and reconstruct one measured frame; a frame nobody answered is reported and not stored
def handle_frame(data, frame_id, positions, active, storage, session):
    if not data:
        print(f"frame {frame_id}: no node answered, nothing stored")
        return None
    out = process_frame(data, positions, active, storage, session, frame_id)
    print(f"frame {frame_id}: {len(out['received'])}/{len(active)} nodes, missing {out['missing']}, unexpected {out['unexpected']}")
    if out["off_slot"]:
        print(f"warning: nodes {out['off_slot']} report a position that is not near any slot of the position table")
    return out


# Reuse --session, or start one; a new session inherits the newest calibration offsets so calibrating is not a daily chore
def open_session(args, storage, positions, active):
    if args.session:
        return args.session
    session = storage.new_session(positions, active, args.note, args.freq_ghz)
    source, offsets = storage.latest_offsets()
    if offsets:
        storage.set_offsets(session, offsets)
    print(f"new session {session} in {args.db}, {len(active)} active slots" + (f", offsets copied from session {source}" if offsets else ", no calibration"))
    return session


# The line under a plot title: the session's test frequency and what the power is
def caption(storage, session):
    return frame_caption(next(s["freq_ghz"] for s in storage.list_sessions() if s["id"] == session))


def cmd_find_nodes(args):
    nodes = mqtt_find_nodes.run(broker=args.broker)
    print(f"{len(nodes)} nodes answered: {sorted(nodes)}")


def cmd_measure(args):
    positions = load_positions(args.positions)
    active = active_set(args, positions)
    storage = Storage(args.db)
    session = open_session(args, storage, positions, active)
    frames, ids = [], []
    for _ in range(args.average):
        data, frame_id = mqtt_measure.run(active, args.samples, broker=args.broker)
        out = handle_frame(data, frame_id, positions, active, storage, session)
        if out is not None:
            frames.append(data); ids.append(frame_id)
    if not frames:
        return
    title, path = f"session {session} frame {ids[0]}", args.out / f"session{session}_frame{ids[0]}.png"
    if len(frames) > 1:  # every raw frame is stored above; the mean is reconstructed, not stored, it can be recomputed
        mean, spread = average_frames(frames)
        out = reconstruct_frame(mean, positions, active, offsets=storage.load_offsets(session))
        worst = max(spread, key=spread.get)
        print(f"mean of {len(frames)} frames: spread per node median {np.median(list(spread.values())):.2f} dB, worst pogo {worst} {spread[worst]:.2f} dB")
        title, path = f"session {session} mean of {len(frames)} frames", args.out / f"session{session}_mean{len(frames)}_frame{ids[0]}.png"
    path = path if args.view == "above" else path.with_name(f"{path.stem}_{args.view}.png")
    save_frame(out, path, f"{title}\n{caption(storage, session)}", show=args.show, view=args.view)
    print(path)
    if args.export:  # the whole session, so the file is complete when frames are added to an earlier session
        write_session(storage, session, args.out, args.export)


def cmd_calibrate(args):
    positions = load_positions(args.positions)
    active = active_set(args, positions)
    storage = Storage(args.db)
    session = open_session(args, storage, positions, active)
    data, frame_id = mqtt_measure.run(active, args.samples, broker=args.broker)
    if not data:
        raise SystemExit(f"frame {frame_id}: no node answered, nothing calibrated")
    storage.add_frame(session, frame_id, data)  # the calibration frame is raw data too
    if args.expected:
        with open(args.expected, newline="") as f:
            expected = {int(r["pogo_id"]): float(r["expected_db"]) for r in csv.DictReader(f)}
    else:
        expected = equal_expected(data)
    offsets = offsets_from_frame(data, expected)
    storage.set_offsets(session, offsets)
    print(f"session {session}: offsets from frame {frame_id}, {len(offsets)} nodes" + ("" if args.expected else " (equal illumination assumed)"))
    for p in sorted(offsets):
        print(f"    pogo {p:>3}  {offsets[p]:+6.2f} dB")
    silent = sorted(set(expected) - set(data))
    if silent:
        print(f"    no reading from {silent}, their offsets are unchanged")
    weak = sorted(set(data) & set(expected) - set(offsets))
    if weak:  # shortcut: a second calibrate replaces the whole set, so these stay uncalibrated until one source reaches every node
        print(f"    {weak} sit more than 20 dB below the strongest node in this source's pattern: not calibrated, point the source at them")


def cmd_live(args):
    positions = load_positions(args.positions)
    active = active_set(args, positions)
    storage = Storage(args.db)
    session = open_session(args, storage, positions, active)
    png = args.out / f"session{session}_live.png"  # one file per session, overwritten: the frames are in the database
    (args.out / "live.html").write_text(LIVE_HTML.replace("PNG", png.name))
    print(f"Ctrl-C to stop; browser view: python -m http.server -d {args.out} 8000, then http://<hub>:8000/live.html")
    if args.show:
        plt.ion()
    fig, ax = plt.subplots(subplot_kw={"projection": "polar"}, layout="constrained")
    bar = None
    while True:
        data, frame_id = mqtt_measure.run(active, args.samples, broker=args.broker)
        out = handle_frame(data, frame_id, positions, active, storage, session)
        status = {"session": session, "frame": frame_id, "time": time.strftime("%H:%M:%S"), "active": len(active),
                  "received": len(out["received"]) if out else 0, "missing": out["missing"] if out else sorted(active)}
        (args.out / "status.json").write_text(json.dumps(status))
        if out is None:
            continue
        mesh = draw_frame(ax, out, f"session {session} frame {frame_id}\n{caption(storage, session)}")
        bar = bar or fig.colorbar(mesh, ax=ax, label=POWER_LABEL)
        fig.savefig(png, dpi=110)
        if args.show:
            plt.pause(0.1)


# Write a stored session (or only some of its frames) into the out folder as session<N>.csv or .mat
def write_session(storage, session, out, fmt, frames=None):
    path = out / f"session{session}.{fmt}"
    n = (export_csv if fmt == "csv" else export_mat)(storage, session, path, frames)
    print(f"{n} readings -> {path}")


def cmd_export(args):
    storage = Storage(args.db)
    if args.session not in [s["id"] for s in storage.list_sessions()]:
        raise SystemExit(f"no session {args.session} in {args.db}")
    write_session(storage, args.session, args.out, args.format, args.frame)


def cmd_sessions(args):
    storage = Storage(args.db)
    for s in storage.list_sessions():
        started = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(s["started"]))
        freq = f"{s['freq_ghz']:g} GHz" if s["freq_ghz"] else "frequency not recorded"
        print(f"session {s['id']}  started {started}  {freq}  frames {s['frames']}  {s['note']}")
        ids = storage.list_frames(s["id"])
        for f in ids if len(ids) <= 8 else ids[:4] + [None] + ids[-4:]:  # long live sessions: first and last four
            print(f"    frame {f}  {len(storage.load_frame(s['id'], f))} nodes" if f else f"    ... {len(ids) - 8} more")


def cmd_reprocess(args):
    storage = Storage(args.db)
    frames = storage.list_frames(args.session)
    if args.frame not in frames:
        raise SystemExit(f"session {args.session} has no frame {args.frame}; it has {frames}")
    out = reprocess_frame(storage, args.session, args.frame, BY_NAME[args.method])
    print(f"frame {args.frame}: {len(out['received'])} received, missing {out['missing']}, unexpected {out['unexpected']}, method {args.method}")
    path = args.out / (f"session{args.session}_frame{args.frame}_{args.method}" + ("" if args.view == "above" else f"_{args.view}") + ".png")
    save_frame(out, path, f"session {args.session} frame {args.frame} ({args.method})\n{caption(storage, args.session)}", show=args.show, view=args.view)
    print(path)
    if args.cut and out["pattern"] is not None:
        i, j = np.unravel_index(np.argmax(out["pattern"]), out["pattern"].shape)
        theta0, phi0 = out["theta"][i, j], out["phi"][i, j]
        print(f"peak at theta {theta0:.0f}, phi {phi0:.0f}, {out['pattern'][i, j]:.1f} dB")
        th, ph, v = out["point_theta"], out["point_phi"], out["values_db"]
        fig = plt.figure(figsize=(15, 5.5), layout="constrained")
        curve = {LABEL[args.method]: lambda qt, qp: BY_NAME[args.method](th, ph, v, qt, qp)}
        plot_cut(fig.add_subplot(1, 2, 1, projection="polar"), curve, th, ph, v, phi0)  # around the circle
        plot_cut(fig.add_subplot(1, 2, 2), curve, th, ph, v, phi0)                       # the same as a graph
        fig.suptitle(f"session {args.session} frame {args.frame}: cut through the peak\n{caption(storage, args.session)}")
        cut_path = path.with_name(path.stem + "_cut.png")
        fig.savefig(cut_path, dpi=110)
        if args.show:
            plt.show()
        plt.close(fig)
        print(cut_path)
    elif args.cut:
        print("no pattern (fewer than 4 nodes), no cut")
    if args.lobe and out["pattern"] is not None:
        fig = plt.figure(figsize=(7, 5.5), layout="constrained")
        plot_lobe(fig.add_subplot(projection="3d"), out["theta"], out["phi"], out["pattern"], theta_max=out["point_theta"].max(),
                  title=f"session {args.session} frame {args.frame} ({args.method}): 3D view\n{caption(storage, args.session)}")
        lobe_path = path.with_name(path.stem + "_3d.png")
        fig.savefig(lobe_path, dpi=110)
        if args.show:
            plt.show()
        plt.close(fig)
        print(lobe_path)
    elif args.lobe:
        print("no pattern (fewer than 4 nodes), no 3D view")


common = argparse.ArgumentParser(add_help=False)  # flags every verb takes, given after the verb
common.add_argument("--broker", default="localhost")
common.add_argument("--positions", default="config/slots_old36.csv", help="slot table CSV")
common.add_argument("--active", help="CSV of pogo IDs holding a node; default: ask the network with find-nodes")
common.add_argument("--db", default="measurements.db", help="the SQLite file every measurement is stored in; default measurements.db in this folder")
common.add_argument("--out", type=Path, default=Path("out"), help="folder the PNGs and the exports are written to; default out")
common.add_argument("--show", action="store_true", help="also open the plot on screen")
common.add_argument("--view", default="above", choices=["above", "uv", "azel"], help="how the pattern is drawn: seen from above, on the u-v plane, or in azimuth and elevation")
p = argparse.ArgumentParser(description="Hub command line; flags go after the verb, e.g. hub.py measure --show")
sub = p.add_subparsers(dest="command", required=True)
sub.add_parser("find-nodes", parents=[common], help="ping the network, print which nodes answer").set_defaults(func=cmd_find_nodes)
for name, func, text in (("measure", cmd_measure, "one frame: store, reconstruct, save a PNG"),
                         ("live", cmd_live, "measure in a loop until Ctrl-C"),
                         ("calibrate", cmd_calibrate, "one frame with a known source: store an offset per node for the session")):
    s = sub.add_parser(name, parents=[common], help=text)
    s.add_argument("--session", type=int, help="add to this session instead of starting a new one")
    s.add_argument("--note", default="", help="free text stored with a new session")
    s.add_argument("--freq-ghz", type=float, metavar="F", help="test frequency of a new session, GHz; stored with it and printed on every plot")
    s.add_argument("--samples", type=int, default=10, metavar="N", help="samples each node averages inside one reading; default 10")
    s.set_defaults(func=func)
sub.choices["measure"].add_argument("--average", type=int, default=1, metavar="N", help="take N frames (N separate readings of all nodes), store all, reconstruct the mean")
sub.choices["measure"].add_argument("--export", nargs="?", const="csv", choices=["csv", "mat"], metavar="FORMAT",
                                    help="also write the session to out/session<N>.csv straight away, like 'hub.py export'; --export mat for MATLAB")
s.add_argument("--expected", help="CSV with pogo_id, expected_db: what each node should read with this source")
s.add_argument("--equal", action="store_true", help="first check only: expect every node to read the frame's mean")
sub.add_parser("sessions", parents=[common], help="list the sessions and frames stored in --db, with the ids that export and reprocess ask for").set_defaults(func=cmd_sessions)
s = sub.add_parser("export", parents=[common], help="write a session's frames as CSV or .mat into --out, offsets applied",
                   description="Copy one stored session out of the database into out/session<N>.csv (or .mat), one row per node per frame: "
                               "slot id (pogo_id), node id, the node's direction as theta_deg and phi_deg, as u and v and as az_deg and el_deg, "
                               "raw counts and power_db with the calibration offsets taken off. "
                               "Example: hub.py export --session 3    Find the session number with: hub.py sessions")
s.add_argument("--session", type=int, required=True, metavar="N", help="session number, the first column of 'hub.py sessions'")
s.add_argument("--frame", type=int, nargs="*", metavar="ID", help="only these frame ids, as listed by 'hub.py sessions'; default: every frame of the session")
s.add_argument("--format", choices=["csv", "mat"], default="csv", help="csv for Excel or Python, mat for MATLAB; default csv")
s.set_defaults(func=cmd_export)
s = sub.add_parser("reprocess", parents=[common], help="reconstruct a stored frame again, e.g. with another method")
s.add_argument("--session", type=int, required=True, metavar="N", help="session number, the first column of 'hub.py sessions'")
s.add_argument("--frame", type=int, required=True, metavar="ID", help="frame id, as listed by 'hub.py sessions'")
s.add_argument("--method", choices=sorted(BY_NAME), default="rbf")
s.add_argument("--cut", action="store_true", help="also draw a cut through the reconstructed peak")
s.add_argument("--3d", dest="lobe", action="store_true", help="also draw the pattern as a 3D shape: distance from the centre is the power")
s.set_defaults(func=cmd_reprocess)
args = p.parse_args()
if args.command == "calibrate" and bool(args.expected) == args.equal:
    p.error("calibrate needs exactly one of --expected or --equal")
args.out.mkdir(parents=True, exist_ok=True)
if detector.PLACEHOLDER and args.command in ("measure", "live", "calibrate", "reprocess", "export"):  # every verb that turns counts into dB
    print("WARNING: detector constants are placeholders (backend/detector.py). Levels in dB are not real power; "
          "the shape of the pattern is only right if the true curve is also linear in dB.", file=sys.stderr)
args.func(args)

# Command line for the hub: find nodes, measure one frame, run the live loop, list sessions, reprocess a stored frame.
# Every frame that draws is saved as a PNG in --out (default out/); --show also opens it on screen. Examples:
#   python scripts/hub.py find-nodes
#   python scripts/hub.py measure --active config/active_example.csv --show
#   python scripts/hub.py live
#   python scripts/hub.py sessions
#   python scripts/hub.py reprocess --session 1 --frame <frame id>                   # ids: hub.py sessions; default method rbf
#   python scripts/hub.py reprocess --session 1 --frame <frame id> --method sh_fit   # or cubic_old, stripy_cubic
# Flags such as --broker, --db, --out, --show go after the verb; hub.py <verb> -h lists them.
import argparse
import time
from pathlib import Path

import matplotlib.pyplot as plt

import mqtt_find_nodes
import mqtt_measure
from backend.pipeline import process_frame, reprocess_frame
from backend.plot import draw_frame, save_frame
from backend.positions import load_active, load_positions
from backend.reconstruct import METHODS
from backend.storage import Storage

BY_NAME = {f.__name__: f for f in METHODS.values()}  # rbf, sh_fit, cubic_old, stripy_cubic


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
    return out


def open_session(args, storage, positions, active):
    if args.session:
        return args.session
    session = storage.new_session(positions, active, args.note)
    print(f"new session {session} in {args.db}, {len(active)} active slots")
    return session


def cmd_find_nodes(args):
    nodes = mqtt_find_nodes.run(broker=args.broker)
    print(f"{len(nodes)} nodes answered: {sorted(nodes)}")


def cmd_measure(args):
    positions = load_positions(args.positions)
    active = active_set(args, positions)
    storage = Storage(args.db)
    session = open_session(args, storage, positions, active)
    data, frame_id = mqtt_measure.run(active, broker=args.broker)
    out = handle_frame(data, frame_id, positions, active, storage, session)
    if out is not None:
        path = args.out / f"session{session}_frame{frame_id}.png"
        save_frame(out, path, f"session {session} frame {frame_id}", show=args.show)
        print(path)


def cmd_live(args):
    positions = load_positions(args.positions)
    active = active_set(args, positions)
    storage = Storage(args.db)
    session = open_session(args, storage, positions, active)
    print("Ctrl-C to stop")
    if args.show:
        plt.ion()
    fig, ax = plt.subplots(subplot_kw={"projection": "polar"})
    bar = None
    while True:
        data, frame_id = mqtt_measure.run(active, broker=args.broker)
        out = handle_frame(data, frame_id, positions, active, storage, session)
        if out is None:
            continue
        mesh = draw_frame(ax, out, f"session {session} frame {frame_id}")
        bar = bar or fig.colorbar(mesh, ax=ax, label="dB")
        fig.savefig(args.out / f"session{session}_live.png", dpi=110)  # one file per session, overwritten: frames are in the database
        if args.show:
            plt.pause(0.1)


def cmd_sessions(args):
    storage = Storage(args.db)
    for s in storage.list_sessions():
        started = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(s["started"]))
        print(f"session {s['id']}  started {started}  frames {s['frames']}  {s['note']}")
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
    path = args.out / f"session{args.session}_frame{args.frame}_{args.method}.png"
    save_frame(out, path, f"session {args.session} frame {args.frame} ({args.method})", show=args.show)
    print(path)


common = argparse.ArgumentParser(add_help=False)  # flags every verb takes, given after the verb
common.add_argument("--broker", default="localhost")
common.add_argument("--positions", default="config/slots_old36.csv", help="slot table CSV")
common.add_argument("--active", help="CSV of pogo IDs holding a node; default: ask the network with find-nodes")
common.add_argument("--db", default="measurements.db")
common.add_argument("--out", type=Path, default=Path("out"), help="folder for the PNGs")
common.add_argument("--show", action="store_true", help="also open the plot on screen")
p = argparse.ArgumentParser(description="Hub command line; flags go after the verb, e.g. hub.py measure --show")
sub = p.add_subparsers(dest="command", required=True)
sub.add_parser("find-nodes", parents=[common], help="ping the network, print which nodes answer").set_defaults(func=cmd_find_nodes)
for name, func, text in (("measure", cmd_measure, "one frame: store, reconstruct, save a PNG"),
                         ("live", cmd_live, "measure in a loop until Ctrl-C")):
    s = sub.add_parser(name, parents=[common], help=text)
    s.add_argument("--session", type=int, help="add to this session instead of starting a new one")
    s.add_argument("--note", default="", help="free text stored with a new session")
    s.set_defaults(func=func)
sub.add_parser("sessions", parents=[common], help="list sessions in the database").set_defaults(func=cmd_sessions)
s = sub.add_parser("reprocess", parents=[common], help="reconstruct a stored frame again, e.g. with another method")
s.add_argument("--session", type=int, required=True)
s.add_argument("--frame", type=int, required=True)
s.add_argument("--method", choices=sorted(BY_NAME), default="rbf")
s.set_defaults(func=cmd_reprocess)
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
args.func(args)

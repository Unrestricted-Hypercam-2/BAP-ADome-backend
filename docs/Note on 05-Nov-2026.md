# What changed on 5 November

## The hub has a command line now: `scripts/hub.py`

The group wanted to operate the hub from the terminal, so there is one script with five verbs. Flags go after the verb.

```bash
python scripts/hub.py find-nodes                      # ping the network, print which nodes answer
python scripts/hub.py measure --show                  # one frame: store, reconstruct, PNG in out/, window with --show
python scripts/hub.py live                            # same in a loop until Ctrl-C, one window that redraws
python scripts/hub.py sessions                        # sessions in the database, with their frame ids
python scripts/hub.py reprocess --session 1 --frame <frame id>                    # redraw a stored frame, default method rbf
python scripts/hub.py reprocess --session 1 --frame <frame id> --method sh_fit    # or cubic_old, stripy_cubic
python scripts/hub.py measure -h                      # all flags: --broker --positions --active --db --out --show
```

How it behaves:

- The active set comes from `mqtt_find_nodes.run()` by default. `--active some.csv` overrides it. Nodes that answer
  but have no slot in the position table are ignored with a warning. No nodes at all: it stops before measuring.
- A frame that nobody answered is printed as "no node answered, nothing stored" and is not written to the database.
- `measure` and `live` start a new session unless you pass `--session N` to add to an existing one.
- `measure` and `reprocess` save their frame as `out/session<S>_frame<id>.png`, so they also work on a hub without
  a screen. `live` overwrites one `out/session<S>_live.png` instead of leaving a file per frame; the frames themselves
  are in the database and can be redrawn with `reprocess`. `--show` additionally opens the plot.
- Each verb is a thin call into things that already existed: `mqtt_find_nodes.run`, `mqtt_measure.run`,
  `process_frame`, `reprocess_frame`, `Storage`. Nothing in those changed.

Tested end to end against mosquitto with 8 fake nodes: all five verbs, adding to a session, reprocessing with another
method, and the two guards (no nodes found, nodes disappearing mid-session).

## Changed compared to the previous version on main

| Where | What |
|---|---|
| `scripts/hub.py` | new: `active_set`, `handle_frame`, `open_session`, and one `cmd_*` function per verb (`find-nodes`, `measure`, `live`, `sessions`, `reprocess`) |
| `backend/plot.py` | new: `draw_frame(ax, out, title)` draws one processed frame into a polar axis; `save_frame(out, path, title, show)` writes it to a PNG |
| `scripts/live.py` | removed, its loop is now `cmd_live` in `hub.py` |
| `tests/test_hub.py` | new: `sessions` and `reprocess` run as a subprocess on a temporary database, and `handle_frame` with an empty frame |

Not changed: `mqtt_measure.run`, `mqtt_find_nodes.run`, `process_frame`, `reprocess_frame`, `Storage`, and the
reconstruction methods. The command line only calls them.

## Testing with the fake node

The fake node (`mqtt_autoreply.py`) only listens to `prepare_measurement`, so it does not answer the find-nodes ping.
With fake nodes, pass `--active config/active_example.csv`. Once the fake node also replies on `active_location_IDs`,
`hub.py` works with no flags at all. And the dome still comes out flat purple with the fake node, because its
random counts between 0 and 9 read as about -69 dBm; counts in the thousands would make it look alive.

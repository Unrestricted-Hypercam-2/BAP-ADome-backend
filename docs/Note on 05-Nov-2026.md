# What changed on 5 November

## The hub has a command line now: `scripts/hub.py`

The group wanted to operate the hub from the terminal, so there is one script with five verbs. Flags go after the verb.

```bash
python scripts/hub.py find-nodes                      # ping the network, print which nodes answer
python scripts/hub.py measure --show                  # one frame: store, reconstruct, PNG in out/, window with --show
python scripts/hub.py live                            # same in a loop until Ctrl-C, one window that redraws
python scripts/hub.py sessions                        # what is in the database
python scripts/hub.py reprocess --session 1 --frame <id> --method sh_fit
python scripts/hub.py measure -h                      # all flags: --broker --positions --active --db --out --show
```

How it behaves:

- The active set comes from `mqtt_find_nodes.run()` by default. `--active some.csv` overrides it. Nodes that answer
  but have no slot in the position table are ignored with a warning. No nodes at all: it stops before measuring.
- A frame that nobody answered is printed as "no node answered, nothing stored" and is not written to the database.
- `measure` and `live` start a new session unless you pass `--session N` to add to an existing one.
- Every drawn frame is saved as `out/session<S>_frame<id>.png`, so it also works on a hub without a screen.
  `--show` additionally opens the plot.
- Each verb is a thin call into things that already existed: `mqtt_find_nodes.run`, `mqtt_measure.run`,
  `process_frame`, `reprocess_frame`, `Storage`. Nothing in those changed.

Tested end to end against mosquitto with 8 fake nodes: all five verbs, adding to a session, reprocessing with another
method, and the two guards (no nodes found, nodes disappearing mid-session).

## Changed compared to the previous version on main

| File | Change |
|---|---|
| `scripts/hub.py` | new, the command line described above |
| `scripts/live.py` | removed, `hub.py live` replaces it |
| `backend/plot.py` | `draw_frame` and `save_frame` added, the drawing code that used to be inside `live.py`; nothing else touched |
| `tests/test_hub.py` | new, three tests: `sessions` and `reprocess` run as a real subprocess on a temporary database, and the empty-frame guard. 56 tests in total |
| `README.md` | was empty, now has the install steps (venv, requirements, optional stripy extra) and where to find the scripts |
| `docs/handover_2026-11-02.md` | removed, it was notes for one meeting; what still matters is in the README and here |
| `docs/Note on 05-Nov-2026.md` | this file |
| `.gitignore` | `out/` added, the PNG folder |

Not changed: `mqtt_measure.py`, `mqtt_find_nodes.py`, `mqtt_autoreply.py`, the pipeline, storage, positions and
the reconstruction methods. The command line only calls them.

## Testing with the fake node

The fake node (`mqtt_autoreply.py`) only listens to `prepare_measurement`, so it does not answer the find-nodes ping.
With fake nodes, pass `--active config/active_example.csv`. Once the fake node also replies on `active_location_IDs`,
`hub.py` works with no flags at all. And the dome still comes out flat purple with the fake node, because its
random counts between 0 and 9 read as about -69 dBm; counts in the thousands would make it look alive.

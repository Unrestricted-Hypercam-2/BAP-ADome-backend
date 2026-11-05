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

## Per-node calibration

One frame with a known source gives an offset per node, stored with the session and taken off every later frame of
that session before reconstruction. How the expected levels are obtained is a lab choice, the code only needs the numbers:

```bash
python scripts/hub.py calibrate --expected ref.csv     # CSV with pogo_id, expected_db: a reference antenna's level at each node
python scripts/hub.py calibrate --equal                # first check only: every node is expected to read the frame's mean
```

A new session inherits the newest offsets, so calibrating is needed when the hardware changes, not every day.
`reprocess` uses the offsets stored with the frame's own session, so old results stay reproducible. One offset per
node on the summed power for now; per-channel offsets need a reference with known polarisation.

## Frame averaging

`measure --average N` takes N frames in a row, stores every raw frame, reconstructs the mean and prints the spread
per node (median and worst) as a repeatability number. The mean itself is not stored, it can always be recomputed
from the raw frames. Averaging is done on the detector counts, which is a dB average for a log detector.

## Cut through a stored frame

`reprocess --cut` finds the reconstructed peak, prints its direction and level, and draws the pattern along the plane
through it, from -90 to +90 degrees, with the measured nodes within 10 degrees of that plane as dots. Second PNG next
to the dome. Same function as the cut figure of `compare_methods`, so fake and real data are drawn the same way.

## Changed compared to the previous version on main

| Where | What |
|---|---|
| `scripts/hub.py` | new: `active_set`, `handle_frame`, `open_session`, and one `cmd_*` function per verb (`find-nodes`, `measure`, `live`, `sessions`, `reprocess`) |
| `backend/plot.py` | new: `draw_frame(ax, out, title)` draws one processed frame into a polar axis; `save_frame(out, path, title, show)` writes it to a PNG; `plot_cut(ax, curves, ...)` moved here from `compare_methods.py` |
| `scripts/live.py` | removed, its loop is now `cmd_live` in `hub.py` |
| `backend/calibration.py` | new: `offsets_from_frame(frame, expected_db)` and `equal_expected(frame)` |
| `backend/storage.py` | new table `offsets`; `set_offsets`, `load_offsets`, `latest_offsets` |
| `backend/pipeline.py` | `reconstruct_frame(..., offsets=None)` subtracts them; `process_frame` and `reprocess_frame` pass the session's offsets |
| `backend/pipeline.py` | new: `average_frames(frames)` returns the mean frame and the spread per node |
| `backend/fake.py` | `fake_measurement(..., node_offsets=None)` injects per-node gain errors for the tests |
| `scripts/hub.py` | `cmd_calibrate`; `open_session` copies the newest offsets into a new session; `cmd_measure` takes `--average N`; `cmd_reprocess` takes `--cut` |
| `tests/test_hub.py` | new: `sessions` and `reprocess` run as a subprocess on a temporary database, and `handle_frame` with an empty frame |
| `tests/test_calibration.py` | new: offsets recovered from injected errors, storage round trip, pipeline applies the session's offsets |

Not changed: `mqtt_measure.run`, `mqtt_find_nodes.run`, the reconstruction methods and the metrics.

## Testing with the fake node

The fake node (`mqtt_autoreply.py`) only listens to `prepare_measurement`, so it does not answer the find-nodes ping.
With fake nodes, pass `--active config/active_example.csv`. Once the fake node also replies on `active_location_IDs`,
`hub.py` works with no flags at all. And the dome still comes out flat purple with the fake node, because its
random counts between 0 and 9 read as about -69 dBm; counts in the thousands would make it look alive.

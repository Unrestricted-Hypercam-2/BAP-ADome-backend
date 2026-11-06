# What changed on 6 November

## Real measurements from the old dome

Two `.mat` files from the previous dome project arrived, each one frame on the same 36 slots: a WR28 waveguide and a
BBox phased array. They are in `data/old_dome/` with a README on their format. `scripts/import_mat.py` stores them in
the database, after which every hub verb works on them:

```bash
python scripts/import_mat.py data/old_dome/*.mat
python scripts/hub.py sessions
python scripts/hub.py reprocess --session 1 --frame 1 --cut
```

They were used for the real-data check in `docs/interpolation_choice.md`: leave-one-out per method on both frames.
RBF wins the waveguide, Stripy the array by a little, SH fit last on both, and all methods show 5 to 10 dB single-node
misses, which points at detector spread rather than at the interpolation. The -40 dB clip in the metrics is confirmed
by the old detector floor of -40.6 dBm.

## Smoothing tried, not adopted

RBF smoothing was swept against leave-one-out on the real frames and against the true pattern on fake sweeps.
It lowers the node error on noisy or broad data but not the pattern error, so smoothing 0 stays. Table and reasoning
in `docs/interpolation_choice.md`.

## Expected levels for calibration

`scripts/expected_levels.py --theta0 20 --phi0 214 --n 5 --peak -19.6 > expected.csv` writes the per-slot level a
reference antenna with that beam should produce, in the format `hub.py calibrate --expected` reads. Pick n or ka and
the peak from the reference antenna's datasheet or simulation.

## Changed compared to the previous version on main

| Where | What |
|---|---|
| `scripts/import_mat.py` | new: `frame_from_mat(path)` turns a `.mat` into the hub's frame dict; the script stores one session per file |
| `data/old_dome/` | new: the two `.mat` files and a README |
| `tests/test_import_mat.py` | new: round trip of one sensor's dBm values, and the script as a subprocess |
| `scripts/expected_levels.py` | new: per-slot expected level from a cos^n or Airy beam, for `calibrate --expected` |
| `tests/test_expected_levels.py` | new: the slot on the beam axis reads the peak, others less, one of n/ka required |
| `docs/interpolation_choice.md` | real-data section added, "still open" updated |

Not changed: the pipeline, the hub verbs, the reconstruction methods and the metrics.

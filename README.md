# Antenna dome backend

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # numpy, scipy, matplotlib, paho-mqtt, pytest, and this repo
python -m pytest -q
```

`ModuleNotFoundError: No module named 'backend'` means the venv is not active.

## Where is what

```
dome/            the processing library: everything the hub and the experiments call
  methods/         interpolation methods, one file each; METHODS in __init__.py is the table the charts use
  synthetic.py     test patterns (cos^n, Airy) and synthetic measurement frames
  detector.py      ADC counts to dBm and the two-channel sum (placeholder constants until subgroup 2's curve)
  pipeline.py      one frame in, pattern out: store, check, convert, calibrate, reconstruct
  positions.py     slot table, active set, node-to-angle mapping
  calibration.py   per-node offsets from a frame with a known source
  storage.py       SQLite: sessions, raw frames, offsets
  export.py        a session as CSV or .mat
  evaluate.py      every error metric of one method on one case
  plot.py, geom.py polar/3D dome plots and cut; sphere geometry
hub/             what runs on the hub computer: hub.py (the command line) and the MQTT scripts
experiments/     the comparison and sweep scripts, the old-dome import, the expected-level generator
slot_tables/     which pogo id sits at which angle, and the active sets
measurements/    real data that was not generated (two old-dome frames)
tests/           one test file per library file, plus the hub and the parsers
docs/            notes per day, the method comparison, the literature reviews, the interface page
out/             PNGs the hub writes (ignored by git)
```

## Run

- `python hub/hub.py <verb> -h`: the hub command line (find-nodes, measure, live, calibrate, sessions, reprocess, export).
- `python experiments/compare_methods.py`, `sweep_methods.py`, `sweep_curves.py`, `tune_methods.py`: the interpolation
  comparison, explained in `docs/method_comparison.md`. All commands run from the repo root.

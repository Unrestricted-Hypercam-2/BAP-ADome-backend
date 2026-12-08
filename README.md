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
backend/         the processing library: everything the scripts call
  interpolation/   interpolation methods, one file each; METHODS in __init__.py is the table the charts use
  synthetic.py     synthetic antennas, node errors and synthetic measurement frames
  detector.py      ADC counts to dBm and the two-channel sum (placeholder constants until subgroup 2's curve)
  pipeline.py      one frame in, pattern out: store, check, convert, calibrate, reconstruct
  positions.py     slot table, active set, node-to-angle mapping
  advisor.py       how many nodes an antenna needs, from the sampling study's curves
  calibration.py   per-node offsets from a frame with a known source
  storage.py       SQLite: sessions, raw frames, offsets
  metrics.py       the error measures: RMS in dB and linear, peak direction, beamwidth, sidelobes
  evaluate.py      every error metric of one method on one case
  plot.py, geom.py polar/3D dome plots and cut; sphere geometry
sampling_study/  the study behind the thesis: how many nodes an antenna needs (start at its PIPELINE.md)
plots/           the plots of that study
scripts/         everything you run: hub.py (the command line), advise.py, the MQTT scripts, the experiments
config/          which pogo id sits at which angle, and the active sets
data/            real data that was not generated (two old-dome frames)
tests/           one test file per library file, plus the hub and the parsers
docs/            the handbook, the notes per week, the advisor, why RBF, the interface page
out/             PNGs the hub writes (ignored by git)
```

## Run

The full tour, with every command and what it produces, is `docs/handbook.md`.

- `python scripts/advise_page.py`, it opens http://localhost:8050 in the browser: the advisor, antenna size and acceptable error in, number of nodes out.
- `python scripts/hub.py <verb> -h`: the hub command line (find-nodes, measure, live, calibrate, sessions, reprocess, export).
- `python scripts/show_case.py`: one test case from measurement to plots; `python scripts/sweep_nodes.py`: the node study.
  Why the dome uses RBF: `docs/why_rbf.md`. All commands run from the repo root.

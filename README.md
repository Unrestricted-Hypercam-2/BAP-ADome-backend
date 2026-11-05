# Antenna dome backend

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # numpy, scipy, matplotlib, paho-mqtt, pytest, and this repo
pip install -e ".[stripy]"          # optional, Mac/Linux only: adds the Stripy cubic method; Windows has no working wheel
python -m pytest -q
```

Without stripy everything runs, the Stripy cubic method just does not appear in the tables.
`ModuleNotFoundError: No module named 'backend'` means the venv is not active.

## Run

- `python scripts/hub.py <verb> -h`: the hub command line (find-nodes, measure, live, sessions, reprocess).
- `scripts/compare_methods.py`, `sweep_methods.py`, `sweep_curves.py`, `tune_methods.py`: the interpolation
  comparison, explained in `docs/method_comparison.md`.

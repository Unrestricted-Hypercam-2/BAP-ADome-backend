# tests

Automatic checks, `python -m pytest -q` from the repo root. One file per library file (`test_pipeline.py` for
`backend/pipeline.py`, `test_synthetic.py` for `backend/synthetic.py`, and so on), plus `test_hub.py` for the command line, `test_mqtt.py` for the MQTT parsers with a
stub client, and `test_import_mat.py` and `test_expected_levels.py` for two of the scripts, and `test_export.py` for the export.

A single file: `python -m pytest -q tests/test_pipeline.py`. A single test: add `-k name`.

Use the project's own Python: activate the virtual environment first (`source .venv/bin/activate`), otherwise an older
SciPy on the computer makes five files fail to load. A full run takes about 15 seconds; `test_hub.py` is the slow one
because it starts the real scripts.

`test_sampling_study.py` covers the files of `sampling_study/`.

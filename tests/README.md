# tests

Automatic checks, `python -m pytest -q` from the repo root. One file per library file (`test_pipeline.py` for
`backend/pipeline.py`, `test_synthetic.py` for `backend/synthetic.py`, and so on), plus `test_hub.py` for the command line, `test_mqtt.py` for the MQTT parsers with a
stub client, and `test_import_mat.py` and `test_expected_levels.py` for the two experiment scripts.

A single file: `python -m pytest -q tests/test_pipeline.py`. A single test: add `-k name`.

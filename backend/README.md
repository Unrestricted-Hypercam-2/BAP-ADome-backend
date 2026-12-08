# backend

The processing library. Everything the hub and the experiments call lives here; nothing in it talks to the network.
The study of how many nodes an antenna needs, and the advisor that came out of it, are in `sampling_study/`; `advisor.py` here belongs to the earlier study of November.

| File | Does |
|---|---|
| `pipeline.py` | One frame in, pattern out: store the raw data, check who answered, convert to dBm, subtract the calibration offsets, reconstruct. `process_frame` for live data, `reprocess_frame` for stored frames, `average_frames` for repeats |
| `interpolation/` | The interpolation methods, one file each |
| `positions.py` | Slot table and active set; gives every reading its angles on the dome |
| `detector.py` | Raw ADC counts to dBm and the sum of the two antenna channels. Placeholder constants until subgroup 2 supplies the measured curve |
| `advisor.py` | How many evenly spread nodes an antenna needs for a given error, read off the curves of the node-count study (the new dome's real slots, or the ideal layout); draws the guideline chart |
| `calibration.py` | One gain offset per node from a frame with a known source |
| `storage.py` | SQLite: sessions with their slot table, active set and offsets; raw frames |
| `export.py` | A session as CSV or MATLAB file |
| `synthetic.py` | The test antennas (`ANTENNAS`, read from MATLAB's patterns in `config/dome_reference_patterns.mat`; `FORMULAS`, our own formulas, kept to check against them), synthetic frames in the hub's format, and synthetic slot layouts for the sweeps |
| `evaluate.py` | Every error metric of one method on one case, under one name per metric |
| `metrics.py` | The grid, the error metrics and leave-one-out |
| `plot.py` | Polar and 3D dome plots, the cut through the peak, one colour per method |
| `geom.py` | Angles to unit vectors and back, angular distance |

Entry point for a live frame: `pipeline.process_frame(measurement_data, positions, active, storage, session, frame_id)`.

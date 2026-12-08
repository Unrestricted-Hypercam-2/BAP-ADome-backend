# scripts

Everything you run, from the repo root. Two kinds. The experiments listed here are the earlier study of November; the study behind the thesis is in `sampling_study/` and its plots in `plots/`.

**What runs on the hub computer**

| File | Does |
|---|---|
| `hub.py` | The command line: `find-nodes`, `measure`, `live`, `calibrate`, `sessions`, `reprocess`, `export`. `python scripts/hub.py <verb> -h` |
| `advise_page.py` | The advisor as a page in the browser, for an array with sidelobes or a single beam, on the new dome's real slots or the ideal layout: `python scripts/advise_page.py`, it opens http://localhost:8050 in the browser |
| `advise_static.py` | Writes the advisor as one self-contained page (`out/dome_advisor.html`) that needs no Python, for hosting and sharing by link |
| `advise.py` | The advisor on the command line: antenna size (cm and GHz, wavelengths, or beamwidth) and the acceptable errors of beamwidth, beam direction and sidelobe level in, number of evenly spread nodes out; on the new dome's real slots, or with `--layout ideal` on the ideal even layout |
| `mqtt_find_nodes.py` | Pings the network, returns the location IDs that answer (Tytus) |
| `mqtt_measure.py` | Requests one frame from the nodes over MQTT, returns the readings dict (Tytus) |
| `mqtt_autoreply.py` | Fake nodes for testing without hardware; answer the ping and reply with counts from a beam at their slot |

The message format between hub and nodes is in `docs/interface.md`. Quick test without hardware, three terminals:
`mosquitto -p 1883`, `python scripts/mqtt_autoreply.py 1 2 3 4 5 6`, `python scripts/hub.py measure --show`.

**Where a measurement goes**

Every frame is stored raw in `measurements.db`, one SQLite file in the repo folder, grouped in sessions. Nothing is
lost if a plot or a method changes: `hub.py reprocess` reconstructs a stored frame again. `hub.py sessions` lists
what is in the file. `hub.py export --session N` copies one session out as `out/sessionN.csv` (or `.mat` with
`--format mat`) for people who do not use this code. The file can also be opened directly with any SQLite viewer,
for example DB Browser for SQLite, or with `sqlite3 measurements.db`.

**Experiments: scripts that answer a question on synthetic patterns**

| File | Answers |
|---|---|
| `sweep_nodes.py` | The sampling study: error of the beamwidth, the beam direction and the sidelobe level against number of nodes per antenna type, for the methods or their variants; on an ideal layout or on a slot table (`--positions`, `--theta-max`, `--score-max`) |
| `show_case.py` | One test case from measurement to antenna measures, by default the previous dome's 36 positions and a 17 dB array with sidelobes: true and reconstructed pattern side by side with the cut through the peak. `--uv` and `--azel` draw it on the u-v plane or in azimuth and elevation; `--mat` saves the case for MATLAB |
| `show_case.m` | MATLAB, not Python: the same case drawn by MATLAB, with its own `pattern` and `uv2azel`, from the file `show_case.py --mat` wrote |
| `import_slots.py` | Subgroup 1's CAD export of the dome into our slot table `config/slots_dome.csv` |
| `show_slots.py` | The dome's slots seen from above, and which of them to fill for a given number of nodes (`--nodes`, `--save-active`) |
| `integrated_error.py` | The error over the whole pattern: an error map for one steered beam, and the RMS error against the steering angle |
| `compare_coverage.py` | How far down should the nodes go? The node study on the dome's slots with nodes to 60, 65, ... 90 degrees: errors against that angle |
| `scan_map.py` | Which scan states are reconstructed worse? The errors per beam direction that the node study keeps, as coloured dots on the u-v plane |
| `summary_table.py` | The summary table: errors per antenna and number of nodes over all scan states, from the tables of the node study |
| `error_levels.py` | Spacing or receivers? The errors against the level of the measurement errors, from several runs of the node study |
| `steering_errors.py` | Do the errors grow when the beam is steered? Draws the errors per steering angle that the node study keeps |
| `direction_errors.py` | Is one direction around the dome worse than another? Draws the main-lobe error per beam direction that the node study keeps |
| `reference_patterns.m` | MATLAB, not Python: computes the sixteen test antennas with MATLAB's antenna toolboxes and writes `config/dome_reference_patterns.mat`, the true patterns of every study |
| `show_reference.py` | Those sixteen antennas side by side, with a table of their beamwidths and gains |
| `compare_matlab.py` | MATLAB's patterns against our own formulas: the arrays agree to 0.01 dB, the patch is close, the real horn has sidelobes |
| `null_depth.py` | How deep a null does the dome reconstruct? Null depth found against the true null depth, for the previous dome's positions and 100, 150 and 200 nodes |
| `explain_coordinates.py` | The teaching figure for the coordinate systems: dome angles, the u-v plane, azimuth-elevation |
| `explain_coordinates.m` | MATLAB, not Python: the same coordinate figure drawn by MATLAB, the grid with its own `azel2uv` and the example direction with `uv2azel` |
| `explain_array.py` | The teaching figure for pattern multiplication: element pattern times array factor, straight and steered |
| `sweep_placement.py` | Spread the nodes evenly or cluster them around the beam? And how accurately must their positions be known? Two figures and two CSVs |
| `explain_processing.py` | The teaching figures of `docs/data_processing.md`: one simulated measurement followed from raw counts to the beamwidth, and the worked numbers |
| `explain_rbf.py` | The teaching figure of `docs/why_rbf.md`: what RBF and the old cubic draw between the nodes |
| `import_mat.py` | Loads the old-dome `.mat` frames into the database |
| `expected_levels.py` | Writes the expected level per slot for a reference antenna, for `hub.py calibrate --expected` |

Every experiment prints a table or saves a figure; none touches the measurement database except `import_mat.py`.

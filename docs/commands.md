# Commands

All the command lines we actually use, on one page. Run them from the repository folder with the environment
switched on. Any command shows its options if you put `-h` behind it.

## 1. Set up, once

Make a private Python environment for the project, so its packages do not mix with the rest of your computer.

```bash
python3 -m venv .venv
```

Switch that environment on. You do this every time you open a new terminal. On Windows it is
`.venv\Scripts\activate`.

```bash
source .venv/bin/activate
```

Install the packages the project needs.

```bash
pip install -r requirements.txt
```

Run the automatic checks to see that everything works. It takes about a minute and should end with
`136 passed, 1 skipped`.

```bash
python -m pytest -q
```

## 2. Git

Ask GitHub what is new, without changing your own files yet.

```bash
git fetch
```

Switch to our branch.

```bash
git checkout 30-Nov
```

Bring your copy up to date with GitHub.

```bash
git pull
```

## 3. Measuring with the dome

Check which nodes are switched on and answering. Do this first, so you know who is there.

```bash
python scripts/hub.py find-nodes
```

Take one measurement. The pattern is saved as a picture in `out/` and also opens on screen.

```bash
python scripts/hub.py measure --show
```

The same measurement, drawn on the u-v plane. Use `azel` instead of `uv` for azimuth and elevation.

```bash
python scripts/hub.py measure --view uv
```

Take ten measurements in a row and plot their average. Good when the readings are noisy.

```bash
python scripts/hub.py measure --average 10
```

Let every node average 50 samples before it answers, instead of the usual 10. Slower, but steadier.

```bash
python scripts/hub.py measure --samples 50
```

Write down the test frequency with the measurement, so it is printed on the plots later.

```bash
python scripts/hub.py measure --freq-ghz 28
```

Measure and write the numbers to a CSV file right away.

```bash
python scripts/hub.py measure --export
```

Keep measuring until you press Ctrl+C. A live page shows the latest pattern and which nodes answered.

```bash
python scripts/hub.py live
```

Calibrate: measure an antenna whose pattern you know, and store one correction per node. The file says what
each node should have read (see section 10 for how to make it).

```bash
python scripts/hub.py calibrate --expected expected.csv
```

On the new dome, tell the hub where the slots are and which ones hold a node. Without these two options it
assumes the old dome with 36 positions.

```bash
python scripts/hub.py measure --positions config/slots_dome.csv --active config/active_dome60.csv --show
```

## 4. Looking at stored measurements

Everything you measure is kept in `measurements.db`. This lists what is in there, with the session and frame
numbers the next commands ask for.

```bash
python scripts/hub.py sessions
```

Draw an old measurement again.

```bash
python scripts/hub.py reprocess --session 1 --frame 1
```

The same, plus a slice through the peak and the pattern as a 3D shape.

```bash
python scripts/hub.py reprocess --session 1 --frame 1 --cut --3d
```

The same measurement on the u-v plane.

```bash
python scripts/hub.py reprocess --session 1 --frame 1 --view uv
```

Rebuild it with the old dome's method instead of RBF, to compare the two.

```bash
python scripts/hub.py reprocess --session 1 --frame 1 --method cubic_old
```

Copy a session out of the database into `out/session1.csv`, to open in Excel or Python. Each row is one node
in one frame: `frame`, `pogo_id`, `node_id`, `theta_deg`, `phi_deg`, `u`, `v`, `az_deg`, `el_deg`, the raw
counts and `power_db`.

```bash
python scripts/hub.py export --session 1
```

The same as a MATLAB file.

```bash
python scripts/hub.py export --session 1 --format mat
```

## 5. Trying the hub without hardware

You can see the whole chain work with no nodes at all. Open three terminals and run one of these in each: the
message broker, six pretend nodes that see a beam, and the hub.

```bash
mosquitto -p 1883
python scripts/mqtt_autoreply.py 1 2 3 4 5 6 --beam 30 45 20
python scripts/hub.py measure --show
```

The same on the new dome: give the pretend nodes and the hub the same slot table and the same list of filled
slots. Without `--positions` the pretend nodes use the old dome's 36 positions and the picture comes out wrong.

```bash
python scripts/mqtt_autoreply.py --positions config/slots_dome.csv --active config/active_dome60.csv --beam 30 45 20
python scripts/hub.py measure --positions config/slots_dome.csv --active config/active_dome60.csv --show
```

Load the real measurements of the previous dome into the database, then look at them like any other session.

```bash
python scripts/import_mat.py data/old_dome/*.mat
python scripts/hub.py reprocess --session 1 --frame 1 --cut
```

## 6. The new dome's slots

Turn subgroup 1's CAD file into our own slot table. Only needed again when they send a new file.

```bash
python scripts/import_slots.py data/subgroup1/dome_points_spherical_oversampled.csv --out config/slots_dome_1107.csv
```

## 7. How many nodes an antenna needs

Open the advisor as a page in the browser: antenna size and frequency in, number of nodes and the slots to fill out.

```bash
python -m sampling_study.advisor_page
```

How the study behind the advisor is run again is in `sampling_study/PIPELINE.md`.

# Commands

All the command lines we actually use, on one page. Run them from the repository folder with the environment
switched on. Any command shows its options if you put `-h` behind it. The handbook explains the ideas; this
page is only for looking up what to type.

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

Turn subgroup 1's CAD file into our own slot table, `config/slots_dome.csv`. Only needed again when they send
a new file.

```bash
python scripts/import_slots.py data/subgroup1/dome_points_spherical_def.csv
```

Draw all the slots, seen from above.

```bash
python scripts/show_slots.py
```

Pick 60 slots that are spread evenly, draw them, and write the list of slots to fill.

```bash
python scripts/show_slots.py --nodes 60 --save-active config/active_dome60.csv
```

## 7. The Dome Advisor: how many nodes do we need?

Open the advisor as a page in the browser. This is the easy way.

```bash
python scripts/advise_page.py
```

Ask in the terminal instead: how many nodes for an antenna with a 26 degree beam?

```bash
python scripts/advise.py --beamwidth 26
```

If you do not know the beamwidth, give the antenna's size and the frequency.

```bash
python scripts/advise.py --size-cm 3 --freq-ghz 28
```

The other way round: we have 41 nodes, what can we measure with them?

```bash
python scripts/advise.py --nodes 41 --freq-ghz 28
```

The advisor answers for nodes over the whole dome. With `--coverage` it answers for nodes spread only down to that
angle from the top, read from the study down to 75 degrees and scaled with the surface the nodes cover; that rule is
checked against our runs for 65 to 90 degrees.

```bash
python scripts/advise.py --beamwidth 17 --coverage 90
```

The advisor also prints the command that writes the list of slots to fill for the number it advises. Run that, then
check the list with `--positions` as below.

```bash
python scripts/show_slots.py --nodes 154 --theta-max 117 --save-active config/active_154.csv
```

What exactly a given set of filled slots measures: the advisor simulates the measurement on those positions (33 beam
directions, 20 draws of the node errors) for the array of the study nearest in beamwidth. About ten seconds.

```bash
python scripts/advise.py --beamwidth 26 --positions config/active_dome60.csv
```

The answer for a perfectly even layout instead of our real slots, to see how much the slots cost.

```bash
python scripts/advise.py --size-cm 3 --freq-ghz 28 --layout ideal
```

## 8. One simulated case as a picture

A made-up measurement of a known antenna: the true pattern, what the old method and RBF make of it, and a
slice through the peak.

```bash
python scripts/show_case.py --save out/case.png
```

The same with a steered beam on 60 of the new dome's slots, on the u-v plane. Change `--uv` to `--azel` for
azimuth and elevation.

```bash
python scripts/show_case.py --type array_4x4 --positions config/slots_dome.csv --nodes 60 --theta-max 75 \
    --theta0 23.6 --phi0 45 --uv --save out/case_uv.png
```

## 9. The studies

The big one: how many nodes each antenna needs on the real slots. It runs every antenna, so it is slow; add
`--types array_4x4` to try a single antenna first.

```bash
python scripts/sweep_nodes.py --set shown --positions config/slots_dome.csv --theta-max 75 --score-max 75 \
    --steer-u 0 0.2 0.4 0.6 0.8 --seeds 8 --turn --nodes 20 30 40 60 80 100 120 160 200 300 400 --out out/dome_75
```

The same study on an ideal even layout, with all the methods.

```bash
python scripts/sweep_nodes.py
```

How far down the dome should the nodes go? Draws the errors for 60° to 90°.

```bash
python scripts/compare_coverage.py
```

Does it get worse when the beam is steered away from the top?

```bash
python scripts/steering_errors.py
```

Is one direction around the dome worse than the others?

```bash
python scripts/direction_errors.py
```

The error map of one pattern, and the error of the whole pattern against the steering angle, RBF next to the
old method.

```bash
python scripts/integrated_error.py --steer 0 11.5 23.6 36.9 53.1 --seeds 8 --turn
```

The same error map for several beam directions at once, without measurement errors.

```bash
python scripts/integrated_error.py --type array_6x6 --nodes 100 --map 0 0 23.6 45 53.1 200 --only-map --no-errors
```

The summary run: three arrays, four node counts, 100 random draws. Slow, about a quarter of an hour per antenna.

```bash
python scripts/sweep_nodes.py --set shown --types array_4x4 --nodes 36 60 100 200 --seeds 100 --turn \
    --positions config/slots_dome.csv --theta-max 75 --score-max 75 --steer-u 0 0.2 0.4 0.6 0.8 --out out/summary_4x4
```

Prints the summary table from the stored runs. Add `--method "Old cubic"` for the old method.

```bash
python scripts/summary_table.py
```

Yes or no per antenna and number of nodes, and which measure misses its target when it is no.

```bash
python scripts/summary_table.py --verdict --tables docs/figures/dome/summary_sweep.csv docs/figures/dome/extended_sweep.csv
```

The same study without any measurement errors, to see what the node spacing alone costs.

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 --nodes 60 100 --node-db 0 --channel-db 0 --noise 0 \
    --positions config/slots_dome.csv --theta-max 75 --steer-u 0 0.2 0.4 0.6 0.8 --out out/clean
```

Draws the errors against the level of the measurement errors, from the four stored runs.

```bash
python scripts/error_levels.py --runs 0=docs/figures/dome/level_0.csv 0.5=docs/figures/dome/level_0.5.csv \
    1=docs/figures/dome/level_1.csv 2=docs/figures/dome/level_2.csv
```

Which beam directions are reconstructed worse? One dot per scan state, coloured by the error.

```bash
python scripts/scan_map.py --grid 0.1 --type array_6x6 --nodes 100
```

Only the three maps that matter: the error weighted by power, the beamwidth and the sidelobe level.

```bash
python scripts/scan_map.py --grid 0.1 --panels weighted width sll --save docs/figures/scan_map_6x6_short.png
```

The coverage angles drawn on the dome in 3-D.

```bash
python scripts/show_slots.py --nodes 100 --sphere 60 75 90 117 --save docs/figures/coverage_sphere.png
```

How deep a null can the dome still show?

```bash
python scripts/null_depth.py
```

Is it better to spread the nodes evenly or to cluster them around the beam, and how exactly do we need to know
where they sit?

```bash
python scripts/sweep_placement.py
```

## 10. Figures for explaining, and one helper

What RBF and the old method draw between the nodes, in one picture.

```bash
python scripts/explain_rbf.py out/rbf.png
```

One measurement followed through every processing step, a figure per step.

```bash
python scripts/explain_processing.py out
```

The three ways of naming a direction: θ-φ, u-v, azimuth-elevation.

```bash
python scripts/explain_coordinates.py
```

How the pattern of an array comes about.

```bash
python scripts/explain_array.py
```

Check that our array formulas agree with MATLAB.

```bash
python scripts/compare_matlab.py
```

Make the file that `calibrate --expected` needs: what each node should read from a known antenna pointing in
a known direction.

```bash
python scripts/expected_levels.py --theta0 20 --phi0 214 --n 5 --peak -19.6 > expected.csv
```

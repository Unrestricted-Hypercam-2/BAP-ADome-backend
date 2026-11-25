# Commands

Every useful command line of this branch on one page. Run them from the folder of the repository, with the
environment switched on. Add `-h` to any command to see all its options. What each one is for and what comes
out is explained in `handbook.md`.

## 1. Set up, once

```bash
python3 -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                # the automatic checks: 136 passed, 1 skipped
```

## 2. Git

```bash
git fetch
git checkout 30-Nov                # this branch
git pull                           # get the latest
```

## 3. Measuring with the dome: the hub

```bash
python scripts/hub.py find-nodes                         # who is on the network?
python scripts/hub.py measure --show                     # one measurement, picture in out/ and on screen
python scripts/hub.py measure --view uv                  # drawn on the u-v plane
python scripts/hub.py measure --view azel                # drawn in azimuth and elevation
python scripts/hub.py measure --average 10               # ten measurements, averaged
python scripts/hub.py measure --samples 50               # each node averages 50 samples in one reading
python scripts/hub.py measure --freq-ghz 28              # store the test frequency with the session
python scripts/hub.py measure --export                   # measure and write the CSV straight away
python scripts/hub.py live                               # measure in a loop until Ctrl+C
python scripts/hub.py calibrate --expected expected.csv  # one measurement of a known antenna: a correction per node
```

For the new dome add the slot table and the list of filled slots to any of them:

```bash
python scripts/hub.py measure --positions config/slots_dome.csv --active config/active_dome60.csv --show
```

## 4. Stored measurements

```bash
python scripts/hub.py sessions                                      # what is stored: session and frame numbers
python scripts/hub.py reprocess --session 1 --frame 1               # draw a stored measurement again
python scripts/hub.py reprocess --session 1 --frame 1 --cut --3d    # with a cut through the peak and a 3D shape
python scripts/hub.py reprocess --session 1 --frame 1 --view uv     # on the u-v plane
python scripts/hub.py reprocess --session 1 --frame 1 --method cubic_old   # with the previous dome's method
python scripts/hub.py export --session 1                            # out/session1.csv
python scripts/hub.py export --session 1 --format mat               # out/session1.mat, for MATLAB
```

The export has one row per node per frame: `frame`, `pogo_id`, `node_id`, `theta_deg`, `phi_deg`, `u`, `v`,
`az_deg`, `el_deg`, the raw counts and `power_db`.

## 5. Trying the hub without hardware

Three terminals:

```bash
mosquitto -p 1883                                              # terminal 1: the message broker
python scripts/mqtt_autoreply.py 1 2 3 4 5 6 --beam 30 45 20   # terminal 2: six simulated nodes
python scripts/hub.py measure --show                           # terminal 3: the hub
```

The real measurements of the previous dome:

```bash
python scripts/import_mat.py data/old_dome/*.mat
python scripts/hub.py sessions
python scripts/hub.py reprocess --session 1 --frame 1 --cut
```

## 6. The new dome's slots

```bash
python scripts/import_slots.py data/subgroup1/dome_points_spherical_def.csv   # subgroup 1's file into config/slots_dome.csv
python scripts/show_slots.py                                                  # all slots, seen from above
python scripts/show_slots.py --nodes 60 --save-active config/active_dome60.csv   # pick 60 evenly spread slots to fill
```

## 7. The Dome Advisor: how many nodes?

```bash
python scripts/advise_page.py                                    # the advisor as a page in the browser
python scripts/advise.py --beamwidth 26                          # nodes needed for a 26 degree beam
python scripts/advise.py --size-cm 3 --freq-ghz 28               # the same from the antenna's size and frequency
python scripts/advise.py --nodes 41 --freq-ghz 28                # the reverse: what can 41 nodes measure?
python scripts/advise.py --size-cm 3 --freq-ghz 28 --layout ideal   # on an ideal even layout instead of the real slots
```

## 8. One test case as a picture

```bash
python scripts/show_case.py --save out/case.png                  # true pattern, old method, RBF and the cut
python scripts/show_case.py --type array_4x4 --positions config/slots_dome.csv --nodes 60 --theta-max 75 \
    --theta0 23.6 --phi0 45 --uv --save out/case_uv.png          # steered beam on the dome's slots, u-v plane
python scripts/show_case.py --positions config/slots_dome.csv --nodes 60 --theta0 23.6 --phi0 45 --azel   # azimuth and elevation
```

## 9. The studies

```bash
# how many nodes each antenna needs, on the dome's real slots (the long one: add --types to run one antenna)
python scripts/sweep_nodes.py --set shown --positions config/slots_dome.csv --theta-max 75 --score-max 75 \
    --steer-u 0 0.2 0.4 0.6 0.8 --seeds 8 --turn --nodes 20 30 40 60 80 100 120 160 200 300 400 --out out/dome_75
python scripts/sweep_nodes.py                                    # the same on an ideal layout, all methods

python scripts/compare_coverage.py                               # how far down should the nodes go?
python scripts/steering_errors.py                                # do the errors grow when the beam is steered?
python scripts/direction_errors.py                               # is one direction around the dome worse?
python scripts/integrated_error.py --steer 0 11.5 23.6 36.9 53.1 --seeds 8 --turn   # error map and integrated error against steering
python scripts/null_depth.py                                     # how deep a null can the dome show?
python scripts/sweep_placement.py                                # even spread or clustered? how exact must positions be?
```

## 10. Teaching figures and helpers

```bash
python scripts/explain_rbf.py out/rbf.png                        # what RBF and the old method draw between the nodes
python scripts/explain_processing.py out                         # a measurement followed step by step
python scripts/explain_coordinates.py                            # theta-phi, u-v, azimuth-elevation
python scripts/explain_array.py                                  # how an array's pattern comes about
python scripts/compare_matlab.py                                 # do our array formulas agree with MATLAB?
python scripts/expected_levels.py --theta0 20 --phi0 214 --n 5 --peak -19.6 > expected.csv   # the file calibrate --expected needs
```

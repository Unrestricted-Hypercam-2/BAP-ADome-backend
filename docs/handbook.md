# Handbook: what is in this repository and how to use it

This is the backend of the Wireless Reconfigurable Antenna Dome, written by subgroup 3. It takes the readings of the
nodes on the dome and turns them into a radiation pattern. It also answers the question the supervisors asked us:
how many nodes does the dome need for a given antenna?

The handbook walks through everything on the `30-Nov` branch. For each part it gives the command, what comes
out, and what the result tells you. The last sections say what is finished and what is still in progress.

If you need to understand the system within five minutes, read section 1 and run the three commands in section 2.

## 1. The idea in one paragraph

The dome has a limited number of nodes. Each node measures the power it receives from the antenna in the middle, in
its own direction. Between the nodes nothing is measured, so the software has to fill in the gaps. That is called
interpolation. We compared five ways of doing it and chose one, called RBF. Then we used test antennas computed in
MATLAB, where the true pattern is known, to find out how many nodes are needed before the filled-in pattern is good
enough, first on an ideal layout and then on the real slots of the new dome. The result is a guideline, and a small
tool called the Dome Advisor that reads the guideline for you.

## 2. Getting started

You need Python 3.11 or newer. From the folder of the repository:

```
python3 -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
```

The last line runs the automatic checks. You should see `136 passed, 1 skipped` after about a minute. If you
see `No module named 'backend'`, the virtual environment is not active: run the `source` line again.

Three commands that show the whole project:

```
python scripts/advise_page.py                      # the Dome Advisor opens in your browser
python scripts/show_case.py --save out/case.png    # one test case: true pattern, old method, RBF, the cut
python scripts/explain_rbf.py out/rbf.png          # what RBF and the old method draw between the nodes
```

The third one draws nothing on screen. It writes the picture to `out/rbf.png` and prints that path; open the file to
see it.

Every command in this handbook is run from the folder of the repository, with the virtual environment active.

## 3. What is where

| Folder | What is in it |
|---|---|
| `backend/` | The library. Everything that calculates lives here. You never run these files directly. |
| `backend/interpolation/` | The five interpolation methods, one file each. |
| `scripts/` | Everything you run: the hub, the advisor, the experiments. |
| `config/` | The slot tables: which slot sits at which angle on the dome. `slots_dome.csv` is the new dome, `slots_old36.csv` the previous one. The test antennas from MATLAB are here too. |
| `data/` | Two real measurements from the previous dome, and the slot positions as subgroup 1 sent them. |
| `docs/` | The documents, including this one, and the figures of the study. |
| `tests/` | The automatic checks. |
| `mqtt example files/` | Tytus's first MQTT experiments. Nothing uses them any more. |

On GitHub, the text next to every file and folder says what it is. That is the quickest way to find something.

## 4. Operating the dome: the hub

The hub is one program with seven commands, some shown here with more than one option. It finds the nodes, asks them for a measurement, stores it, and draws
the pattern.

| Command | What it does | What you get |
|---|---|---|
| `python scripts/hub.py find-nodes` | Asks the network who is there | The list of slots that answered |
| `python scripts/hub.py measure --show` | One measurement | The pattern as a picture in `out/`, and on screen |
| `python scripts/hub.py measure --view uv` | One measurement, drawn on the u-v plane (`--view azel` for azimuth and elevation) | The same pattern in the coordinates the supervisors asked for |
| `python scripts/hub.py measure --average 10` | Ten measurements, averaged | One picture, and how much each node varied |
| `python scripts/hub.py measure --freq-ghz 28` | One measurement in a new session at 28 GHz | The frequency is stored with the session and printed on every picture of it |
| `python scripts/hub.py measure --samples 50` | One measurement, each node averaging 50 samples | A less noisy reading per node |
| `python scripts/hub.py live` | Measures in a loop until you press Ctrl+C | A live page with the latest pattern and which nodes answered, see below |
| `python scripts/hub.py calibrate --expected file.csv` | One measurement of a known antenna | One correction per node, stored and applied from then on; nodes more than 20 dB below the strongest one are skipped and named |
| `python scripts/hub.py sessions` | Lists what is stored | Session numbers and frame numbers |
| `python scripts/hub.py reprocess --session 1 --frame 1 --cut --3d` | Draws a stored measurement again | The pattern, a slice through its peak, and the pattern as a 3D shape |
| `python scripts/hub.py export --session 1` | Copies a session out | `out/session1.csv`, or a MATLAB file with `--format mat`. Every reading has its θ, φ, u, v, azimuth and elevation |

Add `-h` after any command to see its options, for example `python scripts/hub.py export -h`.

**Two kinds of averaging.** `--samples N` is done inside the node: it takes N samples and sends back their mean.
`--average N` is done on the hub: it asks for N complete readings, stores each, and averages them, which also shows
how much each node varies between readings. They can be combined.

**The live page.** While `live` runs, start `python -m http.server -d out 8000` in a second terminal and open
`http://localhost:8000/live.html`. The page shows the latest pattern and refreshes every two seconds.

**Where the data goes.** Every measurement is saved raw in one file, `measurements.db`, in the folder of the
repository. Nothing has to be exported to be kept. Because the raw readings are stored, an old measurement can be
drawn again later with a different method or a better calibration. The file opens in any SQLite viewer.

**The warning you will see.** The hub prints a warning that the detector constants are placeholders. That is
correct. We do not have the measured detector curve from subgroup 2 yet, so the power levels in dB are not real
power. The shape of the pattern is still right.

### Trying it without hardware

No nodes are needed to see the hub work. Open three terminals:

```
mosquitto -p 1883                                              # terminal 1: the message broker
python scripts/mqtt_autoreply.py 1 2 3 4 5 6 --beam 30 45 20   # terminal 2: six simulated nodes
python scripts/hub.py measure --show                           # terminal 3: the hub
```

The simulated nodes behave like real ones. They answer the hub with readings taken from a beam pointing 30 degrees
from the top. To watch every message pass, run `mosquitto_sub -v -t '#'` in a fourth terminal. You will see the hub
ask who is there, the nodes answer, the hub announce a measurement, and each node send its reading back. The exact
format of these messages is in `interface.md`.

### The real measurements from the old dome

```
python scripts/import_mat.py data/old_dome/*.mat
python scripts/hub.py sessions
python scripts/hub.py reprocess --session 1 --frame 1 --cut
```

This loads the two measurements we received from the previous dome, a waveguide and an eight-channel array, and
draws them with our method. They are the only real data in the project.

### Connecting to real sensor nodes

The backend can not currently automatically set up a network. 
Instead, you will need to follow the instructions found in `network_setup.md` to manually create a network.
Once the network is set up according to specifications, any powered sensor nodes in range can be registered
by using the `python scripts/hub.py find-nodes` command.

## 5. The new dome's slots

Subgroup 1 sent the positions of every slot of the new dome: 747 slots on 21 panels, about 77 cm from the centre,
from the top down to 117° (below the level of the antenna).

| Command | What it does |
|---|---|
| `python scripts/import_slots.py data/subgroup1/dome_points_spherical_def.csv` | Turns their CAD export (`data/subgroup1/`) into our slot table `config/slots_dome.csv` |
| `python scripts/show_slots.py` | Draws all slots, seen from above |
| `python scripts/show_slots.py --nodes 60 --save-active config/active_dome60.csv` | Picks 60 slots spread evenly down to 75° from the top, draws them, and writes the list of slots to fill |

The dome will not have a node in every slot. `show_slots.py --nodes N` answers "which N slots do we fill?".

Three things in the table are our own choice until subgroup 1 confirms them: which direction is φ = 0, that the
antenna sits at the centre, and the numbering of the slots. They are listed in `Note on 28-Nov-2026.md`.

## 6. The Dome Advisor

This is the tool the supervisors asked for. You give it the antenna and the errors you accept, and it tells you how
many nodes to use.

**Two node layouts.** The advisor reads one of two studies:

| Layout | What it is | Covers |
|---|---|---|
| New dome, all slots (the default) | Nodes on subgroup 1's slots, spread evenly over the whole dome, down to 117° from the top | 20 to 747 nodes; the same antennas; 264 cases per point |
| New dome, top part (`--layout dome75`, or `--coverage 75`) | Nodes on subgroup 1's slots, spread evenly down to 75° from the top | 20 to 400 nodes; twelve antennas, from a dish to a patch; 264 cases per point |
| Ideal even layout | Nodes on a perfectly even layout down to 75° | 10 to 400 nodes; the same twelve antennas; 12 cases per point |

Use the first for the dome we are building. The second is kept for comparison, and for fewer than 20 nodes.

**In the browser:**

```
python scripts/advise_page.py
```

A page opens at `http://localhost:8050`. Choose the kind of antenna (an array with sidelobes, or a single beam) and
fill in its size and the frequency. The acceptable errors (beamwidth, beam direction, sidelobe level), the distance
to the nodes, the node layout and the method are under "More options". You get the number of nodes in large type,
the errors to expect at that number, and the guideline chart with your antenna marked on the line of its kind; the
other kind is drawn in grey for comparison. Stop it with Ctrl+C.

**In the terminal:**

```
python scripts/advise.py --size-cm 3 --freq-ghz 28
python scripts/advise.py --size-cm 3 --freq-ghz 28 --layout ideal
```

For a 3 cm array at 28 GHz the first prints about 135 nodes over the whole new dome, with calibration, and not
reachable without calibration. It adds how far off the beamwidth, the beam direction and the sidelobe level will be
at that number. For a single beam of that width it prints about 292 nodes. With `--coverage 75`, the nodes only down to 75° from the top, it is about 79 and 148. The second gives about 100 and 191 on the ideal layout. The default targets are: beamwidth within 10 %, beam direction within 10 % of the beamwidth,
sidelobe level within 2 dB.

**How the answer is computed.** The antenna size is the aperture width: the width of the radiating part, for an
array the full width of the row of elements, not the circuit board. Example: 3 cm at 28 GHz, an array.

| Step | Formula | Example |
|---|---|---|
| 1. Wavelength | 30 / frequency in GHz, in cm (the speed of light is 30 cm x GHz) | 30 / 28 = 1.07 cm |
| 2. Size in wavelengths | size / wavelength | 3 / 1.07 = 2.8 |
| 3. Beamwidth | 50.8 degrees / size in wavelengths, at most 180 | 50.8 / 2.8 = 18 degrees |
| 4. Far-field distance | 2 x size x size / wavelength | 2 x 9 / 1.07 = 17 cm |
| 5. Number of nodes | read from the study of the chosen layout, see below | about 135 |

Step 3 holds for an antenna that is fed equally over its whole width, such as an array with equal elements. Its
pattern is sin(x)/x with x = pi x size x sin(angle) / wavelength; the power is half at x = 1.3916, which gives a
beamwidth of 0.886 wavelengths / size in radians, or 50.8 degrees. For 4, 8 and 12 elements at half a wavelength the
exact values are 26.3, 12.8 and 8.5 degrees, against 25.4, 12.7 and 8.5 from the rule. An antenna fed weaker towards
its edge has a wider beam than this, so give the measured beamwidth with `--beamwidth` if you know it. Step 4 is a check: if the nodes are closer to the antenna
than this distance, the page warns that the dome does not see the far-field pattern. Step 5 takes the two test
antennas of the study whose beamwidths lie on either side (here the 5×5 and the 4×4 array, 20 and 26 degrees), blends
their curves of error against number of nodes, and reads off the number of nodes from which every error stays below
its target. The test antennas are computed by MATLAB; single beams and arrays with sidelobes are two separate sets.

**The other way round.** If the number of nodes is fixed, ask what they can measure:

```
python scripts/advise.py --nodes 41 --freq-ghz 28
```

With 41 nodes on the new dome's slots: arrays with sidelobes down to about 24 degrees wide (the 4×4 array), and
single beams down to about 28 degrees, which is an antenna of about 2.3 cm at 28 GHz.

**As a file to share.** `python scripts/advise_static.py` writes `out/dome_advisor.html`. That one file works on
any computer by double-clicking it. Nothing has to be installed, and it can be put on any web host.

**What the advisor warns about.** Two things. An antenna that is too large for the dome is not in its far field,
and more nodes do not fix that. At 77 cm and 28 GHz the limit is 6.4 cm. And a beam narrower than the narrowest test
antenna of the chosen layout is outside the study: the answer is then a lower bound. The advisor does not grade null
depth: the dome shows nulls only down to about −24 dB with 100 nodes and −32 dB with 400, whatever the measurement error
(`scripts/null_depth.py`).

## 7. The experiments

These scripts produced the results. Each one answers one question. They use test antennas whose true pattern is
known, so the error can be measured.

| Command | The question | What comes out | Time |
|---|---|---|---|
| `python scripts/sweep_nodes.py` | How many nodes does each antenna need, on an ideal layout? | One figure per antenna, `docs/figures/nodes_*.png`, and `nodes_sweep.csv` | about an hour |
| `python scripts/sweep_nodes.py --positions config/slots_dome.csv --steer-u 0 0.2 0.4 0.6 0.8 --turn ...` | The same on the new dome's real slots, with the beam steered in equal steps of u = sin θ and another selection of slots per draw | `docs/figures/dome/sweep_to_75.csv`, `steering_to_75.csv` and `draws_to_75.csv`; the full command is in `commands.md` | about ten minutes on eight cores |
| `python scripts/compare_coverage.py` | How far down the dome should the nodes go, from 60° to 90°? | `docs/figures/coverage.png` | seconds |
| `python scripts/scan_map.py` | Which scan states are reconstructed worse? One dot per beam direction, coloured by the error | `docs/figures/scan_map_6x6.png` | seconds |
| `python scripts/summary_table.py` | The errors per array size and number of nodes, as a table | printed | seconds |
| `python scripts/error_levels.py --runs ...` | Is the limit the spacing of the nodes or the receivers? | `docs/figures/error_levels.png` | seconds |
| `python scripts/steering_errors.py` | Do the errors grow when the beam is steered? | `docs/figures/steering_errors.png` | seconds |
| `python scripts/direction_errors.py` | Is one direction around the dome worse than another? | `docs/figures/direction_errors.png` | seconds |
| `python scripts/show_case.py --positions config/slots_dome.csv --nodes 60 --theta0 20 --phi0 45 --uv` | What does one case look like, with a steered beam? | True pattern, old method, RBF and the cut; `--azel` for azimuth and elevation, `--mat` to hand the case to MATLAB | seconds |
| `matlab -batch "addpath('scripts'); show_case"` | Does MATLAB draw the same? | The same case drawn by MATLAB, with its own `pattern` and `uv2azel` | a minute |
| `python scripts/integrated_error.py` | How large is the error over the whole dome, and does it grow when the beam is steered? | `error_map.png` and `error_vs_steering.png` | a few minutes |
| `python scripts/null_depth.py` | How deep a null can the dome show? | `null_depth.png` | a few minutes |
| `python scripts/sweep_placement.py` | Spread the nodes evenly or cluster them around the beam? How accurately must their positions be known? | Two figures and two tables | a minute |
| `python scripts/compare_matlab.py` | Do our array formulas agree with MATLAB? | `matlab_vs_formula.png` | seconds |
| `python scripts/explain_processing.py out` | What happens to a measurement, step by step? | The teaching figures and the worked numbers of `docs/data_processing.md` | seconds |
| `python scripts/explain_rbf.py out/rbf.png` | What does a method actually draw between the nodes? | One teaching figure | seconds |
| `python scripts/explain_coordinates.py` and `explain_array.py` | What are θ-φ, u-v, azimuth-elevation, and how does an array's pattern come about? | Two teaching figures | seconds |
| `python scripts/expected_levels.py --theta0 20 --phi0 214 --n 5 --peak -19.6 > expected.csv` | What should each node read from a known antenna? | The file that `hub.py calibrate --expected` needs | seconds |

The numbers of both `sweep_nodes` runs are stored as CSV, so their figures can be redrawn in seconds with `--replot`,
and the advisor reads them without running the study again.

### How to read the node-count figures

Each figure is for one antenna. Along the bottom is the number of nodes. The panels show how far off the beamwidth,
the beam direction and the sidelobe level are. A method has enough nodes from where its line stays below the target
(10 %, 10 % of the beamwidth, 2 dB). The previous dome's method (old cubic) is orange-red, RBF blue. The dashed
black line is RBF without calibration.

## 8. What we found

Nodes needed with RBF and calibration, for beamwidth within 10 %, beam direction within 10 % of the beamwidth and
sidelobe level within 2 dB:

| Antenna | Beamwidth | On the new dome's slots | On the ideal layout |
|---|---|---|---|
| Patch | 58° | 20 or fewer | 10 |
| Horn | 29° | 30 ± 1 | 31 |
| 4×4 array | 26° | 33 ± 5 | 42 |
| 5×5 array | 20° | 59 ± 12 | 74 |
| 6×6 array | 17° | 89 ± 12 | 110 |
| 8×8 array | 12.5° | 193 ± 23 | 234 |
| 10×10 array | 10° | 259 ± 52 | 184 |
| Dish | 9° | 351 ± 11 | 346 |
| 12×12 array | 8.5° | more than 400 | more than 400 |

The first column starts at 20 nodes, the fewest tested on the real slots. The ± is the spread over eight random
draws, each on its own selection of slots.

**RBF is the method we use.** It needs the fewest nodes and assumes nothing about the shape of the pattern. On the
real slots the old dome's method reaches the targets for no array narrower than 26°. The one exception is the dish, a
single narrow beam, where the old method needs fewer nodes (220 against 351). `why_rbf.md` gives the reasons on one page.

**The new dome's panels are not the limit.** The real slots need about as many nodes as the ideal layout.

**Spread the nodes from the top down to somewhere between 65° and 85°.** In that range the error hardly changes;
at 60° it is about 1 dB higher. We use 75°, the middle. Calibration with one reference antenna at the top argues
against going lower: its signal is 12 dB down at 75° and 21 dB down at 85°.

**Calibration is necessary.** Without it the targets are not reached, whatever the number of nodes. One correction
per node is enough.

**A narrower beam costs more nodes.** Roughly, nodes ≈ 31 000 / beamwidth², with the beamwidth in degrees; the
distance between nodes is then about 0.7 times the beamwidth.

**A steered beam is reconstructed almost as well as one at the top.** Steering out to 53° costs at most about 0.5 dB
in the main lobe (4×4 array on 100 slots: 1.5 to 1.9 dB at every angle), and RBF stays below the old method.

**The error sits on the nulls.** The beam and the sidelobe levels are reconstructed; deep nulls are filled in. The
dome shows a null down to about −16 dB with 36 nodes, −24 dB with 100 and −27 dB with 200.

**Node positions must be known to about 1 degree.** That is 13 mm on a dome of 77 cm radius. This and the next
point come from an earlier study on the ideal layout.

**Spread the nodes evenly, unless the beam is narrow.** Clustering nodes around the beam makes beams of 30 degrees
and wider worse. For a 20 degree beam it helps, but the beam direction has to be known first.

## 9. The five methods in one line each

The dome uses RBF. The other four stay in the code so an old measurement can be drawn again with any of them.

| Method | Idea | File |
|---|---|---|
| Old cubic | The previous dome's method: flatten the dome, connect the nodes into triangles, put a curved patch on each | `cubic_old.py` |
| RBF | Bend a thin sheet through all node values at once, with distances measured in real space | `rbf.py` |
| SH fit | Add up wave shapes that live on a whole sphere, the standard in antenna measurement | `sh_fit.py` |
| Slepian | The same waves, recombined so they live on the measured part of the sphere only | `slepian.py` |
| Lobe+RBF | First fit one beam shape, then use RBF for what is left over | `lobe_rbf.py` |

## 10. The documents

| Document | Read it when |
|---|---|
| `handbook.md` | You want to know what exists and how to run it. This file. |
| `why_rbf.md` | You want to know why the dome uses RBF, on one page. |
| `commands.md` | You know what you want to do and only need the command line. |
| `Note on 2-Dec-2026.md` | You want the latest results: the error weighted by power, which measure fails in the node table, the scan map explained, where to place the nodes. |
| `Note on 28-Nov-2026.md` | You want the full study behind them: how the error is defined, the summary table per array size and number of nodes, how far down the nodes go. |
| `Advisor.md` | You want the details of the advisor and the placement study. |
| `data_processing.md` | You want to follow one measurement from counts to pattern, step by step. |
| `interface.md` | You work on the nodes and need the message format. |
| `network_setup.md`, `MQTT_setup.md` | You need to set up the hub's Wi-Fi hotspot and the message broker. Written by Tytus. |

## 11. What is done

- The hub: find the nodes, measure, average, calibrate, store, reprocess, export, a live page, and the pattern in
  three views (from above, u-v, azimuth-elevation).
- RBF as the method, with the previous dome's method kept for comparison.
- Sixteen test antennas computed by MATLAB, and a model of the errors of the nodes.
- The new dome's slot table, and a tool that picks which slots to fill.
- The node-count study, on the ideal layout and on the real slots, with and without calibration.
- Steered beams, the integrated error and the null depth study.
- The same test case drawn in Python and in MATLAB.
- The Dome Advisor in three forms, for both layouts.
- A demonstration of the full exchange between hub and nodes, with simulated nodes.
- 136 automatic checks.

## 12. What is still in progress

**Waiting for hardware.** No measurement from the new nodes has been processed yet. Until then everything above
runs on simulated nodes and on the two old measurements.

**Waiting for the other subgroups.**

- Subgroup 1: which direction on the dome is φ = 0, where the antenna sits, the numbering of the slots, and how many
  nodes there will be.
- Subgroup 2: the measured detector curve, which replaces the placeholder constants in `backend/detector.py`, and
  the real error between nodes. We assumed 2 dB per node and 0.5 dB between the two channels.

**Still to do on our side.**

- Process a real measurement from the new dome, in all three views.
- Calibration on real hardware, and what to do with nodes below 75°.

**Still to decide.** Merging this branch into `main`.

## 13. Things to know before you rely on the numbers

Every number in the guideline comes from simulation. Each point is the average of 264 simulated cases on the real
slots (33 beam directions, eight random draws, each on its own selection of slots) and 12 on the ideal layout, so read every node count as "about". The far-field limit uses the standard
textbook rule, which is on the strict side.

None of this changes the conclusions in section 8. It does mean the exact node counts will move when real
measurements and the real node errors are in.

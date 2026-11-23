# Handbook: what is in this repository and how to use it

This is the backend of the Wireless Reconfigurable Antenna Dome, written by subgroup 3. It takes the readings of the
nodes on the dome and turns them into a radiation pattern. It also answers the question the supervisors asked us:
how many nodes does the dome need for a given antenna?

The handbook walks through everything on the `green-light` branch. For each part it gives the command, what comes
out, and what the result tells you. The last two sections say what is finished and what is still in progress.

If you need to understand the system within five minutes, read section 1 and run the three commands in section 2.

## 1. The idea in one paragraph

The dome has a limited number of nodes. Each node measures the power it receives from the antenna in the middle, in
its own direction. Between the nodes nothing is measured, so the software has to fill in the gaps. That is called
interpolation. We compared five ways of doing it and chose one, called RBF. Then we used synthetic antennas, where
the true pattern is known, to find out how many nodes are needed before the filled-in pattern is good enough. The
result is a guideline, and a small tool called the Dome Advisor that reads the guideline for you.

## 2. Getting started

You need Python 3.11 or newer. From the folder of the repository:

```
python3 -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
```

The last line runs the automatic checks. You should see `95 passed, 1 skipped` after about fifteen seconds. If you
see `No module named 'backend'`, the virtual environment is not active: run the `source` line again.

Three commands that show the whole project:

```
python scripts/advise_page.py                      # the Dome Advisor opens in your browser
python scripts/compare_methods.py                  # five methods on one measurement, four figures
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
| `config/` | The slot tables: which slot sits at which angle on the dome. |
| `data/` | Two real measurements from the previous dome. |
| `docs/` | The documents, including this one, and the figures of the study. |
| `tests/` | The automatic checks. |
| `mqtt example files/` | Tytus's first MQTT experiments. Nothing uses them any more. |

On GitHub, the text next to every file and folder says what it is. That is the quickest way to find something.

## 4. Operating the dome: the hub

The hub is one program with seven commands. It finds the nodes, asks them for a measurement, stores it, and draws
the pattern.

| Command | What it does | What you get |
|---|---|---|
| `python scripts/hub.py find-nodes` | Asks the network who is there | The list of slots that answered |
| `python scripts/hub.py measure --show` | One measurement | The pattern as a picture in `out/`, and on screen |
| `python scripts/hub.py measure --average 10` | Ten measurements, averaged | One picture, and how much each node varied |
| `python scripts/hub.py measure --freq-ghz 28` | One measurement in a new session at 28 GHz | The frequency is stored with the session and printed on every picture of it |
| `python scripts/hub.py measure --samples 50` | One measurement, each node averaging 50 samples | A less noisy reading per node |
| `python scripts/hub.py live` | Measures in a loop until you press Ctrl+C | A live page with the latest pattern and which nodes answered, see below |
| `python scripts/hub.py calibrate --expected file.csv` | One measurement of a known antenna | One correction per node, stored and applied from then on; nodes more than 20 dB below the strongest one are skipped and named |
| `python scripts/hub.py sessions` | Lists what is stored | Session numbers and frame numbers |
| `python scripts/hub.py reprocess --session 1 --frame 1 --cut --3d` | Draws a stored measurement again | The pattern, a slice through its peak, and the pattern as a 3D shape |
| `python scripts/hub.py export --session 1` | Copies a session out | `out/session1.csv`, or a MATLAB file with `--format mat` |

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

## 5. The Dome Advisor

This is the tool the supervisors asked for. You give it the antenna and the errors you accept, and it tells you how
many nodes to use.

**In the browser:**

```
python scripts/advise_page.py
```

A page opens at `http://localhost:8050`. Choose the kind of antenna (an array with sidelobes, or a single beam) and fill in its size and the frequency. The
acceptable errors (beamwidth, beam direction, sidelobe level), the distance to the nodes and the method are under
"More options". You get the number of nodes in large type, the errors to expect at that number, and the guideline
chart with your antenna marked on the line of its kind; the other kind is drawn in grey for comparison. Stop it with Ctrl+C.

**In the terminal:**

```
python scripts/advise.py --size-cm 3 --freq-ghz 28
```

For a 3 cm antenna at 28 GHz this prints: about 137 evenly spread nodes with calibration for a single beam, about 68
if the antenna is an array with sidelobes, and not reachable without calibration. It adds how far off the beamwidth,
the beam direction and the sidelobe level will be at that number. The default targets are: beamwidth within 10 %,
beam direction within 10 % of the beamwidth, sidelobe level within 2 dB.

**How the answer is computed.** The antenna size is the aperture width: the width of the radiating part, for an
array the full width of the row of elements, not the circuit board. Example: 3 cm at 28 GHz, an array.

| Step | Formula | Example |
|---|---|---|
| 1. Wavelength | 30 / frequency in GHz, in cm (the speed of light is 30 cm x GHz) | 30 / 28 = 1.07 cm |
| 2. Size in wavelengths | size / wavelength | 3 / 1.07 = 2.8 |
| 3. Beamwidth | 60 degrees / size in wavelengths, at most 180 | 60 / 2.8 = 21 degrees |
| 4. Far-field distance | 2 x size x size / wavelength | 2 x 9 / 1.07 = 17 cm |
| 5. Number of nodes | read from the sampling study, see below | about 68 |

Step 3 is the textbook rule that the beamwidth in radians is about the wavelength divided by the aperture width;
one radian is 57 degrees, and 60 is the rounded value for a real antenna. It is good to about 15 percent, so give
the measured beamwidth with `--beamwidth` if you know it. Step 4 is a check: if the nodes are closer to the antenna
than this distance, the page warns that the dome does not see the far-field pattern. Step 5 takes the two test
antennas of the study whose beamwidths lie on either side (here the 5×5 and the 4×4 array, 20 and 26 degrees), blends
their curves of error against number of nodes, and reads off the number of nodes from which every error stays below
its target. The test antennas are computed by MATLAB; single beams and arrays with sidelobes are two separate sets.

**The other way round.** If the number of nodes is fixed, ask what they can measure:

```
python scripts/advise.py --nodes 41 --freq-ghz 28
```

With the 41 nodes of the previous dome: single beams down to about 28 degrees wide, which is an antenna of about
2.3 cm at 28 GHz, and arrays with sidelobes down to about 26 degrees.

**As a file to share.** `python scripts/advise_static.py` writes `out/dome_advisor.html`. That one file works on
any computer by double-clicking it. Nothing has to be installed, and it can be put on any web host.

**What the advisor warns about.** Two things. An antenna that is too large for the dome is not in its far field,
and more nodes do not fix that. At 53 cm and 28 GHz the limit is 5.3 cm. And a beam narrower than the narrowest test antenna (8 to 9 degrees)
is outside the study: the answer is then a lower bound. The advisor does not grade null depth; see `Note on 22-Nov-2026.md`.

## 6. The experiments

These scripts produced the results. Each one answers one question. They use synthetic antennas, so the true pattern
is known and the error can be measured.

| Command | The question | What comes out | Time |
|---|---|---|---|
| `python scripts/sweep_nodes.py` | How many nodes does each kind of antenna need? | Six figures `docs/figures/nodes_*.png` and a table | 5 minutes |
| `python scripts/sweep_nodes.py --set variants` | Do the three ideas from the literature improve RBF? | One figure per antenna (`variants_*.png`, not kept in the repository) and a table | 8 minutes |
| `python scripts/compare_methods.py --save out/compare` | How do the five methods differ on one measurement? | Four figures and a table | seconds |
| `python scripts/sweep_curves.py --vary noise --save out/noise.png` | How does each method cope with noise? | One figure | 2 minutes |
| `python scripts/sweep_curves.py --vary missing --save out/missing.png` | And with nodes that fall silent? | One figure | 2 minutes |
| `python scripts/sweep_placement.py` | Spread the nodes evenly or cluster them around the beam? How accurately must their positions be known? | Two figures and two tables | a minute |
| `python scripts/sweep_methods.py --seeds 3` | Which method is best on average, on the 36 old slots? | A table with a paired comparison | 8 minutes |
| `python scripts/tune_methods.py --seeds 2` | What are the best settings of each method? | A table | several minutes |
| `python scripts/explain_processing.py out` | What happens to a measurement, step by step? | Five teaching figures and the worked numbers of `docs/data_processing.md` | seconds |
| `python scripts/explain_rbf.py out/rbf.png` | What does a method actually draw between the nodes? | One teaching figure | seconds |
| `python scripts/demo_fake.py --theta0 30 --phi0 45` | What does one measurement look like? | A plot of the node values | seconds |
| `python scripts/plot_slots.py` | Where do the nodes sit? | A 3D plot of the dome | seconds |
| `python scripts/expected_levels.py --theta0 20 --phi0 214 --n 5 --peak -19.6 > expected.csv` | What should each node read from a known antenna? | The file that `hub.py calibrate --expected` needs | seconds |

The two `sweep_nodes` runs are the heart of the project. The numbers of the first are stored in `docs/figures/nodes_sweep.csv`,
so its figures can be redrawn in seconds with `--replot`, without running the study again. The variants run is not stored.

### How to read the node-count figures

Each figure is for one kind of antenna. Along the bottom is the number of nodes, from 10 to 200. The left panel is
the error in the main beam, with a grey line at 1 dB. Where a method's line drops below the grey line, that method
has enough nodes. The right panel is how far off the beam direction is. The solid lines are the methods with
calibration. The dashed black line is RBF without calibration.

## 7. What we found

Nodes needed for 1 dB error in the main beam, with calibration:

| Antenna | Old method | RBF | Slepian | Lobe+RBF |
|---|---|---|---|---|
| Short dipole, very wide | not reached | 10 | 103 | 20 |
| Half-wave dipole, very wide | not reached | 11 | 101 | 26 |
| Patch, 60 degrees | 108 | 17 | 80 | 28 |
| Horn, 30 degrees | 40 | 30 | 72 | 10 |
| Narrow horn, 20 degrees | 62 | 53 | 163 | 35 |
| Array with sidelobes, 13 degrees | not reached | not reached | not reached | not reached |
| Fan beam, 13 by 50 degrees | not reached | not reached | not reached | not reached |

The numbers are where the mean error curve crosses 1 dB, interpolated between the tested node counts. Close to the target the answer is not sharp: at 30 nodes the horn's error is 1.00 dB with a spread of 0.14 dB over beam directions and random draws, so read every number as "about".

**RBF is the method we use.** It needs the fewest nodes on almost every antenna and assumes nothing about the shape
of the pattern. The old dome's method needs several times more nodes for the same result. Lobe+RBF does better on
the two horns, but only because it assumes a single clean beam, which is exactly what a horn has.

**Calibration is necessary.** Without it no method gets below about 1 dB, whatever the number of nodes. One
correction per node is enough.

**Wide beams are easy, narrow beams are expensive.** A dipole needs about 10 nodes, a 20 degree beam about 55.

**Antennas with sidelobes are out of reach.** The sidelobes are narrower than any realistic distance between
nodes. The dome still finds where such a beam points, to within about 2 degrees from 120 nodes on.

**Spread the nodes evenly, unless the beam is narrow.** Clustering nodes around the beam makes beams of 30 degrees
and wider worse. For a 20 degree beam it halves the nodes needed, from about 53 to about 28, but the beam direction
has to be known first.

**Node positions must be known to about 1 degree.** That is 9 mm on a dome of 53 cm radius. For a 30 degree beam a
2 degree error already uses up the 1 dB budget, and more nodes do not make up for it.

**In a dome like the old one, the number of nodes is the limit.** The far field allows antennas up to 5.3 cm at
28 GHz. Forty-one nodes resolve antennas up to 2.7 cm. So more node positions are worth building.

**Three ideas from the literature did not beat plain RBF.** Smoothing the surface to the known node error, fitting
linear power, and fitting amplitude each help somewhere and hurt somewhere else. We kept them as options.

## 8. The five methods in one line each

| Method | Idea | File |
|---|---|---|
| Old cubic | The previous dome's method: flatten the dome, connect the nodes into triangles, put a curved patch on each | `cubic_old.py` |
| RBF | Bend a thin sheet through all node values at once, with distances measured in real space | `rbf.py` |
| SH fit | Add up wave shapes that live on a whole sphere, the standard in antenna measurement | `sh_fit.py` |
| Slepian | The same waves, recombined so they live on the measured part of the sphere only | `slepian.py` |
| Lobe+RBF | First fit one beam shape, then use RBF for what is left over | `lobe_rbf.py` |

`guide.md` explains these from the beginning, with a figure.

## 9. The documents

| Document | Read it when |
|---|---|
| `handbook.md` | You want to know what exists and how to run it. This file. |
| `guide.md` | You want to understand the interpolation work from the bottom. |
| `Advisor.md` | You want the full study: setup, tables, every variant tested, what the 2021 paper adds. |
| `Note on 11-Nov-2026.md` | You want to know what changed after the meeting of 9 November. |
| `interface.md` | You work on the nodes and need the message format. |
| `network_setup.md` | You need to set up the hub's Wi-Fi hotspot. Written by Tytus. |
| `method_comparison.md`, `interpolation_choice.md` | You want the first comparison, on the 36 old slots. |
| `literature_sampling.md`, `literature_interpolation.md`, `literature_improvements.md` | You want the papers behind the choices. |

## 10. What is done

- The hub: find the nodes, measure, average, calibrate, store, reprocess, export, and a live page.
- Five interpolation methods in one place, with the same interface, tested against each other.
- Six synthetic antennas and a model of the errors of the nodes.
- The sampling study: error against number of nodes, per antenna and per method, with and without calibration.
- The guideline, as a chart and as the Dome Advisor in three forms.
- A demonstration of the full exchange between hub and nodes, with simulated nodes.
- Ninety-five automatic checks.
- The documents listed above.

## 11. What is still in progress

**Waiting for hardware.** The real nodes can join the network and send a test message. They do not listen to the
hub or send readings yet. Until they do, everything above runs on simulated nodes and on the two old measurements.

**Waiting for numbers from the other subgroups.**

- The measured detector curve, from subgroup 2. It replaces the placeholder constants in `backend/detector.py`, and
  the hub's warning then disappears.
- The real error between nodes, from subgroup 2. We assumed 2 dB per node and 0.5 dB between the two channels.
- The real node positions, from subgroup 1. The study uses an even test layout down to 75 degrees. The table goes
  into `config/`, and `sweep_nodes.py` runs again on it.

**Waiting for an answer from the supervisors.** We asked which error the guideline should be based on, whether
antennas with sidelobes are in scope, and how many nodes the final dome will have. The study runs again once we
know, with more random draws so the guideline can show a range and not a single number.

**Still to build on our side.**

- A single-beam test antenna that does not match Lobe+RBF's assumption, for a fairer comparison.
- Calibration on real hardware.

**Still to decide.** Merging this branch into `main`. The library is called `backend` on both, so Tytus's code
keeps working, but the methods moved into `backend/interpolation/` and `fake.py` became `synthetic.py` plus
`detector.py`.

## 12. Things to know before you rely on the numbers

Every number in the guideline comes from simulation. Each point is the average of twelve simulated cases, so "about
50 nodes" means roughly 40 to 65. The far-field limit uses the standard textbook rule, which is on the strict side.
And the literature behind the method choices was read as summaries, with two papers and the 2021 dome paper read in
full.

None of this changes the conclusions in section 7. It does mean the exact node counts will move when the real node
positions and the real node errors are in.

# Advisor: how many nodes the dome needs

## The sampling study

`scripts/sweep_nodes.py`, rerun in the week of 16 November 2026 on antennas computed by MATLAB
(`scripts/reference_patterns.m`, see `Note on 22-Nov-2026.md`).

- **Antennas:** sixteen, at 28 GHz. Single antennas: dipole, open waveguide, Vivaldi, patch, corner reflector, small
  horn, horn, dish. Arrays at half a wavelength: 3×3, 4×4, 5×5, 6×6, 8×8, 10×10, 12×12, and an 8×2 fan beam.
- **Nodes:** 10 to 400, spread evenly down to 75 degrees from the top.
- **Errors:** every node has a 2 dB gain error and 0.5 dB per channel, 0.3 dB noise per reading; with and without
  calibration.
- **Cases:** six beam directions, two random draws each, so 12 cases per point.
- **What is graded:** the antenna measures read from the reconstructed pattern. Targets: beamwidth within 10 %, beam
  direction within 10 % of the beamwidth, and for an antenna with sidelobes the sidelobe level within 2 dB.

Figures `docs/figures/nodes_<type>.png`, every curve (all six methods) in `docs/figures/nodes_sweep.csv`.

Nodes needed to meet all targets, calibrated:

| Antenna | Beamwidth | Old cubic | RBF |
|---|---|---|---|
| Dipole (doughnut) | 137° | - | 10 |
| Open waveguide | 80° | - | - |
| Vivaldi | 70° | - | 19 |
| Patch | 59° | - | 10 |
| Corner reflector | 50° | 112 | 17 |
| Small horn | 41° | 104 | 20 |
| 3×3 array | 35° | 126 | 20 |
| Horn | 29° | 67 | 31 |
| 4×4 array | 26° | 143 | 42 |
| 8×2 fan beam | 26° | 374 | 181 |
| 5×5 array | 20° | 264 | 74 |
| 6×6 array | 17° | 350 | 110 |
| 8×8 array | 12.5° | 300 or more | 234 |
| 10×10 array | 10° | - | 184 |
| Dish | 9° | 331 | 346 |
| 12×12 array | 8° | - | - |

"-" means not reached with up to 400 nodes. The numbers are where the mean error curve stays below the target,
interpolated between the tested node counts, so read every number as "about".

What it says:

- **RBF needs about two to six times fewer nodes than the old cubic** for every beam of 17° and wider.
- **The narrower the beam, the more nodes.** Rule of thumb for RBF: nodes ≈ 31 000 / beamwidth², beamwidth in degrees.
  The node spacing is then about 0.7 × the beamwidth.
- **Arrays with sidelobes are now resolved,** given enough nodes: 42 for the 4×4 array, about 200 for 10° to 13°.
- **Calibration is necessary.** Without it RBF reaches the targets for no antenna, at any node count up to 400.
- **Null depth is a separate limit:** with 36 nodes a null is shown no deeper than about −16 dB, with 200 nodes
  about −27 dB (`scripts/null_depth.py`). The advisor does not grade it.

Caveats:

- The old cubic's sidelobe error does not fall steadily with more nodes: it rises above the 2 dB target once more, at 120 nodes
  for the 3×3 and 4×4 arrays, 200 for the 5×5 and 300 for the 6×6, so later for a larger array. Its counts in the table are where
  the errors stay below the targets after that rise (the first time all targets are met is at 73, 90, 191 and 192 nodes). For the
  8×8 array such a rise may lie beyond the 400 nodes tested, hence "300 or more". RBF shows no such rise.
- The dipole, the open waveguide, the Vivaldi and the fan beam have uneven beams; one beamwidth says little about
  them, so they are studied but not used as references by the advisor.
- Above 200 nodes the beamwidth error of wide beams rises again (patch: 6 % at 200 nodes, 10 % at 400), because RBF
  passes exactly through every node and keeps each node's leftover error. This is why the open waveguide never meets
  the 10 % target.
- Between 29° and 9° the single-beam references are the horn and the dish only, and the dish has a high level
  outside its beam. Single-beam advice in that range is the weakest part.
- The node grid is synthetic; the real one from subgroup 1 goes in `config/` and the sweep reruns on it.

## What the 2021 dome paper adds

Musters, Coesoij, Migliore, Schettino and Spirito (ARFTG 2021, DOI 10.1109/ARFTG52261.2021.9640079) describe the
previous dome. Four points from it are now in the advisor.

- The paper already determines the number of sampling points by simulation: a known pattern is sampled with a
  varying number of points and graded on the reconstruction. Our study is that method, extended to several antenna
  types, node errors and calibration.
- It grades a reconstruction on antenna parameters: the beamwidth and the pointing angle of the beam. The advisor
  now reports both at the advised node count.
- The previous dome had 41 nodes, at 53 cm from the antenna. The advisor says which beams 41 nodes can handle, the
  chart marks that level, and `advise.py --nodes N` answers the reverse question for any N.
- At 53 cm the antenna must be small enough to be in its far field: by the usual rule 2 D^2 / wavelength, at most
  5.3 cm at 28 GHz. The advisor warns when the antenna is larger; more nodes do not help then. The paper points to
  relaxed criteria (Derat 2018, 2019), which we have not applied.

The paper also interpolates the values in dB "for the best results", which matches our test below, and its own
interpolation relies on the nodes sitting on rings, which a reconfigurable dome cannot assume.

## Variants tested: smoothing, fitting domain, horizon ring

*From the earlier study on our own formula antennas (up to 200 nodes, target 1 dB in the main lobe); not rerun on the MATLAB antennas.*

`python scripts/sweep_nodes.py --set variants` runs the same study for options on the methods, chosen from
`literature_improvements.md`. Its figures and curves are not kept in the repository; a run writes them as
`variants_<type>.png` and `variants_sweep.csv`. Nodes
needed for 1 dB in the main lobe, calibrated:

| type | RBF | RBF, smoothed | RBF in power | RBF in amplitude | Slepian | Slepian, no ring |
|---|---|---|---|---|---|---|
| dipole | 10 | 15 | 10 | 10 | 120 | 15 |
| patch | 20 | 20 | 40 | 20 | 80 | 30 |
| horn | 30 | 40 | 160 | 30 | 80 | 80 |
| narrow horn | 60 | 60 | - | 80 | 200 | 160 |
| array, fan | - | - | - | - | - | - |

- **Plain RBF in dB stays the default**: no variant needs fewer nodes on any antenna type.
- **Smoothing matched to the node error** (`rbf(..., noise_db=0.5)`, the discrepancy principle) does not help with few
  nodes, where it flattens the beam, and helps from about 120 nodes: 0.35 to 0.28 dB on the horn. Without calibration
  it is worth much more at high node counts: 1.5 to 0.7 dB at 200 nodes, because many nodes average the 2 dB errors.
  On the patch it also halves the error of the beam direction, 6 to 3 degrees.
- **Fitting linear power** (`domain="power"`) is clearly worse on every beam and only equal on the dipole.
- **Fitting amplitude** (`domain="amplitude"`) equals dB on wide beams, is worse on the narrow horn, and is better on
  the antennas with sidelobes: 4.4 to 2.5 dB at 200 nodes on the array. Still short of the 1 dB target.
- **The Slepian fit without the horizon ring** (`pad_db=None`) needs far fewer nodes on wide patterns, 120 to 15 on
  the dipole, as the literature on truncated measurements predicts; RBF still needs fewer or as many everywhere.
  On the narrow beams it has a cost: without the ring it can put a false peak at the rim, and the beam direction is
  then off by 30 to 60 degrees on the array. The ring stays on by default.
- Interpolating each polarisation separately was not built: nodes do not share an orientation, so one channel is
  not the same field component from node to node.

## The advisor

Antenna size (or beamwidth) and the acceptable errors in; the number of evenly spread nodes out. Three ways to use it:

| Command | What it is |
|---|---|
| `python scripts/advise_page.py` | A page in the browser, http://localhost:8050; runs on the hub laptop without internet |
| `python scripts/advise_static.py` | Writes `out/dome_advisor.html`, one self-contained page that needs no Python and can be hosted and opened by link |
| `python scripts/advise.py --beamwidth 30` | The same on the command line |

On the pages you first choose the kind of antenna, an array with sidelobes or a single beam, and get one answer for that kind:
the number of nodes, the errors to expect at that number, and the chart with the antenna marked on the line of its kind.

The calculation is `backend/advisor.py`: `Advisor().answer(beamwidth, targets, sidelobes=True)` for one kind, as the pages use it,
and `Advisor().advise(beamwidth, targets)` for both at once, as the command line prints it.
The static page carries the curves inside the file and is checked to give the same node counts.

**How it works.** It reads the study's curves and keeps two families of reference antennas:

- single beams: patch, corner reflector, small horn, horn, dish (59° down to 9°);
- arrays with sidelobes: 3×3 up to 12×12 (35° down to 8°).

For a given beamwidth it takes the two references that bracket it, interpolates their error-against-nodes curves, and
reports the smallest node count from which every target is met, calibrated and uncalibrated. For a beam as narrow as
the arrays it also gives the answer "if the antenna has sidelobes". `--aperture` in wavelengths, or `--size-cm` with
`--freq-ghz`, converts to beamwidth with the textbook 60 / aperture rule. The method is RBF; the old cubic can be
chosen for comparison. The advice holds for evenly spread nodes.

**Examples** (RBF, calibrated, default targets):

| Antenna | Single beam | With sidelobes |
|---|---|---|
| 30° beam | about 30 nodes | about 30 nodes |
| 20° beam | about 173 nodes | about 78 nodes |
| 4 cm at 28 GHz (16° beam) | about 242 nodes | about 115 nodes |
| 13° beam | about 319 nodes | about 222 nodes |

The single-beam counts below 29° rest on the dish and are probably too high; for an array, read the right column.

**The reverse question,** `python scripts/advise.py --nodes N`: the narrowest beam N nodes can handle.

| Nodes | Single beam down to | Array with sidelobes down to |
|---|---|---|
| 41 (previous dome) | 28° | 26° |
| 100 | 22° | 18° |
| 200 | 17° | 14° |
| 400 | 9° | 9° |

The guideline in one figure, drawn by `python scripts/advise.py --chart docs/figures/guideline.png`:

![nodes needed against beamwidth](figures/guideline.png)

Read it from the antenna size on the top axis or the beamwidth on the bottom axis, up to the line for a single beam
or an array, across to the number of nodes. It covers 8 to 59 degrees. Rerunning the sweep on the real node table
updates the advice.


## Where to put the nodes: evenly, or around the beam?

*From the earlier study on our own formula antennas (cos^n horns, up to 200 nodes, target 1 dB in the main lobe); not rerun on the MATLAB antennas. The "array with sidelobes" row is the 8×8 array.*

The supervisors asked for a guideline on the distribution as well as the number. `scripts/sweep_placement.py` runs
the study again with part of the nodes placed nearest the beam direction and the rest spread evenly over what is
left. RBF, with calibration, five draws, six beam directions.

![Even against clustered placement](figures/placement_layout.png)

Error in the main beam / over the whole dome, in dB:

| Antenna | Nodes | All evenly spread | 30 % around the beam | 60 % around the beam |
|---|---|---|---|---|
| Patch, 60 degrees | 20 | 0.86 / 1.44 | 1.11 / 2.00 | 1.45 / 2.58 |
| Patch, 60 degrees | 40 | 0.42 / 0.88 | 0.50 / 1.00 | 0.87 / 1.73 |
| Horn, 30 degrees | 40 | 0.67 / 0.96 | 1.10 / 1.32 | 1.20 / 1.54 |
| Horn, 30 degrees | 80 | 0.37 / 0.45 | 0.37 / 0.57 | 0.38 / 0.84 |
| Narrow horn, 20 degrees | 20 | 4.76 / 2.31 | 2.96 / 1.78 | 1.53 / 3.21 |
| Narrow horn, 20 degrees | 40 | 1.38 / 0.98 | 1.18 / 0.99 | 0.50 / 0.89 |
| Narrow horn, 20 degrees | 80 | 0.57 / 0.59 | 0.39 / 0.52 | 0.30 / 0.21 |
| Array with sidelobes | 40 | 8.42 / 6.95 | 9.36 / 6.97 | 7.66 / 6.94 |

What it says:

- **Even spreading is the right default.** For the patch and the 30 degree horn, clustering makes the main beam
  worse at every node count, and the rest of the dome worse still. Their beams are already wide compared with the
  distance between evenly spread nodes, so the extra nodes in the beam add little and the nodes taken from the rest
  are missed.
- **Clustering pays for a narrow beam.** For the 20 degree beam, 60 % of the nodes around the beam reaches 1 dB
  with about 28 nodes where even spreading needs about 53. With 40 nodes the error drops from 1.4 to 0.5 dB.
- **It needs prior knowledge.** The nodes can only be clustered around the beam if its direction is known before
  the measurement. For a steered beam that is the thing being measured. A workable procedure is two steps: measure
  once with an even layout to find the beam, then move nodes towards it. The reconfigurable panels allow that.
- **It does not rescue antennas with sidelobes.** The array stays 6 to 9 dB off whatever the placement.

Rule of thumb: cluster only when the beam is narrower than about one and a half times the spacing between evenly
spread nodes. With 40 nodes down to 75 degrees the spacing is about 20 degrees, so the limit is a beam of about 30
degrees, which is where the table changes sign.

## How accurately must the node positions be known?

The processing places each reading at the position the table gives for its slot. If the node really sits somewhere
slightly different, the reading is put in the wrong place. In the same script every node is moved by a random
small angle while the processing keeps using the table.

![Effect of node position errors](figures/placement_position.png)

Error in the main beam in dB, against the RMS position error:

| Antenna | Nodes | 0 degrees | 1 degree | 2 degrees | 3 degrees | 5 degrees |
|---|---|---|---|---|---|---|
| Patch, 60 degrees | 40 | 0.42 | 0.44 | 0.52 | 0.63 | 0.93 |
| Horn, 30 degrees | 40 | 0.67 | 0.78 | 1.07 | 1.43 | 2.25 |
| Horn, 30 degrees | 80 | 0.37 | 0.54 | 0.88 | 1.25 | 2.04 |
| Narrow horn, 20 degrees | 80 | 0.57 | 0.84 | 1.37 | 1.97 | 3.31 |

What it says:

- **Narrow beams are sensitive.** For the 30 degree horn with 40 nodes, a 2 degree position error uses up the whole
  1 dB budget. For the 20 degree beam, 1 degree already costs 0.3 dB and 2 degrees costs 0.8 dB.
- **Wide beams are forgiving.** The patch stays under 1 dB up to 5 degrees.
- **More nodes do not cure it.** At 80 nodes the horn's error with a 3 degree position error is 1.25 dB, against
  0.37 dB with exact positions. Once the positions are the limit, adding nodes adds wrong positions.

Rule of thumb: know the positions to about one twentieth of the beamwidth, so about 1 degree for the antennas this
dome is meant for. On a dome of 53 cm radius, 1 degree is 9 mm. This is a requirement on how well the position
reported for each slot matches where the node's antennas are, which is a number subgroup 1 needs to know.

Reproduce both: `python scripts/sweep_placement.py`, about a minute. Curves in
`docs/figures/placement_layout.csv` and `placement_position.csv`.

## The building block of the spline: thin plate, linear or cubic

*From the earlier study on our own formula antennas (cos^n horns, up to 200 nodes, target 1 dB in the main lobe); not rerun on the MATLAB antennas. The "array with sidelobes" row is the 8×8 array.*

A study of a similar problem in acoustics (Ackermann et al., 2021, in `literature_interpolation.md`) found that the
simplest spline did best. `python scripts/sweep_nodes.py --set kernels` runs our study with three building blocks.
Nodes needed for 1 dB in the main beam, with calibration:

| Antenna | Thin plate (ours) | Linear | Cubic |
|---|---|---|---|
| Dipole, short | 10 | 12 | 10 |
| Half-wave dipole | 11 | 13 | 10 |
| Patch | 17 | 20 | 18 |
| Horn, 30 degrees | 30 | 46 | 29 |
| Narrow horn, 20 degrees | 54 | 94 | 61 |

The linear kernel is clearly worse on beams. The cubic one is about equal, a little better on the widest patterns
and a little worse on the narrowest. Nothing here is a reason to change, so the thin plate stays.

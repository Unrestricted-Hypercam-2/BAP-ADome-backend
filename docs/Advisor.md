# Advisor: how many nodes the dome needs

## The sampling study

`scripts/sweep_nodes.py`: seven antenna types (short dipole doughnut, half-wave dipole, microstrip patch, horn-like cos^20 of 30 degrees,
narrow horn-like cos^45 of 20 degrees, 8x8 array with sidelobes, 8x2 fan beam), nodes from 10 to 200 spread evenly to 75 degrees, every node with a 2 dB gain error
and 0.5 dB per channel, with and without relative calibration, four candidate methods, six beam directions, five
random draws of the node errors per direction (30 cases per point). Figures `docs/figures/nodes_<type>.png`, every curve in `docs/figures/nodes_sweep.csv`.

Nodes needed for the main lobe (truth within 20 dB of its peak) to be right to 1 dB RMS, calibrated:

| type | Old cubic | RBF | Slepian | Lobe+RBF |
|---|---|---|---|---|
| dipole (short) | - | 10 | 103 | 20 |
| half-wave dipole | - | 11 | 101 | 26 |
| patch | 108 | 17 | 80 | 28 |
| horn | 40 | 30 | 72 | 10 |
| narrow horn (20 deg) | 62 | 53 | 163 | 35 |
| array (13 deg, sidelobes) | - | - | - | - |
| fan (13 x 50 deg) | - | - | - | - |

The numbers are where the mean error curve crosses 1 dB, interpolated between the tested node counts. Close to the target the answer is not sharp: at 30 nodes the horn's error is 1.00 dB with a spread of 0.14 dB over beam directions and random draws, so read every number as "about".

What it says: smooth antennas need few nodes, 10 to 30 with RBF; the old cubic needs several times more; the Slepian
fit needs more nodes than RBF everywhere; Lobe+RBF wins only where the antenna is a lobe. Arrays with sidelobes are
not resolved by any method at any count up to 200: the main lobe stays 3 to 4 dB off because the sidelobe structure
falls between nodes, although the beam direction is found within 2 degrees from about 120 nodes. Calibration is
worth about 1 dB on every smooth antenna: uncalibrated, RBF stays near 1.6 dB and no method gets below 1 dB, regardless of node count.

Caveats: the dipole's "peak direction" is meaningless (a ring maximum); both horns are cos^n patterns, which is
Lobe+RBF's own model, so its numbers there are a best case; the slot grid is synthetic, the real one from subgroup 1
goes in `config/` and the sweep reruns on it.

## What the 2021 dome paper adds

Musters, Coesoij, Migliore, Schettino and Spirito (ARFTG 2021, DOI 10.1109/ARFTG52261.2021.9640079) describe the
previous dome. Four points from it are now in the advisor.

- The paper already determines the number of sampling points by simulation: a known pattern is sampled with a
  varying number of points and graded on the reconstruction. Our study is that method, extended to several antenna
  types, node errors and calibration.
- It grades a reconstruction on antenna parameters: the beamwidth and the pointing angle of the beam. The advisor
  now reports both, in degrees, at the advised node count, next to the RMS error.
- The previous dome had 41 nodes, at 53 cm from the antenna. The advisor says which beams 41 nodes can handle, the
  chart marks that level, and `advise.py --nodes N` answers the reverse question for any N.
- At 53 cm the antenna must be small enough to be in its far field: by the usual rule 2 D^2 / wavelength, at most
  5.3 cm at 28 GHz. The advisor warns when the antenna is larger; more nodes do not help then. The paper points to
  relaxed criteria (Derat 2018, 2019), which we have not applied.

The paper also interpolates the values in dB "for the best results", which matches our test below, and its own
interpolation relies on the nodes sitting on rings, which a reconfigurable dome cannot assume.

## Variants tested: smoothing, fitting domain, horizon ring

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

As a page: `python scripts/advise_page.py`, it opens http://localhost:8050 in the browser. Antenna size (aperture width), frequency and acceptable
error in; the number of nodes, the caveats and the guideline chart with the antenna marked out. It runs on the hub
laptop without internet. The calculation is `backend/advisor.py`, one `Advisor().advise(beamwidth, error)` call that
any other interface can use. For people without the repo, `python scripts/advise_static.py` writes the same advisor as one self-contained page:
the curves are inside the file and the calculation runs in the browser, checked to give the same node counts as
`backend/advisor.py`. That file can be hosted anywhere and opened by link. The same on the command line:

The guideline in one figure, for a single-beam antenna with calibration, drawn by
`python scripts/advise.py --chart docs/figures/guideline.png`:

![nodes needed against beamwidth](figures/guideline.png)

Read it from the antenna size on the top axis or the beamwidth on the bottom axis, up to the line of the error you
accept, across to the number of nodes. It covers 20 to 145 degrees. Narrower beams and antennas with sidelobes are
outside it: the study could not resolve them with up to 200 nodes.

`python scripts/advise.py --beamwidth 30` answers "how many nodes": it reads the sweep's curves, picks the two
reference antenna types that bracket the beamwidth, interpolates their error-against-nodes curves, and reports the
smallest node count below the target, calibrated and uncalibrated. `--aperture` in wavelengths, or `--size-cm` with
`--freq-ghz`, converts to beamwidth with the textbook 60 / aperture rule. Only the sidelobe-free types are used as
references, since a beamwidth says nothing about sidelobes; for narrow beams the array's result is printed
separately. It also names the method that needs the fewest nodes, and states that the advice holds for evenly
spread nodes. For a 30-degree beam at 1 dB: about 30 nodes with RBF, not reachable
uncalibrated. For a 20-degree beam: about 50. For a 13-degree array: not reachable up to 200 nodes, as the study found. Rerunning the sweep on the
real slot table updates the advice.


## Where to put the nodes: evenly, or around the beam?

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

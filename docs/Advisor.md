# Advisor: how many nodes the dome needs

## Repository layout

Main's folder names: `backend/` the library, `scripts/` everything you run, `config/` the slot tables, `data/` real
measurements, `tests/`, `docs/`. Inside `backend/` the interpolation methods are one file each in
`backend/interpolation/`; `fake.py` became `synthetic.py` plus `detector.py`, and `reconstruct.py` became `metrics.py`.
Every folder has a README.

## Methods

Stripy cubic removed. Two new methods: the Slepian fit (the harmonic fit in the
basis of a hemisphere) and Lobe+RBF (a fitted cos^n lobe plus RBF on the residual). Slepian equals the harmonic fit
at 36 nodes; Lobe+RBF is exact on lobe-shaped antennas by construction and equal to RBF on everything else.

## The sampling study

`scripts/sweep_nodes.py`: six antenna types (dipole doughnut, microstrip patch, horn-like cos^20 of 30 degrees,
narrow horn-like cos^45 of 20 degrees, 8x8 array with sidelobes, 8x2 fan beam), nodes from 10 to 200 spread evenly to 75 degrees, every node with a 2 dB gain error
and 0.5 dB per channel, with and without relative calibration, four candidate methods, six beam directions, two
draws. Figures `docs/figures/nodes_<type>.png`, every curve in `docs/figures/nodes_sweep.csv`.

Nodes needed for the main lobe (truth within 20 dB of its peak) to be right to 1 dB RMS, calibrated:

| type | Old cubic | RBF | Slepian | Lobe+RBF |
|---|---|---|---|---|
| dipole | - | 10 | 120 | 20 |
| patch | 120 | 20 | 80 | 30 |
| horn | 40 | 30 | 80 | 10 |
| narrow horn (20 deg) | 80 | 60 | 200 | 40 |
| array (13 deg, sidelobes) | - | - | - | - |
| fan (13 x 50 deg) | - | - | - | - |

What it says: smooth antennas need few nodes, 20 to 30 with RBF; the old cubic needs several times more; the Slepian
fit needs more nodes than RBF everywhere; Lobe+RBF wins only where the antenna is a lobe. Arrays with sidelobes are
not resolved by any method at any count up to 200: the main lobe stays 3 to 4 dB off because the sidelobe structure
falls between nodes, although the beam direction is found within 2 degrees from about 120 nodes. Calibration is
worth about 1 dB on every smooth antenna: uncalibrated, no method gets below 1.1 dB regardless of node count.

Caveats: the dipole's "peak direction" is meaningless (a ring maximum); both horns are cos^n patterns, which is
Lobe+RBF's own model, so its numbers there are a best case; the slot grid is synthetic, the real one from subgroup 1
goes in `config/` and the sweep reruns on it.

## Variants tested: smoothing, fitting domain, horizon ring

`python scripts/sweep_nodes.py --set variants` runs the same study for options on the methods, chosen from
`literature_improvements.md`. Figures `docs/figures/variants_<type>.png`, curves in `variants_sweep.csv`. Nodes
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
- Interpolating each polarisation separately was not built: nodes do not share an orientation, so one channel is
  not the same field component from node to node.

## The advisor

The guideline in one figure, for a single-beam antenna with calibration, drawn by
`python scripts/advise.py --chart docs/figures/guideline.png`:

![nodes needed against beamwidth](figures/guideline.png)

Read it from the antenna size on the top axis or the beamwidth on the bottom axis, up to the line of the error you
accept, across to the number of nodes. It covers 20 to 145 degrees. Narrower beams and antennas with sidelobes are
outside it: the study could not resolve them with up to 200 nodes.

`python scripts/advise.py --beamwidth 30 --error 1` answers "how many nodes": it reads the sweep's curves, picks the two
reference antenna types that bracket the beamwidth, interpolates their error-against-nodes curves, and reports the
smallest node count below the target, calibrated and uncalibrated. `--aperture` in wavelengths, or `--size-cm` with
`--freq-ghz`, converts to beamwidth with the textbook 60 / aperture rule. Only the sidelobe-free types are used as
references, since a beamwidth says nothing about sidelobes; for narrow beams the array's result is printed
separately. It also names the method that needs the fewest nodes, and states that the advice holds for evenly
spread nodes. For a 30-degree beam at 1 dB: about 30 nodes with RBF, not reachable
uncalibrated. For a 20-degree beam: about 50. For a 13-degree array: not reachable up to 200 nodes, as the study found. Rerunning the sweep on the
real slot table updates the advice.

## Changed compared to the previous version on main

| Where | What |
|---|---|
| `backend/interpolation/` | new folder: `cubic_old`, `rbf`, `sh_fit`, `slepian`, `lobe_rbf`, `_common`; Stripy removed |
| `backend/synthetic.py` | `dipole_db`, `patch_db`, `array_db`, `_local_angles`, `ANTENNAS`, `draw_node_errors`; `synthetic_frame` takes `channel_offsets` and `pol_split`; the slot layouts from `layouts.py` |
| `backend/detector.py` | `dbm_to_counts`, `counts_to_dbm`, `total_power_db` and the placeholder constants, out of the old `fake.py` |
| `backend/metrics.py` | the old `reconstruct.py` without the methods; `rms_error_db` takes `above_db` for the main lobe |
| `scripts/sweep_nodes.py` | new: the sampling study |
| `scripts/advise.py` | new: the advisor |
| `tests/` | `test_synthetic.py` replaces `test_fake.py` and `test_layouts.py`; tests for every new function and the sweep |

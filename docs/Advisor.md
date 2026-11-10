# Advisor: how many nodes the dome needs

## Repository layout

`backend/` is now `dome/`, with the interpolation methods one file each in `dome/interpolation/`. `scripts/` split into
`hub/` (what runs on the hub) and `experiments/` (the analysis scripts). `config/` is `slot_tables/`, `data/` is
`measurements/`, `fake.py` became `synthetic.py` plus `detector.py`, `reconstruct.py` became `metrics.py`. Every
folder has a README. Every file carries its own description as its last commit message.

## Methods

Linear added as the naive baseline. Stripy cubic removed. Two new methods: the Slepian fit (the harmonic fit in the
basis of a hemisphere) and Lobe+RBF (a fitted cos^n lobe plus RBF on the residual). Slepian equals the harmonic fit
at 36 nodes; Lobe+RBF is exact on lobe-shaped antennas by construction and equal to RBF on everything else.

## The sampling study

`experiments/sweep_nodes.py`: five antenna types (dipole doughnut, microstrip patch, horn-like cos^20, 8x8 array
with sidelobes, 8x2 fan beam), nodes from 10 to 200 spread evenly to 75 degrees, every node with a 2 dB gain error
and 0.5 dB per channel, with and without relative calibration, four candidate methods, six beam directions, two
draws. Figures `docs/figures/nodes_<type>.png`, every curve in `docs/figures/nodes_sweep.csv`.

Nodes needed for the main lobe (truth within 20 dB of its peak) to be right to 1 dB RMS, calibrated:

| type | Old cubic | RBF | Slepian | Lobe+RBF |
|---|---|---|---|---|
| dipole | - | 10 | 120 | 20 |
| patch | 120 | 20 | 80 | 30 |
| horn | 40 | 30 | 80 | 10 |
| array (13 deg, sidelobes) | - | - | - | - |
| fan (13 x 50 deg) | - | - | - | - |

What it says: smooth antennas need few nodes, 20 to 30 with RBF; the old cubic needs several times more; the Slepian
fit needs more nodes than RBF everywhere; Lobe+RBF wins only where the antenna is a lobe. Arrays with sidelobes are
not resolved by any method at any count up to 200: the main lobe stays 3 to 4 dB off because the sidelobe structure
falls between nodes, although the beam direction is found within 2 degrees from about 120 nodes. Calibration is
worth about 1 dB on every smooth antenna: uncalibrated, no method gets below 1.1 dB regardless of node count.

Caveats: the dipole's "peak direction" is meaningless (a ring maximum); the horn is a cos^20 pattern, which is
Lobe+RBF's own model, so its numbers there are a best case; the slot grid is synthetic, the real one from subgroup 1
goes in `slot_tables/` and the sweep reruns on it.

## The advisor

`python hub/advise.py --beamwidth 30 --error 1` answers "how many nodes": it reads the sweep's curves, picks the two
reference antenna types that bracket the beamwidth, interpolates their error-against-nodes curves, and reports the
smallest node count below the target, calibrated and uncalibrated. `--aperture` in wavelengths converts to beamwidth
with the textbook 60 / aperture rule. For a 30-degree beam at 1 dB: about 30 nodes with RBF, not reachable
uncalibrated. For a 13-degree array: not reachable up to 200 nodes, as the study found. Rerunning the sweep on the
real slot table updates the advice.

## Changed compared to the previous version on main

| Where | What |
|---|---|
| `dome/interpolation/` | new folder: `linear`, `cubic_old`, `rbf`, `sh_fit`, `slepian`, `lobe_rbf`, `_common`; Stripy removed |
| `dome/synthetic.py` | `dipole_db`, `patch_db`, `array_db`, `_local_angles`, `ANTENNAS`, `draw_node_errors`; `synthetic_frame` takes `channel_offsets` and `pol_split`; the slot layouts from `layouts.py` |
| `dome/detector.py` | `dbm_to_counts`, `counts_to_dbm`, `total_power_db` and the placeholder constants, out of the old `fake.py` |
| `dome/metrics.py` | the old `reconstruct.py` without the methods; `rms_error_db` takes `above_db` for the main lobe |
| `experiments/sweep_nodes.py` | new: the sampling study |
| `hub/advise.py` | new: the advisor |
| `tests/` | `test_synthetic.py` replaces `test_fake.py` and `test_layouts.py`; tests for every new function and the sweep |

# Note on 11 November 2026: what changed after Monday's meeting

The meeting of Monday 9 November changed what our subgroup delivers. This note says what was asked, what was built
in answer, and where to find it. Everything is on the local branch `green-light`; main is unchanged.

## What the supervisors asked

- **Calibration stays simple.** One correction per node, relative between nodes, measured with the nodes in place.
  The 0.5 to 0.6 dB difference between the two channels of a node is accepted.
- **Real data is not the point.** The processing must work for different kinds of antenna, so it is tested on
  synthetic antennas whose true pattern is known: sample the pattern at the nodes in two polarisations, give every
  node a random error, reconstruct, compare with the truth.
- **The deliverable is a guideline.** For an antenna of a given size, how many evenly spread nodes are needed to keep
  the interpolation error below X dB.
- **A user interface for that guideline would be nice.** Antenna aperture and X in, number of nodes out.

## What was built

| Asked | Built | Where |
|---|---|---|
| different kinds of antenna | six synthetic antennas: dipole, patch, horn, narrow horn, array with sidelobes, fan beam | `backend/synthetic.py` |
| random error per node, two polarisations | 2 dB per node and 0.5 dB per channel, removed or not by the calibration | `backend/synthetic.py`, `backend/calibration.py` |
| how many nodes | the sampling study: error against number of nodes, per antenna, per method, with and without calibration | `scripts/sweep_nodes.py`, figures `docs/figures/nodes_*.png` |
| the guideline | one chart, nodes needed against antenna size for 0.5, 1 and 2 dB | `docs/figures/guideline.png` |
| the user interface | a page in the browser: size, frequency and X in, nodes out, with the chart; also as a command | `scripts/advise_page.py`, `scripts/advise.py`, `backend/advisor.py` |

## What changed in the interpolation

- The methods now live one file each in `backend/interpolation/`: the old dome's cubic as the baseline, RBF as the
  default, the spherical-harmonic fit, and two new ones, the Slepian fit and Lobe+RBF.
- Removed: the Stripy cubic and the linear method. Neither was a candidate.
- A literature check of four possible improvements (`literature_improvements.md`), three of them tested: smoothing
  matched to the node error, fitting linear power, fitting amplitude. None needs fewer nodes than plain RBF, so the
  default is unchanged. The fourth, interpolating each polarisation separately, was rejected: nodes do not share an
  orientation.

## Taken from the paper on the previous dome

The advisor now also gives the expected error of the beam direction and the beamwidth, warns when the antenna is too
large for the dome's far field (5.3 cm at 28 GHz and 53 cm), and answers the reverse question: what can a given
number of nodes measure. With the previous dome's 41 nodes: single beams down to about 24 degrees, an antenna of
about 2.7 cm at 28 GHz. Details in `Advisor.md`.

## The result in four lines

- RBF with calibration needs about 10, 20, 30 and 60 nodes for a dipole, a patch, a 30 degree horn and a 20 degree
  horn, for 1 dB error in the main lobe. The old cubic needs several times more.
- Without calibration no method gets below about 1 dB, whatever the number of nodes.
- Antennas with sidelobes are not resolved with up to 200 nodes.
- A 3 cm antenna at 28 GHz: about 50 nodes.

## Housekeeping

- The notes of 5 and 6 November are removed; `interpolation_choice.md` keeps the comparison of that week.
- `fake.py` became `synthetic.py` plus `detector.py`, and `reconstruct.py` became `metrics.py`. Folder names are
  main's: `backend/`, `scripts/`, `config/`, `data/`.
- Also on the branch: export of a session as CSV or MATLAB file, node positions taken from the node's reply when it
  sends them, and a live status page.
- New reader? Start with `guide.md`.

## Open

- Tytus: whether he wants the advisor page inside his own interface; the calculation is one call he can use.
- Subgroup 1: the real slot table, to rerun the study on it.
- Subgroup 2: the measured detector curve and the real node error, both placeholders now.

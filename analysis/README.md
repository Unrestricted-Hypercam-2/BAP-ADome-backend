# Analysis: how many nodes does an antenna need?

One run, from the choices to the figures. Everything here comes from the files in this folder and from the tested
code in `backend/`. Older figures and notes in `docs/` are kept as a record and are not used here.

| Step | File | What it does |
|---|---|---|
| 1 | `step1_choices.md` | every choice the run rests on, with where it comes from |
| 2 | `step2_points.py` | the directions in which the true patterns are needed |
| 3 | `step3_true_patterns.m` | the true patterns, by MATLAB's Phased Array System Toolbox |
| | `measures.py` | RMSE, beamwidth and sidelobe level (tested in `tests/test_analysis.py`) |
| 4 | `step4_run.py` | the run: 39 200 cases, one row each in `data/cases.csv` |
| 5 | `step5_figures.py` | the table and the four figures in `figures/` |
| | `layouts.py` | three ways of placing nodes freely: Fibonacci, spiral, igloo |
| 6 | `step6_schemes.py` | the slots of the panels against those three, and a denser dome |
| 3b, 7 | `step3b_other_antennas.m`, `step7_antennas.py` | four other antennas, to check that the beamwidth decides |
| 3c, 8 | `step3c_near_field.m`, `step8_near_field.py` | what the nodes read at 77 cm against the far-field pattern |
| 9 | `step9_interpolation_check.py`, `step9_matlab_interpolation.m` | our interpolation against MATLAB's own |
| 10 | `step10_rule.py` | the table as a rule: node spacing against beamwidth |
| 11 | `step11_refinements.py` | two refinements tried: smoothing, and leave one out |
| 12 | `step12_error_budget.py` | the sampling alone, and what the nodes' errors add |
| 13 | `step13_methods.py` | three interpolation methods on the same readings |
| 16 | `step16_cuts.py` | beamwidth, first sidelobes and first null read again from the kept cuts of every case |
| 17 | `step17_bands.py` | every error against the number of nodes: mean, and the spread over beam directions and turns |
| 18 | `step18_rule.py` | the rule on the final layout: node spacing over beamwidth per measure |
| 19 | `step19_comparisons.py` | methods, placements, previous dome, beam directions, coverage and other antennas in one table |
| | `thesis_figures.py` | the figures of the thesis, from the tables of steps 17 and 19 |
| | `fig_cut.py` | figure: how the beamwidth and the sidelobe level are read from a cut |
| | `fig_uv.m`, `fig_pattern_3d.m` | two figures drawn by MATLAB: the uv plane, and the 3D patterns |
| | `advisor.py`, `advisor_page.py` | the advisor: reads the table, one page |
| | `literature_targets.md` | what others use as "accurate" |

To run it again from the repo root:

```
python -m analysis.step2_points
matlab -batch "run('analysis/step3_true_patterns.m')"
python -m analysis.step4_run          # about 20 minutes
python -m analysis.step5_figures
python -m analysis.step4_run --schemes fibonacci spiral igloo --nodes 100 200 300 500 747 --out analysis/data/cases_schemes.csv
python -m analysis.step4_run --schemes fibonacci --sizes 8 10 12 --nodes 1000 1500 2000 3000 --draws 10 --out analysis/data/cases_denser.csv
python -m analysis.step6_schemes
matlab -batch "run('analysis/step3b_other_antennas.m')"
python -m analysis.step4_run --sizes rect4x8 taylor8x8 horn patch --out analysis/data/cases_antennas.csv
python -m analysis.step7_antennas
matlab -batch "run('analysis/step3c_near_field.m')"
python -m analysis.step8_near_field
python -m analysis.step9_interpolation_check export
matlab -batch "run('analysis/step9_matlab_interpolation.m')"
python -m analysis.step9_interpolation_check
python -m analysis.step10_rule
python -m analysis.step4_run --sizes 4 6 8 --errors none noise channel double uncorrected --draws 10 --out analysis/data/cases_errors.csv
python -m analysis.step12_error_budget
python -m analysis.step4_run --schemes old newtop new --nodes 36 --sizes 3 4 5 6 --out analysis/data/cases_old_new.csv
python -m analysis.step13_methods
python -m analysis.fig_cut
python -m analysis.advisor_page        # the advisor, on http://localhost:8050
```

What comes from MATLAB and what from Python: everything about what an antenna is like comes from MATLAB (the true
patterns, the reference antenna, the response at 77 cm), and the two measures read from a pattern are checked against
MATLAB's `beamwidth()` and `sidelobelevel()`. What the dome's own software does with the readings is Python, and is the
same code the backend runs.

## The final layout (runs of 7 and 8 Dec 2026)

Subgroup 1's final design has 1107 slots (15 hexagonal panels with 61, 6 pentagonal with 32; radius 78.2 to 78.8 cm;
lowest slot 117.7° from the top). 802 lie above the antenna's plane and 392 within 60° of the top. Everything in this
section is on that layout; **the sections after it are the earlier layout with 747 slots and are kept as the record.**

What changed in the run, each with its reason:

- **Coverage angle.** Nodes go only in slots within a coverage angle of the top, 90° unless said otherwise (subgroup 1
  does not plan nodes below the antenna's plane), and a pattern is scored only there. 60° is run as a comparison.
- **16 turns of the antenna**, 0° to 33.75° in steps of 2.25°. The dome repeats every 72° about the vertical and has
  a mirror plane, so only turns between 0° and 36° differ. Each turn is its own simulated measurement; the patterns
  are not averaged, only their errors are summarised.
- **9 beam directions**: the seven of before and (5°, 0°), (10°, 0°), because a beam exactly at the top does not move
  over the slots when the antenna is turned.
- **12 numbers of nodes**, 36 to 802, about a factor 1.3 apart, so that a curve against the number of nodes can be drawn.
- **16 antennas**: the square arrays 3x3 to 12x12 and the six others of step 3b. 8 draws per case: 221 184 cases.
- **The cuts of every case are kept** (`data/cuts`, 1.3 GB, not in git), so a measure can be changed without a new run.
- **First sidelobe instead of highest sidelobe.** The sidelobes are found by a peak search (1 dB prominence, equal to
  MATLAB's `sidelobelevel` on the true patterns). The first sidelobe on either side of the true beam is compared with
  the reconstructed lobe nearest to its place; none within half a beamwidth counts as "not resolved" and is reported
  as a share. The older figure took the highest level in the true lobe's window, which in a poor reconstruction is
  the skirt of the main lobe.
- **Mean and spread.** Per antenna and number of nodes: the mean over all cases, and the 10 % and 90 % points over
  the 144 cells (one beam direction in one turn, each its mean over the draws).
- **Radiated power** within the coverage (signed, dB) and an RMSE without dividing each pattern by its own peak.

To run it again (about 4.5 hours on 8 cores; `data/run_chain.sh`, `run_chain2.sh` and `run_chain3.sh` are the exact calls):

```
python -m analysis.step2_points
matlab -batch "run('analysis/step3_true_patterns.m')"; matlab -batch "run('analysis/step3b_other_antennas.m')"
python -m analysis.step4_run --cuts analysis/data/cuts --turns even --out analysis/data/cases_w90_even.csv --sizes 3 4 5 6 7 8 9 10 11 12 rect4x8 taylor8x8 taylor8x8_20 taylor8x8_30 horn patch
python -m analysis.step4_run ... --turns odd --out analysis/data/cases_w90_odd.csv
python -m analysis.step4_run ... --errors none / --errors noise channel floor35 / --within 60 / --within 180   # see run_chain.sh
python -m analysis.step16_cuts && python -m analysis.step17_bands && python -m analysis.step18_rule
python -m analysis.step13_methods                      # the three methods
python -m analysis.step19_comparisons && python -m analysis.thesis_figures
```

### Result

Mean error with the assumed node errors, nodes within 90° (`figures/table_bands.csv`; in brackets the 10 % to 90 % points):

| Antenna | Nodes | Beamwidth error | First sidelobe error | First sidelobes not resolved |
|---|---|---|---|---|
| 4x4 | 100 | 6.2 % (4.1 to 9.0) | 1.6 dB | 15 % |
| 6x6 | 200 | 6.4 % (3.6 to 11.5) | 1.6 dB | 17 % |
| 8x8 | 400 | 8.4 % (3.9 to 14.5) | 1.5 dB | 29 % |
| 8x8 | 802 | 5.0 % (3.6 to 6.5) | 0.5 dB | 1 % |
| 10x10 | 802 | 5.2 % (3.3 to 8.0) | 1.9 dB | 19 % |
| 12x12 | 802 | 5.5 % (3.4 to 8.6) | 2.0 dB | 26 % |

- With every slot filled the beamwidth error is about 5 % and the peak error 0.25 to 0.3 dB for every array: the
  floor set by the node errors (the noise alone gives 4.2 %).
- Without node errors: 0.2 % (4x4), 1.4 % (8x8), 4.1 % (12x12) with 802 nodes. The first sidelobes of the 10x10
  and 12x12 are 1.7 and 1.8 dB off even then: the sampling limits them.
- The errors fall in steps. Farthest-first on the regular slots of a panel is even for some numbers of nodes and
  fills neighbouring slots first for others: the largest hole is 9.7° at 200 nodes, 9.0° at 300, 7.4° at 700 and
  5.7° at 802.
- A wide beam gets slightly worse with more nodes (3x3 peak 0.24 dB at 100, 0.35 dB at 802): the spline's smoothing
  is in effect off for the arrays (the misfit in dB is taken over all nodes and the low levels dominate it), so the
  noise of neighbouring nodes is not averaged.

### The rule (`figures/table_rule_final.md`, `figures/thesis/rule.pdf`)

Against node spacing / beamwidth the curves of all ten arrays fall together. Spacing sqrt(2 pi / N) over beamwidth at
which the target is met:

| Target | Mean error | Nine in ten cells |
|---|---|---|
| Beamwidth within 10 % | 0.71 (0.61 to 0.83) | 0.55 (0.46 to 0.62) |
| Peak level within 0.5 dB | 0.78 (0.72 to 0.86) | 0.65 (0.56 to 0.70) |
| Radiated power within 0.5 dB | 0.69 (0.63 to 0.78) | 0.58 (0.50 to 0.63) |
| First sidelobe within 1.5 dB | 0.55 (0.46 to 0.59); 10x10 and 12x12 not met with 802 | 0.43 (0.40 to 0.47); 3x3 to 8x8 only |

The values 0.75, 0.57 and 0.62 of the earlier layout are replaced by these. The sampling limit 0.56 is for an evenly
fed aperture, regular samples in u = sin(theta) and an ideal interpolation; the 0.55 of the first sidelobes is close
to it, no more than that.

### Coverage angle

For the beams steered up to 30°, scored within 60° of the top: 392 nodes within 60°, 802 within 90° and all 1107
give the same RMSE (12x12: 0.82, 0.83, 0.83 %), and 300 within 60° equal 600 within 90° (1.0 %). The density of the
nodes where the pattern is scored decides. Beamwidth and sidelobe errors are not compared across coverage angles,
since the part of a cut that is scored differs.

### Beam directions

At 400 nodes the narrow beams at and near the top are worse than the steered ones (8x8: 13 to 15 % against 4 to 7 %
in beamwidth). With all 802 slots the beamwidth error is 4.6 to 5.3 % in every direction, so this comes from which
slots are filled at 400, not from the steering.

### The slots of the panels against free placements (`figures/table_comparisons.csv`, kind placements)

As many nodes placed freely within 90° (Fibonacci, spiral, igloo), arrays 6x6, 8x8, 10x10, every second turn:

| Array, nodes | Measure | Slots | Fibonacci | Spiral | Igloo |
|---|---|---|---|---|---|
| 6x6, 200 | beamwidth | 6.3 % | 6.3 % | 6.8 % | 4.8 % |
| 6x6, 802 | beamwidth | 5.1 % | 5.0 % | 5.1 % | 5.2 % |
| 8x8, 400 | beamwidth | 8.3 % | 5.3 % | 5.9 % | 4.7 % |
| 8x8, 400 | first sidelobes not resolved | 30 % | 6 % | 7 % | 4 % |
| 8x8, 802 | beamwidth | 4.9 % | 4.6 % | 4.6 % | 5.5 % |
| 10x10, 802 | first sidelobe | 1.8 dB, 19 % not resolved | 0.8 dB, none | 0.8 dB, none | 0.7 dB, none |

- **The sentence of the earlier layout, "the panels are as good as a free placement", holds here only for the
  beamwidth and the peak level with every slot filled.** At 400 nodes, and for the first sidelobes of the 10x10 at
  802, a free placement is better.
- Why, checked on the slot table: inside a panel the slots are 4.8° apart, the nearest slots of two neighbouring
  panels 7.4° to 7.6°. The top panel is a pentagon whose outer slots are at 14.7°; the next slots are at 20.4°, so
  there is no slot between. The largest hole with all 802 slots is 5.7° (free placements 3.6° to 3.8°), and nine in
  ten of the worst directions lie between two panels. At 300 to 400 nodes farthest-first has started filling
  neighbouring slots while holes of 8° to 9° remain.
- The difference sits mostly in the three beams at and near the top, whose place on the slots does not change when
  the antenna is turned.

### The previous dome against the new one, 36 nodes

Beams up to 30° only, since the previous dome's positions reach 64°. Beamwidth error:

| Array | Previous dome | New, 36 slots in the same reach | New, 36 slots within 90° | New, 200 within 90° |
|---|---|---|---|---|
| 3x3 | 3.8 % | 4.2 % | 8.2 % | 4.9 % |
| 4x4 | 9.3 % | 10.6 % | 15.9 % | 4.6 % |
| 5x5 | 13.7 % | 16.8 % | 18.9 % | 4.5 % |
| 6x6 | 22.6 % | 21.5 % | 20.3 % | 6.4 % |

About the same within the same reach, the previous positions slightly ahead (31 of its 36 lie within 60°, 26 of the
new selection), within the spread over the turns. Sidelobe figures at 36 nodes mean nothing (most are not resolved).

### Node errors doubled, and the distance to the nodes

- All three node errors doubled (4, 1 and 0.6 dB), 802 nodes: beamwidth error 10.9 % (4x4), 10.0 % (6x6), 8.9 % (8x8);
  peak 0.74, 0.56, 0.48 dB. At the target whatever the number of nodes.
- At 78.5 cm (`figures/table_near_field.md`): the far field starts beyond the nodes from the 9x9 (87 cm) up; the
  beamwidth changes by at most 0.4 %, the sidelobe level by 0.27 dB, the first null of the 12x12 fills to -22 dB.

### Three interpolation methods on the same readings (`step13_methods.py`, kind methods)

RBF, the previous dome's cubic interpolation on triangles, and a fit of spherical harmonics twice: degree 12 at most
with a ring of low readings at 90° (the best setting of the earlier study), and with as many shapes as nodes,
(L + 1)^2 <= n, without the ring (L = 27 at 802 nodes). Nodes within 90°, every second turn, 2 draws.

| Array, nodes | Measure | RBF | Cubic | Harmonics, L <= 12 | Harmonics, as many shapes as nodes |
|---|---|---|---|---|---|
| 4x4, 802 | beamwidth | 5.3 % | 6.2 % | 10.0 % | 5.5 % |
| 6x6, 802 | beamwidth | 5.3 % | 9.5 % | 18.4 % | 7.5 % |
| 8x8, 802 | beamwidth | 4.8 % | 9.7 % | 9.1 % | 10.6 % |
| 8x8, 802 | first sidelobe (not resolved) | 0.5 dB (2 %) | 1.5 dB (1 %) | 2.1 dB (96 %) | 1.0 dB (0 %) |
| 8x8, 200 | beamwidth | 11.8 % | 28.8 % | 11.3 % | 11.1 % |
| 8x8, 200 | peak | 0.42 dB | 2.85 dB | 1.66 dB | 1.27 dB |
| 4x4, 802 | peak | 0.30 dB | 0.42 dB | 0.36 dB | 0.19 dB |

- RBF has the smallest beamwidth and first sidelobe error in every case with 802 nodes.
- Spherical harmonics can be used on these readings (power only, irregular places, half a sphere). With degree 12 the
  sidelobes of the 6x6 and 8x8 are not resolved; with the high degree they are, and the fit averages node errors (the
  4x4's peak is better than RBF's). But the result changes with the degree and the penalty, which would have to
  follow the antenna and the number of nodes. Only these two settings were run.
- **Both harmonic settings fit the root of the amplitude, which is not band-limited; the power is.** A fit of the power
  (L = 27, penalty 0.001) on twelve cases of the 8x8 with 802 nodes gave 2.1 % beamwidth error and 0.11 dB peak error
  against 4.4 % and 0.17 dB for the RBF, the first sidelobes alike (0.45 against 0.40 dB). So the table does not show
  that the RBF is the more accurate method; a power fit is not yet run over the whole set.
- The cubic column is the previous dome's processing (in dB, with a ring at -46 dB), not cubic interpolation as such.
- One reconstruction from 802 nodes in 21 000 directions: cubic 0.02 s, RBF 0.5 s, harmonics of degree 27 0.4 s
  after 12 s for the basis in a new set of directions.

### Known and not changed

- The cuts go through the direction the beam is steered to, not through the reconstructed peak.
- A node more than 20 dB down in the reference measurement takes the median offset (62 of 802 nodes at 90°).
- Polarisation is not modelled (total power, fixed 80/20 split over a node's two channels). No reflections.
- A detector floor 35 dB below the peak was run for the 4x4, 6x6 and 8x8 only; it also changes the smoothing, so its
  effect on the beamwidth cannot be read from it.
- The sidelobe target looks at the mean over the resolved first sidelobes only; the share not resolved is reported
  next to it (11x11 with 802 nodes: 1.3 dB, but 36 % not resolved).

## Result on the earlier layout with 747 slots (run of 6 Dec 2026)

Fewest nodes, spread evenly over the 747 slots, from which the mean error stays within the target:

| Antenna | Half-power beamwidth | Nodes for the beamwidth (10 %) | for the peak level (0.5 dB) | for the sidelobe level (1.5 dB) | for all three | for the beam direction (10 % of the beamwidth) |
|---|---|---|---|---|---|---|
| 3x3 | 34.9° | 60 | 60 | 100 | 100 | 60 |
| 4x4 | 25.8° | 100 | 100 | 100 | 100 | 60 |
| 5x5 | 20.5° | 200 | 200 | 200 | 200 | 100 |
| 6x6 | 17.0° | 200 | 200 | 200 | 200 | 200 |
| 7x7 | 14.6° | 300 | 200 | 747 | 747 | 200 |
| 8x8 | 12.7° | 400 | 300 | 747 | 747 | 200 |
| 10x10 | 10.2° | 747 | 300 | more than 747 | more than 747 | 300 |
| 12x12 | 8.5° | 747 | 747 | more than 747 | more than 747 | 500 |

The last column is the beam direction (the angle between the reconstructed and the true beam, as a share of the
beamwidth). It is reported next to the three targets and never asks for more nodes than the beamwidth does.

Each number is a mean over 7 beam directions, 4 turns of the antenna and 25 random draws. The targets are our own choice.
The figures show five of the eight arrays (4x4, 6x6, 8x8, 10x10, 12x12), to keep them readable.

## What the figures say

- `pattern.png`: the reconstruction follows the main beam and the first sidelobes; the error sits around the main beam.
- `nodes.png`: every error falls quickly up to about 200 to 300 nodes and slowly after that. A narrower beam needs more nodes.
- `nodes.png`, third panel: the sidelobe level is the measure that fails first. For 10x10 and 12x12 it stays above the
  target even with all 747 slots filled. The slots are 5.9° apart, which is too coarse for the sidelobes of these antennas.
- `steering.png`: the error does not grow with the steering angle up to 60°.
- `slots.png`: where the nodes go on the panels for 100 and for 300 nodes.

## The slots of the panels against free placements

Our way: among the 747 slots, always fill the one farthest from those already filled (farthest-first traversal,
Gonzalez 1985). Against it, the same number of nodes placed freely on a dome of the same shape: a Fibonacci lattice, a
spiral (Saff and Kuijlaars) and an igloo grid (rings at equal steps of theta, the step in phi divided by sin theta).

Fewest nodes for all three targets:

| Antenna | slots of the panels (ours) | Fibonacci | spiral | igloo |
|---|---|---|---|---|
| 4x4 | 100 | 100 | 100 | 100 |
| 6x6 | 200 | 500 | 500 | 200 |
| 8x8 | 747 | 747 | 747 | 747 |
| 10x10 | more than 747 | more than 747 | more than 747 | more than 747 |
| 12x12 | more than 747 | more than 747 | more than 747 | more than 747 |

- `schemes.png`: the four lines lie on top of each other within their scatter. The panels with the farthest-first
  choice are as good as a free placement; a different placement would not gain nodes.
- The 6x6 row differs only because its sidelobe error sits close to the 1.5 dB target between 200 and 500 nodes,
  so a small difference moves the number.

## The previous dome against the new dome

Asked by a supervisor: the same number of nodes and the same interpolation on both domes, to see what the different
node distributions do. The previous dome has 36 positions, reaching 64° from the top (`config/slots_old36.csv`).

| Antenna | Measure | previous dome, 36 positions | new dome, 36 slots within the same reach | new dome, 36 slots over the whole dome |
|---|---|---|---|---|
| 3x3 | width | 5.26 % | 5.77 % | 13.73 % |
| 3x3 | sidelobe | 1.78 dB | 1.68 dB | 2.55 dB |
| 3x3 | peak | 0.28 dB | 0.27 dB | 0.46 dB |
| 3x3 | rmse | 3.57 % | 3.63 % | 5.55 % |
| 4x4 | width | 8.80 % | 11.33 % | 18.75 % |
| 4x4 | sidelobe | 2.07 dB | 2.53 dB | 4.57 dB |
| 4x4 | peak | 0.33 dB | 0.34 dB | 1.45 dB |
| 4x4 | rmse | 3.58 % | 3.70 % | 6.34 % |
| 5x5 | width | 16.97 % | 16.77 % | 20.68 % |
| 5x5 | sidelobe | 3.44 dB | 3.27 dB | 7.52 dB |
| 5x5 | peak | 0.95 dB | 0.73 dB | 2.70 dB |
| 5x5 | rmse | 4.68 % | 5.02 % | 7.03 % |
| 6x6 | width | 22.84 % | 25.60 % | 29.95 % |
| 6x6 | sidelobe | 5.66 dB | 5.88 dB | 10.39 dB |
| 6x6 | peak | 1.71 dB | 1.47 dB | 4.01 dB |
| 6x6 | rmse | 5.87 % | 6.08 % | 7.88 % |

- Within the same reach the two domes give about the same errors.
- The same 36 nodes spread over the whole new dome, down to 117°, give larger errors: the nodes are further apart.
- So what matters is how close the nodes are, not which layout is used. This agrees with the spacing rule.

## A denser dome

For the antennas that 747 slots are too few for, the same run on a dome of the same shape with more nodes, placed as
a Fibonacci lattice (10 draws per case; from the run without smoothing, which for the arrays gives the same errors within 0.1):

| Antenna | Nodes needed | Distance between nodes |
|---|---|---|
| 8x8 | 747 | 6.3° |
| 10x10 | about 1000 | 5.5° |
| 12x12 | about 1500 | 4.5° |

The distance is the side of a square with one node's share of the dome. These numbers are for an ideal, even
placement, so they are on the low side for real panels. The sampling rule for a full reconstruction (Musters eq.
2.23 with the factor two for power-only data) asks for far more, 2.0° to 2.9°; our targets are less strict than that.

## Other antennas: does the beamwidth decide?

| Antenna | Half-power beamwidth | Sidelobe level | Nodes for the beamwidth | for the peak level | for the sidelobe level | for all |
|---|---|---|---|---|---|---|
| 4x8 array | 12.7° x 25.8° | -12.9 dB | 200 | 200 | 747 | 747 |
| 8x8 array, tapered to -20 dB | 14.0° x 14.0° | -19.9 dB | 200 | 200 | more than 747 | more than 747 |
| 8x8 array, tapered to -25 dB | 15.1° x 15.1° | -24.8 dB | 200 | 200 | more than 747 | more than 747 |
| 8x8 array, tapered to -30 dB | 16.1° x 16.1° | -29.8 dB | 200 | 200 | more than 747 | more than 747 |
| horn | 28.2° x 31.0° | -11.1 dB | 60 | 100 | 60 | 100 |
| patch | 56.3° x 60.9° | none above -30 dB | 60 | 60 | not judged | 60 |

The tapers are Taylor tapers on the same 8x8 array.

- For the beamwidth and the peak level, yes: each antenna needs as many nodes as the square array of about the same
  beamwidth, or fewer. The 4x8 array needs fewer than the 8x8 because its beam is wide in the other plane.
- For the sidelobe level, no: it also depends on how low the sidelobes are. Sidelobe error with all 747 slots filled:

  | Sidelobe level of the 8x8 array | -13 dB (fed evenly) | -20 dB | -25 dB | -30 dB |
  |---|---|---|---|---|
  | Error of the measured sidelobe level | 1.0 dB | 1.8 dB | 2.7 dB | 1.6 dB |

  Every tapered array misses the 1.5 dB target, the evenly fed one meets it. Among the three tapers there is no
  steady trend (the -30 dB one comes out better than the -25 dB one), so the result is a statement and not a
  formula: with sidelobes at -20 dB or lower, expect the sidelobe level to be off by about 2 to 3 dB on this dome.
- The horn needs 100 nodes and not 60 because of its peak level: with only 60 nodes the smoothing of the spline (see below) takes 0.9 dB off the top of its beam.
- A sidelobe more than 30 dB below the peak is not judged; the first dome was designed for sidelobes down to 30 dB.

## The advisor

`python -m analysis.advisor_page` opens one page: antenna size and frequency in, number of nodes and the slots to fill
out. It reads `figures/table_means.csv` (the square arrays) and places the antenna's beamwidth between the two nearest
test antennas. The older advisor in `scripts/advise*.py` and `backend/advisor.py` reads the older study and is not used here.

## The rule behind the table

The number of nodes at which an error comes under its target, read between the tested numbers, turned into the
distance between neighbouring nodes (the side of one node's share of the dome) and divided by the beamwidth:

| Antenna | Beamwidth | Nodes for the beamwidth | Spacing | Spacing / beamwidth | Nodes for the sidelobe level | Spacing | Spacing / beamwidth |
|---|---|---|---|---|---|---|---|
| 3x3 | 34.9° | 60 or fewer |  |  | 62 | 21.9° | 0.63 |
| 4x4 | 25.8° | 90 | 18.2° | 0.71 | 82 | 19.2° | 0.74 |
| 5x5 | 20.5° | 118 | 15.9° | 0.78 | 194 | 12.4° | 0.60 |
| 6x6 | 17.0° | 169 | 13.3° | 0.78 | 178 | 13.0° | 0.76 |
| 7x7 | 14.6° | 231 | 11.4° | 0.78 | 594 | 7.1° | 0.49 |
| 8x8 | 12.7° | 381 | 8.9° | 0.70 | 522 | 7.6° | 0.59 |
| 10x10 | 10.2° | 585 | 7.2° | 0.70 | 893 | 5.8° | 0.57 |
| 12x12 | 8.5° | 659 | 6.7° | 0.79 | 1270 | 4.9° | 0.57 |

Mean spacing / beamwidth: 0.75 (spread 0.04) for the beamwidth, 0.62 (spread 0.09) for the sidelobe level; the sampling limit of a power pattern is 0.56.

- **Beamwidth:** the ratio is the same for every array, 0.75 with a spread of 0.04. So for the beamwidth to be right
  within 10 %, the nodes must be no further apart than about three quarters of the beamwidth.
- **Sidelobe level:** between 0.5 and 0.75. For the wider beams it is as easy as the beamwidth; for the narrower
  ones (7x7 and up) it settles between 0.5 and 0.6.
- **Against theory:** a power pattern of an antenna of length L holds no detail finer than wavelength / (2 L), and
  its beamwidth is 0.886 wavelength / L, so the sampling limit is a spacing of 0.56 beamwidths (a standard Fourier
  argument, our own working of it; textbook reference to add). The sidelobe level of the narrower beams needs about
  that. The beamwidth alone needs less: three samples across four beamwidths are enough.
- **For this dome:** with all slots filled the spacing is 6.3°. That gives the beamwidth for beams down to about
  6.3 / 0.75 = 8.4° (the 12x12 array), and the sidelobe level for beams down to about 6.3 / 0.56 = 11° (between the
  8x8 and the 10x10 array). `figures/rule.png` shows it.
- The spacing rule of the first dome's thesis (its eq. 2.23) is stated for a measurement close to the antenna with
  phase, and with the antenna's largest dimension in it; it asks for a spacing two to four times smaller than this.

## The sampling and the nodes, apart

Asked by a supervisor on 6 Dec: first the interpolation without any measurement error, then with errors of different
sizes, so that what the sampling limits is kept apart from what the nodes limit. For the arrays the dome can measure
(`step12_error_budget.py`, `figures/errors.png`; 10 draws per case, the column of the tables 25):

| Antenna | Nodes | Measure | no errors: the sampling alone | noise 0.3 dB | and 0.5 dB between a node's channels | and 2 dB between nodes (the tables) | all errors doubled |
|---|---|---|---|---|---|---|---|
| 4x4 | 200 | width | 2.59 % | 4.26 % | 4.78 % | 5.24 % | 8.76 % |
| 4x4 | 200 | sidelobe | 0.52 dB | 0.59 dB | 0.62 dB | 0.65 dB | 0.93 dB |
| 4x4 | 200 | peak | 0.05 dB | 0.21 dB | 0.24 dB | 0.25 dB | 0.49 dB |
| 4x4 | 400 | width | 1.14 % | 4.27 % | 5.16 % | 5.45 % | 10.50 % |
| 4x4 | 400 | sidelobe | 0.37 dB | 0.46 dB | 0.48 dB | 0.52 dB | 0.81 dB |
| 4x4 | 400 | peak | 0.01 dB | 0.21 dB | 0.25 dB | 0.26 dB | 0.59 dB |
| 4x4 | 747 | width | 0.30 % | 4.28 % | 5.17 % | 5.35 % | 11.92 % |
| 4x4 | 747 | sidelobe | 0.09 dB | 0.30 dB | 0.35 dB | 0.37 dB | 0.80 dB |
| 4x4 | 747 | peak | 0.01 dB | 0.24 dB | 0.28 dB | 0.29 dB | 0.77 dB |
| 6x6 | 200 | width | 6.80 % | 7.55 % | 7.58 % | 7.77 % | 9.71 % |
| 6x6 | 200 | sidelobe | 0.82 dB | 0.97 dB | 1.06 dB | 0.99 dB | 1.21 dB |
| 6x6 | 200 | peak | 0.18 dB | 0.29 dB | 0.31 dB | 0.32 dB | 0.54 dB |
| 6x6 | 400 | width | 3.13 % | 4.84 % | 5.37 % | 5.58 % | 9.01 % |
| 6x6 | 400 | sidelobe | 1.15 dB | 1.29 dB | 1.34 dB | 1.30 dB | 1.47 dB |
| 6x6 | 400 | peak | 0.05 dB | 0.22 dB | 0.26 dB | 0.27 dB | 0.52 dB |
| 6x6 | 747 | width | 0.92 % | 4.28 % | 5.02 % | 5.31 % | 10.55 % |
| 6x6 | 747 | sidelobe | 0.33 dB | 0.40 dB | 0.42 dB | 0.46 dB | 0.73 dB |
| 6x6 | 747 | peak | 0.01 dB | 0.22 dB | 0.26 dB | 0.26 dB | 0.59 dB |
| 8x8 | 200 | width | 12.81 % | 12.91 % | 12.58 % | 13.10 % | 13.52 % |
| 8x8 | 200 | sidelobe | 1.63 dB | 1.67 dB | 1.69 dB | 1.69 dB | 1.81 dB |
| 8x8 | 200 | peak | 0.38 dB | 0.50 dB | 0.56 dB | 0.55 dB | 0.70 dB |
| 8x8 | 400 | width | 8.56 % | 9.46 % | 9.76 % | 9.84 % | 11.96 % |
| 8x8 | 400 | sidelobe | 1.59 dB | 1.65 dB | 1.67 dB | 1.65 dB | 1.78 dB |
| 8x8 | 400 | peak | 0.12 dB | 0.26 dB | 0.30 dB | 0.30 dB | 0.53 dB |
| 8x8 | 747 | width | 2.14 % | 4.26 % | 4.96 % | 5.24 % | 9.44 % |
| 8x8 | 747 | sidelobe | 0.89 dB | 0.96 dB | 1.00 dB | 0.97 dB | 1.13 dB |
| 8x8 | 747 | peak | 0.04 dB | 0.21 dB | 0.26 dB | 0.27 dB | 0.53 dB |

Node spacing over beamwidth at which the target is met (none: met already at the fewest nodes tested; inf: not met with 747):

| Antenna | Measure | no errors: the sampling alone | noise 0.3 dB | and 0.5 dB between a node's channels | and 2 dB between nodes (the tables) | all errors doubled |
|---|---|---|---|---|---|---|
| 4x4 | width | 0.72 (86 nodes) | 0.71 (88 nodes) | 0.71 (88 nodes) | 0.71 (90 nodes) | inf |
| 4x4 | sidelobe | 0.76 (78 nodes) | 0.74 (82 nodes) | 0.74 (83 nodes) | 0.74 (82 nodes) | 0.71 (88 nodes) |
| 6x6 | width | 0.80 (160 nodes) | 0.79 (165 nodes) | 0.79 (165 nodes) | 0.78 (169 nodes) | inf |
| 6x6 | sidelobe | 0.77 (172 nodes) | 0.76 (177 nodes) | 0.76 (180 nodes) | 0.76 (178 nodes) | 0.52 (379 nodes) |
| 8x8 | width | 0.79 (298 nodes) | 0.74 (340 nodes) | 0.71 (367 nodes) | 0.70 (381 nodes) | 0.52 (680 nodes) |
| 8x8 | sidelobe | 0.61 (501 nodes) | 0.59 (521 nodes) | 0.59 (528 nodes) | 0.59 (522 nodes) | 0.57 (568 nodes) |

- **Without errors there is no floor.** The error keeps falling as nodes are added: with all 747 slots the beamwidth
  is right within 0.3 % (4x4), 0.9 % (6x6) and 2.1 % (8x8), and the peak within 0.05 dB.
- **How many nodes are needed is set by the sampling.** The spacing at which a target is met is almost the same with
  and without node errors (for example 0.72 against 0.71 beamwidths for the 4x4). The rule above stands on its own.
- **How accurate the result can get is set by the nodes.** With the errors of the tables the beamwidth error stops near
  5 % and the peak error near 0.27 dB, however many nodes there are. Most of that comes from the 0.3 dB noise of one
  reading alone (4.3 %); the 0.5 dB between a node's channels adds about 0.8 %, the 2 dB between nodes about 0.2 %.
- **Why 0.3 dB already costs 4 %:** near its half-power points a beam falls by about 12 dB per beamwidth, so a level
  that is off by 0.3 dB moves that point by 0.3 / 12 = 2.5 % of the beamwidth, and the two sides add up to about
  3.5 % (our own estimate, for a beam shaped like a parabola in dB).
- **With all errors doubled the 10 % target for the beamwidth cannot be met** by the 4x4 and the 6x6 whatever the
  number of nodes: the floor is then 10 to 12 %. So the nodes' reading error has to stay near the assumed values.
- The sidelobe level depends little on the node errors; it is limited by the sampling.

## Two refinements that were tried

On 1344 cases (4x4, 8x8, 12x12 and the patch; 100 to 747 nodes; `step11_refinements.py`). In the table, "plain" is the
spline passing through every reading.

**Smoothing.** The spline may miss each reading by 0.5 dB, the error a node has left after its offset, where the plain
one passes through every reading.

| Antenna | Nodes | Beamwidth error, plain / smoothed | Sidelobe level error | Peak level error | RMSE |
|---|---|---|---|---|---|
| 4x4 | 100 | 8.71 / 8.61 % | 1.11 / 1.12 dB | 0.36 / 0.35 dB | 2.70 / 2.69 % |
| 4x4 | 200 | 4.86 / 4.82 % | 0.64 / 0.64 dB | 0.25 / 0.25 dB | 1.57 / 1.57 % |
| 4x4 | 400 | 6.07 / 6.06 % | 0.53 / 0.53 dB | 0.30 / 0.30 dB | 1.56 / 1.56 % |
| 4x4 | 747 | 5.13 / 5.13 % | 0.38 / 0.38 dB | 0.27 / 0.27 dB | 1.46 / 1.46 % |
| 8x8 | 100 | 24.47 / 24.74 % | 7.18 / 7.30 dB | 2.81 / 2.95 dB | 4.17 / 4.19 % |
| 8x8 | 200 | 13.41 / 13.36 % | 1.65 / 1.67 dB | 0.49 / 0.54 dB | 1.79 / 1.79 % |
| 8x8 | 400 | 10.25 / 10.20 % | 1.65 / 1.64 dB | 0.35 / 0.35 dB | 1.33 / 1.33 % |
| 8x8 | 747 | 5.14 / 5.09 % | 0.97 / 0.98 dB | 0.24 / 0.24 dB | 0.80 / 0.80 % |
| 12x12 | 100 | 53.85 / 55.33 % | 12.88 / 12.95 dB | 7.05 / 7.29 dB | 5.63 / 5.70 % |
| 12x12 | 200 | 19.74 / 20.27 % | 6.29 / 6.40 dB | 2.35 / 2.50 dB | 2.62 / 2.63 % |
| 12x12 | 400 | 14.73 / 14.67 % | 2.97 / 2.98 dB | 0.66 / 0.69 dB | 1.49 / 1.49 % |
| 12x12 | 747 | 8.51 / 8.41 % | 1.66 / 1.65 dB | 0.35 / 0.35 dB | 0.92 / 0.92 % |
| patch | 100 | 5.09 / 3.80 % | 6.28 / 7.86 dB | 0.24 / 0.18 dB | 2.83 / 2.12 % |
| patch | 200 | 6.00 / 4.22 % | 3.81 / 5.48 dB | 0.34 / 0.19 dB | 3.35 / 2.24 % |
| patch | 400 | 6.88 / 4.60 % | 2.51 / 3.71 dB | 0.45 / 0.23 dB | 3.81 / 2.41 % |
| patch | 747 | 6.80 / 3.93 % | 1.32 / 2.25 dB | 0.60 / 0.25 dB | 4.43 / 2.46 % |

- For the arrays it changes nothing: every error is the same within 0.1.
- For the patch, a wide beam, it helps: with 747 nodes the peak error falls from 0.60 to 0.25 dB and the RMSE from 4.4
  to 2.5 %. Without smoothing the patch gets worse as nodes are added, because the spline follows every node's error;
  with smoothing it does not. (The patch's sidelobes are below -30 dB and not judged.)
- Adopted: the backend's spline smooths by default (`NODE_ERROR_DB` in `backend/interpolation/rbf.py`), and every table
  above is from the run with smoothing, except the denser dome, which was not run again.
- What it changed in the tables: nothing in the column "for all three" of the square arrays. With too few nodes it
  costs a little (the peak of the 4x4 at 60 nodes and of the 5x5 at 100 nodes went from just under 0.5 dB to just
  over; the horn at 60 nodes from 0.46 to 0.90 dB), because a beam held by only a few nodes is flattened. With enough
  nodes it helps the wide beams: the patch no longer gets worse as nodes are added (0.60 to 0.27 dB at 747 nodes).
  The results without smoothing are kept in `data/before_smoothing`.

**Leave one out.** Each node's reading predicted from all the others: an error the dome can compute by itself during
a real measurement, without knowing the true pattern.

| Antenna | Nodes | Leave-one-out error | True RMSE |
|---|---|---|---|
| 4x4 | 100 | 6.14 % | 2.70 % |
| 4x4 | 200 | 2.53 % | 1.57 % |
| 4x4 | 400 | 1.78 % | 1.56 % |
| 4x4 | 747 | 1.58 % | 1.46 % |
| 8x8 | 100 | 9.96 % | 4.17 % |
| 8x8 | 200 | 5.85 % | 1.79 % |
| 8x8 | 400 | 2.55 % | 1.33 % |
| 8x8 | 747 | 1.33 % | 0.80 % |
| 12x12 | 100 | 10.48 % | 5.63 % |
| 12x12 | 200 | 6.79 % | 2.62 % |
| 12x12 | 400 | 3.96 % | 1.49 % |
| 12x12 | 747 | 2.08 % | 0.92 % |
| patch | 100 | 3.72 % | 2.83 % |
| patch | 200 | 3.48 % | 3.35 % |
| patch | 400 | 3.46 % | 3.81 % |
| patch | 747 | 3.33 % | 4.43 % |

Correlation between the two over all 1344 cases: 0.56; over the 16 means above: 0.71.

- For the arrays it falls with the number of nodes as the true error does, but it is one to three times larger.
- For the patch it stays near 3.4 % whatever the number of nodes.
- So it can tell a user that more nodes are helping, or that a measurement is poor, but it is not a measure of the
  accuracy reached.

## Why RBF: three methods on the same readings

Our RBF, the previous dome's cubic interpolation on triangles (MATLAB's `griddata`, method cubic) and a fit of
spherical harmonics, on the same node readings and with the same measures (`step13_methods.py`; 3 draws per case):

| Antenna | Nodes | Measure | RBF (ours) | Cubic on triangles (previous dome) | Spherical harmonics fit |
|---|---|---|---|---|---|
| 4x4 | 100 | width | 8.61 % | 30.15 % | 20.40 % |
| 4x4 | 100 | sidelobe | 1.12 dB | 2.46 dB | 1.46 dB |
| 4x4 | 100 | peak | 0.35 dB | 5.72 dB | 1.47 dB |
| 4x4 | 100 | rmse | 2.69 % | 8.60 % | 5.35 % |
| 4x4 | 200 | width | 4.82 % | 15.82 % | 13.53 % |
| 4x4 | 200 | sidelobe | 0.64 dB | 2.15 dB | 0.79 dB |
| 4x4 | 200 | peak | 0.25 dB | 2.00 dB | 0.63 dB |
| 4x4 | 200 | rmse | 1.57 % | 5.71 % | 3.06 % |
| 4x4 | 400 | width | 6.06 % | 13.00 % | 13.23 % |
| 4x4 | 400 | sidelobe | 0.53 dB | 1.77 dB | 0.95 dB |
| 4x4 | 400 | peak | 0.30 dB | 2.01 dB | 0.50 dB |
| 4x4 | 400 | rmse | 1.56 % | 5.34 % | 2.87 % |
| 4x4 | 747 | width | 5.13 % | 12.91 % | 11.48 % |
| 4x4 | 747 | sidelobe | 0.38 dB | 1.63 dB | 0.74 dB |
| 4x4 | 747 | peak | 0.27 dB | 1.57 dB | 0.55 dB |
| 4x4 | 747 | rmse | 1.46 % | 4.41 % | 2.66 % |
| 6x6 | 100 | width | 16.76 % | 29.20 % | 13.22 % |
| 6x6 | 100 | sidelobe | 4.01 dB | 3.35 dB | 3.85 dB |
| 6x6 | 100 | peak | 1.30 dB | 2.76 dB | 0.87 dB |
| 6x6 | 100 | rmse | 3.48 % | 5.46 % | 3.76 % |
| 6x6 | 200 | width | 7.82 % | 19.17 % | 14.84 % |
| 6x6 | 200 | sidelobe | 0.98 dB | 2.00 dB | 2.61 dB |
| 6x6 | 200 | peak | 0.31 dB | 1.95 dB | 0.74 dB |
| 6x6 | 200 | rmse | 1.57 % | 3.91 % | 2.47 % |
| 6x6 | 400 | width | 6.13 % | 13.09 % | 16.08 % |
| 6x6 | 400 | sidelobe | 1.34 dB | 1.62 dB | 3.48 dB |
| 6x6 | 400 | peak | 0.30 dB | 1.79 dB | 0.89 dB |
| 6x6 | 400 | rmse | 1.21 % | 3.66 % | 2.54 % |
| 6x6 | 747 | width | 5.06 % | 13.32 % | 15.27 % |
| 6x6 | 747 | sidelobe | 0.45 dB | 1.46 dB | 3.85 dB |
| 6x6 | 747 | peak | 0.23 dB | 1.34 dB | 0.88 dB |
| 6x6 | 747 | rmse | 0.97 % | 3.04 % | 2.40 % |
| 8x8 | 100 | width | 24.74 % | 24.31 % | 17.22 % |
| 8x8 | 100 | sidelobe | 7.30 dB | 4.24 dB | 6.40 dB |
| 8x8 | 100 | peak | 2.95 dB | 1.88 dB | 2.20 dB |
| 8x8 | 100 | rmse | 4.19 % | 4.45 % | 4.08 % |
| 8x8 | 200 | width | 13.36 % | 27.79 % | 8.81 % |
| 8x8 | 200 | sidelobe | 1.67 dB | 2.78 dB | 2.43 dB |
| 8x8 | 200 | peak | 0.54 dB | 2.35 dB | 1.22 dB |
| 8x8 | 200 | rmse | 1.79 % | 3.54 % | 2.00 % |
| 8x8 | 400 | width | 10.20 % | 20.68 % | 9.47 % |
| 8x8 | 400 | sidelobe | 1.64 dB | 2.86 dB | 2.54 dB |
| 8x8 | 400 | peak | 0.35 dB | 1.79 dB | 1.11 dB |
| 8x8 | 400 | rmse | 1.33 % | 2.95 % | 1.84 % |
| 8x8 | 747 | width | 5.09 % | 12.94 % | 7.43 % |
| 8x8 | 747 | sidelobe | 0.98 dB | 2.16 dB | 2.09 dB |
| 8x8 | 747 | peak | 0.24 dB | 1.19 dB | 0.92 dB |
| 8x8 | 747 | rmse | 0.80 % | 2.19 % | 1.49 % |

- The RBF has the smallest errors in almost every case.
- The cubic interpolation misses the beamwidth by 13 % and the peak by more than 1 dB even with all 747 slots filled.
- The harmonic fit is close to the RBF on the beamwidth of the 8x8 array (and better at 200 nodes), but its sidelobe
  level is off by 2 to 4 dB for the 6x6 and 8x8, and its degree and penalty have to be chosen.

## Is the dome far enough from the antenna?

The far field of an antenna starts at 2 D^2 / wavelength; the nodes sit at 77 cm. What the same arrays give at 77 cm
(MATLAB's `phased.SphericalWavefrontArrayResponse`) against their far-field patterns, mean over the beam directions:

| Antenna | Far field starts at | Dome radius | RMSE between the two patterns | Beamwidth differs by | Sidelobe level differs by | Level in the first nulls at 77 cm, beam at the top |
|---|---|---|---|---|---|---|
| 3x3 | 10 cm | far enough | 0.00 % | 0.0 % | 0.00 dB | -45 dB |
| 4x4 | 17 cm | far enough | 0.00 % | 0.0 % | 0.00 dB | -41 dB |
| 5x5 | 27 cm | far enough | 0.01 % | 0.0 % | 0.01 dB | -37 dB |
| 6x6 | 39 cm | far enough | 0.01 % | 0.0 % | 0.02 dB | -34 dB |
| 7x7 | 52 cm | far enough | 0.02 % | 0.1 % | 0.03 dB | -31 dB |
| 8x8 | 69 cm | far enough | 0.02 % | 0.1 % | 0.06 dB | -29 dB |
| 10x10 | 107 cm | too close | 0.04 % | 0.2 % | 0.14 dB | -25 dB |
| 12x12 | 154 cm | too close | 0.07 % | 0.4 % | 0.28 dB | -22 dB |

- The three measures that are judged hardly change, also for the two arrays that are too close: at most 0.4 % in
  beamwidth and 0.3 dB in sidelobe level. The tables above stand.
- The nulls do change: in the far field a null goes to zero, at 77 cm the 12x12's first null only goes down to -22 dB.
  One more reason not to judge the nulls.
- Checked twice: at 10 km MATLAB's response equals the far-field pattern (0.0000 dB), and a plain sum over the
  elements with their exact distances gives the same nulls (-29.2 and -22.0 dB against -29.1 and -21.9 dB).

## Is our interpolation right?

The same node readings interpolated by our RBF and by MATLAB's own functions for scattered data, each scored against
the true pattern (one random draw per case):

| Case | Interpolation | RMSE | Beamwidth error | Sidelobe level error | Peak level error | RMSE against our RBF |
|---|---|---|---|---|---|---|
| 4x4, 100 nodes, beam 0° from the top | our RBF (Python, on the sphere) | 1.51 % | 8.2 % | 0.03 dB | 0.06 dB |  |
| 4x4, 100 nodes, beam 0° from the top | MATLAB scatteredInterpolant, natural neighbour | 4.31 % | 37.1 % | 0.08 dB | 0.07 dB | 3.21 % |
| 4x4, 100 nodes, beam 0° from the top | MATLAB griddata, biharmonic spline (v4) | 1.58 % | 8.7 % | 0.04 dB | 0.06 dB | 0.11 % |
| 6x6, 200 nodes, beam 30° from the top | our RBF (Python, on the sphere) | 1.73 % | 9.0 % | 1.06 dB | 0.37 dB |  |
| 6x6, 200 nodes, beam 30° from the top | MATLAB scatteredInterpolant, natural neighbour | 1.95 % | 20.5 % | 3.51 dB | 2.12 dB | 2.51 % |
| 6x6, 200 nodes, beam 30° from the top | MATLAB griddata, biharmonic spline (v4) | 1.72 % | 9.0 % | 0.96 dB | 0.36 dB | 0.08 % |
| 6x6, 200 nodes, beam 45° from the top | our RBF (Python, on the sphere) | 0.96 % | 5.4 % | 0.10 dB | 0.59 dB |  |
| 6x6, 200 nodes, beam 45° from the top | MATLAB scatteredInterpolant, natural neighbour | 1.76 % | 2.7 % | 0.35 dB | 0.97 dB | 1.73 % |
| 6x6, 200 nodes, beam 45° from the top | MATLAB griddata, biharmonic spline (v4) | 0.95 % | 6.1 % | 0.09 dB | 0.60 dB | 0.13 % |
| 8x8, 400 nodes, beam 0° from the top | our RBF (Python, on the sphere) | 2.22 % | 27.8 % | 2.07 dB | 0.31 dB |  |
| 8x8, 400 nodes, beam 0° from the top | MATLAB scatteredInterpolant, natural neighbour | 3.04 % | 51.6 % | 1.06 dB | 0.29 dB | 1.06 % |
| 8x8, 400 nodes, beam 0° from the top | MATLAB griddata, biharmonic spline (v4) | 2.23 % | 27.9 % | 2.11 dB | 0.31 dB | 0.01 % |
| 8x8, 747 nodes, beam 45° from the top | our RBF (Python, on the sphere) | 0.80 % | 4.0 % | 0.33 dB | 0.19 dB |  |
| 8x8, 747 nodes, beam 45° from the top | MATLAB scatteredInterpolant, natural neighbour | 0.88 % | 6.2 % | 2.34 dB | 0.29 dB | 0.45 % |
| 8x8, 747 nodes, beam 45° from the top | MATLAB griddata, biharmonic spline (v4) | 0.76 % | 4.0 % | 0.37 dB | 0.18 dB | 0.06 % |
| 12x12, 747 nodes, beam 60° from the top | our RBF (Python, on the sphere) | 0.85 % | 4.1 % | 0.07 dB | 0.25 dB |  |
| 12x12, 747 nodes, beam 60° from the top | MATLAB scatteredInterpolant, natural neighbour | 0.90 % | 5.5 % | 3.04 dB | 0.28 dB | 0.53 % |
| 12x12, 747 nodes, beam 60° from the top | MATLAB griddata, biharmonic spline (v4) | 0.83 % | 3.9 % | 0.50 dB | 0.28 dB | 0.16 % |

- MATLAB's biharmonic spline (`griddata`, method v4) is the same kind of method as ours. The two agree within 0.2 %
  of the peak in every case and give the same errors, although one works on the sphere and the other on the dome
  laid flat. Two separate implementations giving the same answer is the check that ours has no mistake in it.
- MATLAB's natural-neighbour interpolation is another, simpler method. It is worse on the beamwidth and the sidelobe
  level in most cases, which supports the choice of a spline.
- The 8x8 with 400 nodes and the beam at the top has a beamwidth error of 28 % in both implementations. So this
  known weak case comes from where the slots are, not from a fault in the code.

## The uv plane

`figures/uv.png`: the 8x8 array's beam is 12.7° wide at the top and 17.5° wide when steered 45°, measured in degrees
along the steering plane; in u it is 0.222 and 0.217. In the uv plane steering only shifts the pattern. We measure in
degrees on a cut, as MATLAB's `beamwidth()` does, so the true beamwidth of a steered beam is the wider one.

## Known limits

- The error depends on how a beam falls on the slots: at one number of nodes the sidelobe error differs by several dB
  between beam directions. That is why each direction is run with four turns of the antenna, and why a mean is reported.
- A beam exactly at the top is measured worse than a steered one for 8x8 and 10x10 at 300 nodes (26 % beamwidth error).
- Simulation only: the node errors (2 dB, 0.5 dB, 0.3 dB) are our assumption until subgroup 2 has measured them.
- The reference antenna for the nodes' offsets is MATLAB's patch at the top. With our earlier formula for it the mean
  errors differed by at most 0.2 % and 0.2 dB and no number in the tables changed (kept in `data/before_matlab_reference`).

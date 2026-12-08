# Analysis: how many nodes does an antenna need?

How accurately the dome reconstructs a radiation pattern, as a function of the number of nodes, on the final layout
of the panels. Everything here comes from the files in this folder and from the tested code in `backend/`.

| Step | File | What it does |
|---|---|---|
| 2 | `step2_points.py` | the directions in which the true patterns are needed: slots, free placements, even directions, cuts |
| 3 | `step3_true_patterns.m` | the true patterns of the square arrays, by MATLAB's Phased Array System Toolbox |
| 3b | `step3b_other_antennas.m` | six more antennas, and the reference antenna for the nodes' offsets |
| 3c, 8 | `step3c_near_field.m`, `step8_near_field.py` | what the nodes read at the dome's radius against the far-field pattern |
| 4 | `step4_run.py` | the run: one row per simulated measurement, the reconstructed cuts kept |
| 9 | `step9_interpolation_check.py`, `step9_matlab_interpolation.m` | our interpolation against MATLAB's own |
| 13 | `step13_methods.py` | interpolation methods on the same readings |
| 16 | `step16_cuts.py` | beamwidth, first sidelobes and first null read from the kept cuts of every case |
| 17 | `step17_bands.py` | every error against the number of nodes: mean, and the spread over beam directions and turns |
| 18 | `step18_rule.py` | the rule: node spacing over beamwidth per measure |
| 19 | `step19_comparisons.py` | methods, placements, previous dome, beam directions, coverage and other antennas in one table |
| | `measures.py` | RMSE, beamwidth and sidelobes of a pattern (tested in `tests/test_analysis.py`) |
| | `layouts.py` | three ways of placing nodes freely (Fibonacci, spiral, igloo), and the largest hole of a set of nodes |
| | `thesis_figures.py` | the figures of the thesis, from the tables of steps 17 and 19 |
| | `fig_uv.m` | a figure drawn by MATLAB: the pattern on the uv plane |
| | `advisor.py`, `advisor_page.py` | the advisor: reads the table of step 17, one page (`python -m analysis.advisor_page`) |
| | `literature_targets.md` | what others use as "accurate" |

What comes from MATLAB and what from Python: everything about what an antenna is like comes from MATLAB (the true
patterns, the reference antenna, the response at the dome's radius), and the measures read from a pattern are checked
against MATLAB's `beamwidth()` and `sidelobelevel()`. What the dome's own software does with the readings is Python,
and is the same code the backend runs. The raw results (`analysis/data`, several GB) are not in git.

## The final layout (runs of 7 and 8 Dec 2026)

Subgroup 1's final design has 1107 slots (15 hexagonal panels with 61, 6 pentagonal with 32; radius 78.2 to 78.8 cm;
lowest slot 117.7° from the top). 802 lie above the antenna's plane and 392 within 60° of the top. Everything in this
section is on that layout.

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

## The earlier layout with 747 slots

The first design of the dome had 747 slots. The study on it (runs of 6 and 7 Dec 2026: the same questions, with four
and eight turns of the antenna, the highest sidelobe as the measure, and nodes down to 117°) is in the git history
of this folder up to the commit "README of the analysis: the harmonic fits were of the root of the amplitude". Its
numbers (spacing rule 0.75 and 0.57, "the panels are as good as a free placement") are replaced by those above.

## Is our interpolation right? (checked on the earlier layout with 747 slots; it tests the code, not the layout)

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

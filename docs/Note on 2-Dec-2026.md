# Note on 2 December 2026

What changed after the progress meeting of 30 November. The supervisors asked for a different way to calculate the
error, and for fewer figures with a clearer explanation. This note has only what is new; the full study is in
`Note on 28-Nov-2026.md`. Everything is simulation. Every command runs from the repo root.

## What was asked

| Feedback of 30 November | Where |
|---|---|
| RMSE in linear instead of dB | 1 |
| Let the power be the weight in the RMSE, instead of sin θ | 1 |
| Beamwidth error in dB | 1 |
| Say which measure fails in the "how many nodes" table | 2 |
| How are the figures per scan state made? Where is the randomness? | 3, 5 |
| The purpose of the coverage study is unclear | 4 |
| Useful figures only, each with an explanation | 2, 3, 4 |

Not done yet: positions as input for the advisor, the positions of the small demonstrator dome.

## The short answer

- **The new error, weighted by power, says the same as the antenna measures.** Every case that is measured
  accurately has 2.5 dB or less; every case that is not has 3 dB or more. The old RMSE did not do that.
- **Nothing we concluded before changes.** The number of nodes per antenna is the same.
- **The plain linear RMSE cannot be compared between antennas.** It needs the power weight or a normalisation.

## 1. How the error is calculated now

**Question.** One number for "how well is the pattern reconstructed", that does not depend on the nulls.

**The old number.** The RMS of the difference in dB over the dome, every direction counted the same (by area):

    RMSE = √( Σ w (P_rec − P_true)² / Σ w ),   w = sin θ,   P in dB

A 6 dB error in a null counts the same as a 6 dB error on the beam. Most of the dome is nulls and low sidelobes, so
that is what this number measures.

**The new number.** The same, with the true power as weight:

    RMSE_w = √( Σ w p (P_rec − P_true)² / Σ w p ),   p = true power, linear, 1 at the peak

An error counts by how much power is where it is made. At the peak the weight is 1, at −10 dB it is 0.1, in a null
at −40 dB it is 0.0001. No floor and no limit to the main lobe are needed any more.

Three choices, with the reason:

| Choice | Reason |
|---|---|
| The weight is power **times sin θ**, not power alone | sin θ is the area of a grid cell. Without it the top of the dome counts too often, because the grid points lie closer there |
| Each pattern is taken relative to its own peak | The error is about the shape. A level that is off as a whole is the peak power error, which has its own column |
| Beamwidth error in dB = 10 log10 of the ratio of the two beamwidths | The only way to put two angles in dB. 10 % is 0.41 dB. This is our reading of the feedback, to be confirmed |

Also stored: the linear RMSE (difference of the two patterns in linear power, as a share of the peak), with the
area as weight and with the power as weight.

**Old against new.** RBF with calibration, 33 scan states × 100 draws.

| Antenna | Nodes | Measured accurately? | RMSE over the dome (dB) | RMSE weighted by power (dB) | Linear RMSE (% of the peak) | Beamwidth error |
|---|---|---|---|---|---|---|
| 4×4 | 36 | yes | 6.8 | 2.5 | 3.7 | 9 % = 0.42 dB |
| 4×4 | 60 | yes | 5.2 | 1.7 | 2.5 | 7 % = 0.33 dB |
| 6×6 | 60 | no | 6.7 | 3.2 | 3.4 | 13 % = 0.58 dB |
| 6×6 | 100 | yes | 5.3 | 2.3 | 2.1 | 9 % = 0.43 dB |
| 8×8 | 100 | no | 5.7 | 3.3 | 2.7 | 14 % = 0.65 dB |
| 8×8 | 200 | yes | 4.3 | 2.4 | 1.6 | 10 % = 0.47 dB |
| 10×10 | 300 | no, just | 3.9 | 3.0 | 1.3 | 9 % = 0.43 dB |
| 10×10 | 400 | yes | 3.3 | 2.6 | 1.1 | 7 % = 0.34 dB |
| 12×12 | 442 | yes | 3.3 | 2.5 | 1.1 | 10 % = 0.45 dB |

**Conclusions.**

- The weighted RMSE follows the verdict: "yes" is 2.5 dB or lower, "no" is 3 dB or higher. The old RMSE gives 5.2 dB
  for a "yes" and 3.9 dB for a "no".
- The linear RMSE gets smaller for a narrower beam whatever is done: 1.1 % for the 12×12 array, 2.5 % for the 4×4 on
  60 nodes, which is measured better. A narrow beam fills a small part of the dome and the rest is close to zero in
  linear power.
- The percentages of the linear RMSE are converted from the mean in dB, so they are rounded values.

```bash
python scripts/summary_table.py                                                      # all errors, mean ± spread
python scripts/summary_table.py --tables docs/figures/dome/extended_sweep.csv        # up to 442 nodes
```

## 2. How many nodes for which antenna

**Question.** Someone wants to measure an antenna. How many nodes does it take?

**How to read it.** "Yes" means: beamwidth within 10 %, sidelobe level within 1.5 dB, peak power within 0.5 dB, on
average over 33 beam directions and 100 draws. These three targets are our own choice. A "no" names what misses.

| Nodes | Spacing | 4×4 (26° beam) | 6×6 (17°) | 8×8 (12.5°) | 10×10 (10°) | 12×12 (8.5°) |
|---|---|---|---|---|---|---|
| 36 | 21° | yes | no: beamwidth 20 %, sidelobes 4.7 dB, peak −2.9 dB | no | no | no |
| 60 | 16° | yes | no: beamwidth 13 %, sidelobes 2.3 dB, peak −1.1 dB | no | no | no |
| 100 | 12° | yes | yes | no: beamwidth 14 %, sidelobes 2.5 dB, peak −1.1 dB | no | no |
| 200 | 9° | yes | yes | yes | no: beamwidth 11 %, sidelobes 2.0 dB, peak −0.7 dB | no |
| 300 | 7° | yes | yes | yes | no: sidelobes 1.6 dB | no: beamwidth 12 %, sidelobes 2.4 dB, peak −0.8 dB |
| 400 | 6° | yes | yes | yes | yes | no, just: beamwidth 10 %, sidelobes 1.5 dB |
| 442 | 6° | yes | yes | yes | yes | yes |

**Conclusions.**

- With too few nodes all three measures miss together. The peak reads low, the beam comes out too wide and the
  sidelobe level is wrong.
- Close to the limit the sidelobe level is the last one to come right.
- The rule stays: nodes no further apart than about 0.7 beamwidths.

```bash
python scripts/summary_table.py --verdict --tables docs/figures/dome/summary_sweep.csv docs/figures/dome/extended_sweep.csv
```

## 3. Does it hold for every beam direction?

**Question.** The table above is an average over beam directions. Is there a direction where it goes wrong?

**How to read it.** Each square is one beam direction of the antenna: 197 of them, on an even grid. The middle is
the beam straight up, the edge is the beam steered 53° to the side. The colour is the error for that beam. The
dashed circle is where the nodes end (75°).

**What is fixed and what is random.** The 100 nodes sit in the same slots in every square and in all three maps.
For every square the measurement is simulated 8 times with other node errors, the same 8 sets in every square. The
colour is the mean of those 8.

![Errors per scan state, 6×6 array on 100 nodes](figures/scan_map_6x6_short.png)

| 6×6 array, 100 nodes | Mean | Worst square |
|---|---|---|
| RMSE weighted by power | 2.3 dB | 3.9 dB |
| Beamwidth error | 9 % | 20 % |
| Sidelobe level error | 1.1 dB | 3.7 dB |

**Conclusions.**

- No part of the scan range is worse than the rest: no ring, no bad side.
- The differences between squares are a pattern of the node positions. A beam that falls between nodes is
  reconstructed worse than one that sits on a node.
- A single beam direction can be twice as bad as the mean. The table in section 2 is an average.

```bash
python scripts/scan_map.py --grid 0.1 --panels weighted width sll --save docs/figures/scan_map_6x6_short.png
python scripts/scan_map.py --grid 0.1 --type array_4x4 --nodes 60 --panels weighted width sll --save docs/figures/scan_map_4x4_short.png
```

## 4. Where to place the nodes

**Question.** The dome has 747 slots, down to 117° from the top. There will be about 100 nodes. Which slots get one?

**Answer.** Spread them evenly from the top down to 75°.

![The same 100 nodes spread down to 60°, 75°, 90° and 117°](figures/coverage_sphere.png)

**Why not further down.** The same nodes cover more surface, so they sit further apart where the beam is:

| Nodes down to | Surface, against 75° | Spacing with 100 nodes (from the surface per node) |
|---|---|---|
| 60° | 0.67 | 10° |
| 75° | 1 | 12° |
| 90° | 1.35 | 14° |
| 117° | 1.96 | 17° |

**Why not less far.** A beam steered to 53° reaches past 60°, so part of it is not measured. For a 4×4 array on 100
nodes the beam direction is then 1.9° off, against 0.7° with nodes down to 75°.

**Conclusion.** 75° holds for antennas that radiate upwards and are steered up to about 53°, with a limited number
of nodes. It is a choice: the backend takes any angle. The runs and curves behind it are in section 8 of the note
of 28 November.

## 5. Where the randomness is

| | Summary table (sections 1, 2) | Scan map (section 3) |
|---|---|---|
| Beam directions | 33 | 197 |
| Draws per direction | 100 | 8 |
| Which slots hold a node | another even selection in every draw, the same for all 33 directions of that draw | one selection, fixed |
| Gain error per node (2 dB), channel error (0.5 dB) | new in every draw | new in every draw |
| Noise per reading (0.3 dB) | new in every reading | new in every reading |
| What the number is | mean ± spread over 33 × 100 cases | mean over 8 draws, per direction |

The summary table moves the nodes, so its numbers hold for "100 nodes spread evenly", not for one layout. The scan
map keeps them fixed, so it shows what one real layout does with every beam direction.

## Open questions

- Is the weight meant as power on the dB error (our main number) or on the linear error? Both are stored.
- Is the beamwidth error in dB meant as the ratio of the two beamwidths?
- Are the three targets (10 %, 1.5 dB, 0.5 dB) the right ones?
- Why the linear errors of the 4×4 array stop improving after 100 nodes is not examined. Our guess is the reading
  error of the nodes that is left after calibration; a run without measurement errors would show it.

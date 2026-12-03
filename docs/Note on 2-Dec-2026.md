# Note on 2 December 2026

What changed after the progress meeting of 30 November. The supervisors asked for a different way to calculate the
error, and for fewer figures with a clearer explanation. This note has only what is new; the full study is in
`Note on 28-Nov-2026.md`. Everything is simulation. Every command runs from the repo root.

## What is given and what is assumed

Nearly every input of this study is an assumption of ours. The results are relations ("this antenna needs this
many nodes"), and every number of nodes, frequency or angle in this note is an example.

| | Given or assumed | What is used here |
|---|---|---|
| 747 slots, down to 117° from the top, at about 77 cm | given, subgroup 1's CAD file | as it is |
| A node measures power on two channels, no phase | given, the message format | as it is |
| Number of nodes | not known | 36 to 442 |
| The antenna | not known | flat square arrays of 4×4 to 12×12 elements, half a wavelength apart, facing up, at the centre |
| Frequency | not known. The first dome was built for 28 GHz (Musters, MSc thesis, TU Delft 2019) | 28 GHz in examples. The table of nodes against antenna does not depend on it |
| How far the beam is steered | not known | to 53°, and to 60° in section 6 |
| What counts as accurate | our own choice | beamwidth within 10 %, sidelobe level within 1.5 dB, peak power within 0.5 dB |
| Measuring range of a node | not known. The first prototype reached 20 dB (same thesis, section 5.4) | 40 dB, with 0.3 dB noise at every level |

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
| Consider steered beams, not only the beam at the top | 2, 3, 6 |

Not done yet: the positions of the small demonstrator dome.

## The short answer

- **The new error, weighted by power, says the same as the antenna measures.** Every case that is measured
  accurately has 2.5 dB or less; every case that is not has 3 dB or more. The old RMSE did not do that.
- **Nothing we concluded before changes.** The number of nodes per antenna is the same.
- **The plain linear RMSE cannot be compared between antennas.** It needs the power weight or a normalisation.
- **Where the nodes go is a trade-off, not one angle.** With few nodes, keep them near the top; with many, fill the
  dome. Over the whole dome an antenna needs about the next step up in nodes: 60 where 36 were enough, 200 for 100.
- **Steering to 60° changes little.** The same numbers of nodes are enough, with the nodes down to 75°.
- **The error that is left sits in the nulls.** Measuring those with power-only nodes would take 670 to 1860 nodes for
  our three arrays, against 442 slots down to 75°, so the dome gives the antenna measures and not the nulls.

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

**Question.** The dome has 747 slots, down to 117° from the top, and there will be fewer nodes than slots. Which
slots get a node?

**How to read it.** The same number of nodes, once spread evenly from the top down to 75° and once over the whole
dome down to 117°. The errors are taken over the part down to 75° in both cases. RBF with calibration, 33 beam
directions × 100 draws.

![The same 100 nodes spread down to 60°, 75°, 90° and 117°](figures/coverage_sphere.png)

| Antenna | Nodes | Down to 75°: beamwidth / sidelobes / peak | Whole dome: beamwidth / sidelobes / peak |
|---|---|---|---|
| 4×4 | 36 | 9 % / 1.4 dB / −0.4 dB, yes | 15 % / 3.1 dB / −1.8 dB, no |
| 4×4 | 60 | 7 % / 0.8 dB / +0.2 dB, yes | 9 % / 1.3 dB / −0.4 dB, yes |
| 6×6 | 100 | 9 % / 1.2 dB / −0.1 dB, yes | 12 % / 2.1 dB / −0.9 dB, no |
| 6×6 | 200 | 5 % / 0.6 dB / +0.1 dB, yes | 8 % / 0.9 dB / +0.1 dB, yes |
| 8×8 | 200 | 10 % / 1.2 dB / −0.1 dB, yes | 12 % / 1.6 dB / −0.5 dB, no, just |

**Why.** Two things work against each other.

- Further down, the same nodes cover more surface and sit further apart where the beam is. The surface down to an
  angle θ is 2π(1 − cos θ): down to 117° it is 1.96 times that down to 75°. Our flat arrays also radiate next to
  nothing below 90°, so the nodes there measure the floor.
- Less far down, a steered beam falls partly outside the nodes. With the nodes down to 60°, a 4×4 beam steered to
  53° has its direction 1.9° off on 100 nodes, against 0.7° with the nodes down to 75° (note of 28 November,
  section 8).

**Conclusions.**

- Over the whole dome an antenna needs about the next step up in nodes: the 4×4 array 60 where 36 were enough, the
  6×6 array 200 where 100 were enough, the 8×8 array more than 200.
- So with few nodes: spread them from the top as far down as the steered beam reaches: 65° to 75° was enough for
  steering to 53°, and 75° for 60° (section 6). With many nodes, or an antenna that radiates sideways: fill the dome.
- The surface ratio is a rule for the number of nodes at another angle. It agrees with the runs for 65° to 90°
  within 1.5 % points of beamwidth error; for 117° it is on the careful side (6×6 array on 100 nodes: about 15 % beamwidth error from the rule, 12 % in
  the run). The
  advisor uses it (`--coverage`).

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 array_6x6 array --nodes 36 60 100 200 --seeds 100 --turn \
    --positions config/slots_dome.csv --theta-max 117 --score-max 75 --steer-u 0 0.2 0.4 0.6 0.8 --out out/whole
python scripts/summary_table.py --verdict --tables docs/figures/dome/whole_dome_sweep.csv
python scripts/advise.py --beamwidth 17 --coverage 90
```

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

## 6. Steering to 60°

**Question.** The beam was steered up to 53° (sin θ = 0.8). Flat arrays are steered up to about 60°. Do the numbers
of nodes still hold there?

**How to read it.** Beam steered to 60°, in 8 directions around, 100 draws. First the nodes down to 75°, then the
same number of nodes down to 90°. The row for 53° is the same run for the outermost ring of section 2.

| Antenna, nodes | 53°, nodes to 75° | 60°, nodes to 75° | 60°, nodes to 90° |
|---|---|---|---|
| 4×4, 60 | 8 % / 0.7 dB / +0.2 dB | 9 % / 0.7 dB / +0.2 dB | 8 % / 0.8 dB / +0.1 dB |
| 6×6, 100 | 7 % / 1.2 dB / 0.0 dB | 8 % / 0.7 dB / 0.0 dB | 8 % / 1.0 dB / −0.3 dB |
| 8×8, 200 | 8 % / 0.9 dB / 0.0 dB | 8 % / 0.9 dB / −0.1 dB | 8 % / 1.1 dB / −0.2 dB |

Beamwidth error / sidelobe level error / peak power error.

**Conclusions.**

- At 60° the same numbers of nodes are enough: 60 for the 4×4, 100 for the 6×6, 200 for the 8×8 array.
- The errors grow a little: at these numbers of nodes the power-weighted RMSE by 0.2 to 0.3 dB and the beam
  direction by 0.2° at most.
- Nodes down to 90° do not help; with the same number of nodes they do slightly worse. Read from the simulated
  patterns, the half-power beam at 60° steering ends at 70° to 72° for all three arrays, inside the 75°.

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 array_6x6 array --nodes 36 60 100 200 --seeds 100 --turn \
    --positions config/slots_dome.csv --theta-max 75 --score-max 75 --steer-u 0.866 --out out/steer60
python scripts/summary_table.py --verdict --tables docs/figures/dome/steer60_to_75.csv
```

## 7. The antenna measures or the whole pattern

**Question.** Sampling theory asks for many more nodes than our table. Which is right?

Both, for different goals.

| Goal | Spacing between the nodes | Source |
|---|---|---|
| The antenna measures: beamwidth, sidelobe level, peak power, to our targets | about 0.7 beamwidths | our runs, section 2 |
| The whole pattern, nulls included, measured with phase | λ / (2(a + λ)) radians, a the size of the antenna | Musters, MSc thesis TU Delft 2019, eq. 2.23, citing Balanis |
| The same with power only | half of that | Varela et al., IEEE Trans. Antennas Propag. 2021: "removing the phase from the field doubles its bandwidth" |

In nodes, down to 75° (surface 4.66 sr divided by the square of the spacing in radians):

| Antenna | Antenna measures (our table) | Whole pattern, with phase | Whole pattern, power only |
|---|---|---|---|
| 4×4, 2 wavelengths | 36 to 60 | about 170 | about 670 |
| 6×6, 3 wavelengths | 100 | about 300 | about 1190 |
| 8×8, 4 wavelengths | 200 | about 470 | about 1860 |

**Conclusions.**

- The dome has 442 slots down to 75°. With power-only nodes the whole pattern is out of reach for all three arrays.
- That is why the error that is left sits in the nulls (note of 28 November, section 3): no node sits in them. The
  power-weighted RMSE counts them for what they are, places with next to no power.
- The first dome was judged the same way. Musters (section 3.2) grades a reconstruction on the main beam, the
  beamwidth and the sidelobes, because a plain error "is not related to any design parameter of the antenna", and
  finds 15 to 20 sensors over 180° enough for a 5×5 array.
- The formula of the whole-pattern row is taken from the thesis as it cites it; it is not yet checked in Balanis.

## 8. What limits the 4×4 array beyond 100 nodes

**Question.** For the 4×4 array the linear errors and the beamwidth error stop improving after 100 nodes. Why?

**How to read it.** The same run twice: with the measurement errors (2 dB gain per node, 0.5 dB per channel, 0.3 dB
noise, with calibration) and with none. 33 beam directions × 100 draws.

| Nodes | With errors: linear RMSE weighted by power / beamwidth error | Without errors |
|---|---|---|
| 60 | 6.1 % / 7 % | 5.4 % / 7 % |
| 100 | 4.2 % / 4 % | 2.5 % / 2 % |
| 200 | 4.2 % / 4 % | 1.1 % / 1 % |
| 442 | 4.8 % / 5 % | 0.3 % / 0.2 % |

**Conclusion.** Without measurement errors the reconstruction keeps improving with more nodes. With them it stops
at about 4 %. So up to about 100 nodes the spacing of the nodes limits the 4×4 array; beyond that, the reading
error that is left after calibration does. More nodes then no longer help.

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 --nodes 60 100 200 442 --seeds 100 --turn --node-db 0 --channel-db 0 --noise 0 \
    --positions config/slots_dome.csv --theta-max 75 --score-max 75 --steer-u 0 0.2 0.4 0.6 0.8 --out out/clean
```

## Open questions

- Is the weight meant as power on the dB error (our main number) or on the linear error? Both are stored.
- Is the beamwidth error in dB meant as the ratio of the two beamwidths?
- Are the three targets (10 %, 1.5 dB, 0.5 dB) the right ones?
- How many nodes will there be, which antenna, which frequency band, and how far is the beam steered?
- Do the nulls have to be measured, or are the antenna measures enough?
- What is the measuring range of a node? With less than 40 dB the errors should be taken down to that range only.

# Note on 28 November 2026

How accurately can the new dome measure an antenna, and how many nodes does that take?
This note answers that with simulations of the reconstruction, organised the way Mate asked for after the meeting
of 25 November. Everything here is simulation; no real measurement has been processed yet.
Every command runs from the repo root. Figures are in `docs/figures/`, tables in `docs/figures/dome/`.

## What was asked

| Feedback | Where |
|---|---|
| Give the RMSE in dB and define it: region, normalisation, deep nulls | 2 |
| Reference pattern, interpolated pattern and their difference side by side, for some scan states | 3 |
| A 2-D plot with one point per scan state, coloured by the error, on fixed node positions | 4 |
| The error of the peak power, and of the beam direction, per scan direction | 4, 6 |
| First without measurement errors, then with rising levels of them | 5 |
| A summary table: array size, number of nodes, errors, over several scan states | 6 |
| More random draws: 100, where it was 8 | 6, 8 |
| Spherical harmonics next to RBF, to support the choice (subgroup 1, Mate) | 7 |
| Why does the error rise on both sides of the coverage angle? Show the angles on a sphere | 8 |
| Old dome against new dome, same nodes, same method | 9 |

## The short answer

- **The spacing of the nodes sets the accuracy, not the receivers.** With the per-node calibration, a gain error of
  0 or 4 dB per node gives the same result within 0.5 dB.
- **About one node per 0.7 beamwidths is needed.** Then the beamwidth is right within about 10 %, the beam direction
  within 1°, the sidelobe level within about 1.2 dB and the peak power within 0.5 dB.
  That is 36 to 60 nodes for a 4×4 array, 100 for a 6×6 and 200 for an 8×8.
- **With too few nodes the peak reads low,** because the beam falls between the nodes: 3 dB low for a 6×6 array on
  36 nodes, 6 dB for an 8×8.
- **The narrowest beam the dome can measure is about 8.5°,** with every one of the 442 slots within 75° filled.
- **Nulls are not measured at any tested number of nodes.** The reconstruction fills them in. That is where most of the RMSE
  over the whole dome comes from.
- **Scanning out to 53° costs little:** about 0.5 dB more error at the edge than at the top.
- **The nodes should go down to 65° to 75°, and 75° is kept:** as far as the widest beam reaches when steered to 53°. Less, and the
  steered beam is partly unmeasured; more, and the same nodes are spread thinner for no gain.
- **RBF is clearly better than the old cubic.** A spherical-harmonic fit, once tuned, is about as good as RBF on the
  shape of the beam but reads the peak 1 to 2 dB low and needs settings; RBF needs none. RBF is kept.

## 1. What is simulated

| | |
|---|---|
| Antennas | 4×4, 6×6 and 8×8 arrays, elements half a wavelength apart: beamwidth 26°, 17° and 12.5° |
| True pattern | from MATLAB (`backend/synthetic.py`) |
| Node positions | subgroup 1's slots (`config/slots_dome.csv`), the 442 slots within 75° of the top |
| Number of nodes | 36, 60, 100 and 200, spread as evenly as the slots allow |
| Scan states | 33: the beam steered to u = sin θ₀ = 0, 0.2, 0.4, 0.6, 0.8 (0°, 11.5°, 23.6°, 36.9°, 53.1°), 8 directions around at each |
| Random draws | 100 per scan state; every draw has its own node errors and its own selection of slots |
| Measurement errors | 2 dB gain error per node, 0.5 dB between the two channels of a node, 0.3 dB noise (1 standard deviation each) |
| Calibration | one measurement of a wide antenna at the top gives one correction per node |
| Reconstruction | RBF (thin-plate spline on the sphere); the old cubic of the previous dome as comparison |

One point of a table is therefore 33 × 100 = 3300 simulated measurements.

## 2. How the error is measured

Both patterns are in dB on a grid of 2° in θ and φ. **Each pattern is taken relative to its own peak**, so the
errors below compare the shape. A level that is wrong as a whole is counted separately, as the peak power error.

**RMSE in dB.**

RMSE = √( Σ wᵢ (P̂ᵢ − Pᵢ)² / Σ wᵢ )

- P̂ᵢ is the reconstructed and Pᵢ the true pattern in direction i, in dB below the peak.
- **Region:** all directions down to 75° from the top, which is as far as the nodes go.
- **Weight:** wᵢ = sin θᵢ. The grid points lie closer together near the top; with this weight every piece of the
  dome counts by its area.
- **Deep nulls:** both patterns are cut off at −40 dB before the difference is taken. Without that, a null of −60 dB
  reconstructed as −40 dB would count as a 20 dB error, although no power is there.

**RMSE in the main lobe.** The same, but only over the directions where the true pattern is within 20 dB of its
peak. It says how well the beam itself and its first sidelobes are reconstructed, without the nulls.

**Normalised MSE** (linear first, then dB, as in Dash et al., 2025):

NMSE = 10 log₁₀ ( Σ wᵢ (âᵢ − aᵢ)² / Σ wᵢ aᵢ² ), with the amplitude a = 10^(P/20)

0 dB means the error is as large as the pattern itself; −20 dB means about 10 % error in amplitude. A null adds
almost nothing here, so no cut-off is needed. The two numbers answer different questions: the RMSE in dB says how
well the shape is followed at every level, the NMSE says how much power ends up in the wrong place.

**The antenna measures.**

| Measure | How it is taken | Error given as |
|---|---|---|
| Peak power | the highest value of the pattern, on the calibrated scale | reconstructed minus true, dB, with sign |
| Beam direction | the centre of the region within 3 dB of the peak | angle between the two directions, degrees |
| Beamwidth | the solid angle within 3 dB of the peak, written as the angle of a cone | % of the true beamwidth |
| Sidelobe level | the highest level outside the true main lobe, relative to the peak | difference, dB |

All of this is in one place in the code: `shape_errors` and its neighbours in `backend/metrics.py`.

## 3. Where the error sits

```bash
python scripts/integrated_error.py --type array_6x6 --nodes 100 --map 0 0 23.6 45 53.1 200 --only-map --no-errors
```

The 6×6 array on 100 nodes, without measurement errors, for three scan states. Left the true pattern, in the middle
the reconstruction, right the difference.

![Reference, reconstruction and difference for three scan states](figures/error_map_states.png)

- **Red lines: the nulls.** The reconstruction is higher than the truth there. A null is much narrower than the
  distance between two nodes, so it is filled in.
- **Blue patches: far sidelobes** that come out too low, where no node sits on the top of the lobe.
- **White: the main beam and its surroundings.** There the two agree.

| Scan state | RMSE over the dome | RMSE in the main lobe | NMSE |
|---|---|---|---|
| θ₀ 0° | 5.0 dB | 3.3 dB | −13.5 dB |
| θ₀ 23.6°, φ₀ 45° | 4.8 dB | 4.1 dB | −13.4 dB |
| θ₀ 53.1°, φ₀ 200° | 5.5 dB | 3.4 dB | −11.9 dB |

## 4. Errors per scan state

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 array_6x6 array --nodes 60 100 --seeds 8 --positions config/slots_dome.csv \
    --theta-max 75 --score-max 75 --steer-grid 0.1 --out out/map
python scripts/scan_map.py --grid 0.1 --type array_6x6 --nodes 100 --save docs/figures/scan_map_6x6.png
```

Here the nodes stay in the same slots for every scan state. 197 scan states on a square grid: a beam direction
every 0.1 in u₀ and in v₀, out to sin θ₀ = 0.8 (53° from the top). Every tile is one scan state at its (u₀, v₀);
the colour is the error for that beam. A step of 0.1 is less than half the beamwidth of the narrowest array
(0.22 in u for the 8×8), so no beam position is skipped.

![Errors per scan state, 6×6 array on 100 nodes](figures/scan_map_6x6.png)

![Errors per scan state, 4×4 array on 60 nodes](figures/scan_map_4x4.png)

| Over the 197 scan states | 6×6 on 100 nodes, mean | worst | 4×4 on 60 nodes, mean | worst |
|---|---|---|---|---|
| RMSE over the dome | 5.3 dB | 6.6 dB | 5.4 dB | 6.7 dB |
| Peak power error | +0.1 dB | 1.1 dB | +0.1 dB | 1.0 dB |
| Beam direction error | 0.9° | 2.7° | 1.3° | 3.8° |
| Beamwidth error | 9 % | 20 % | 7 % | 16 % |
| Sidelobe level error | 1.1 dB | 3.7 dB | 0.9 dB | 3.0 dB |

- **No part of the scan range is clearly worse.** The RMSE is highest at the edge, 53° from the top, by about 1 dB.
- **The differences between neighbouring tiles are as large as the trend.** Whether a beam does well depends on
  where it happens to fall between the nodes, more than on where it points.
- The maps without measurement errors (`scan_map_6x6_clean.png`, `scan_map_4x4_clean.png`) look the same: the
  means differ by 0.1 dB or less.

## 5. Spacing or receivers?

```bash
python scripts/sweep_nodes.py --set rbf ... --node-db 0 --channel-db 0 --noise 0     # no measurement errors
python scripts/error_levels.py --runs 0=docs/figures/dome/level_0.csv 0.5=docs/figures/dome/level_0.5.csv 1=docs/figures/dome/level_1.csv 2=docs/figures/dome/level_2.csv
```

The same study at four error levels: none at all, half, the normal setting and double. The three errors (gain per
node, channel, noise) are scaled together. Solid lines are with calibration, dashed lines without. 20 draws.

![Errors against the level of the measurement errors](figures/error_levels.png)

RMSE in the main lobe, with calibration:

| Gain error per node | 0 dB | 1 dB | 2 dB | 4 dB |
|---|---|---|---|---|
| 4×4 array, 60 nodes | 2.9 dB | 2.9 dB | 2.9 dB | 3.0 dB |
| 4×4 array, 200 nodes | 1.1 dB | 1.2 dB | 1.3 dB | 1.6 dB |
| 6×6 array, 100 nodes | 3.7 dB | 3.7 dB | 3.8 dB | 3.8 dB |
| 6×6 array, 200 nodes | 2.2 dB | 2.2 dB | 2.3 dB | 2.4 dB |
| 8×8 array, 200 nodes | 3.7 dB | 3.7 dB | 3.7 dB | 3.9 dB |

- **At 0 dB the error is already there.** It comes from the spacing of the nodes alone.
- **With calibration the lines are flat.** Up to 4 dB gain error per node adds less than 0.5 dB.
- **Without calibration the error grows by several dB.** So the calibration is what keeps the node errors out.
- The receivers start to matter only where the spacing error is small: the 4×4 array on 200 nodes goes from 1.1 to 1.6 dB.

This assumes the calibration itself is as good as simulated: a reference antenna whose pattern is known, and node
errors that do not change between the calibration and the measurement.

## 6. Summary: what can be measured with how many nodes

```bash
python scripts/sweep_nodes.py --set shown --types array_4x4 --nodes 36 60 100 200 --seeds 100 --turn --positions config/slots_dome.csv \
    --theta-max 75 --score-max 75 --steer-u 0 0.2 0.4 0.6 0.8 --out out/summary_4x4      # and the same for array_6x6 and array
python scripts/summary_table.py                                                         # reads docs/figures/dome/summary_sweep.csv
```

RBF with calibration. Mean ± spread (1 standard deviation) over 33 scan states × 100 draws.

| Antenna | Nodes | RMSE over the dome (dB) | RMSE in the main lobe (dB) | NMSE (dB) | Peak power error (dB) | Beam direction error (°) | Beamwidth error (%) | Sidelobe level error (dB) |
|---|---|---|---|---|---|---|---|---|
| 4×4 array, 26° | 36 | 6.8 ± 0.5 | 4.1 ± 1.2 | −11.7 ± 1.1 | −0.4 ± 0.6 | 2.1 ± 1.4 | 9 ± 6 | 1.4 ± 1.1 |
| | 60 | 5.2 ± 0.4 | 2.9 ± 0.7 | −14.8 ± 1.0 | +0.2 ± 0.4 | 1.1 ± 0.7 | 7 ± 4 | 0.8 ± 0.6 |
| | 100 | 4.0 ± 0.2 | 1.8 ± 0.4 | −18.4 ± 0.9 | +0.1 ± 0.3 | 0.7 ± 0.4 | 4 ± 3 | 0.5 ± 0.4 |
| | 200 | 3.1 ± 0.2 | 1.3 ± 0.3 | −21.3 ± 1.0 | +0.1 ± 0.3 | 0.6 ± 0.3 | 4 ± 3 | 0.4 ± 0.3 |
| 6×6 array, 17° | 36 | 8.4 ± 1.2 | 6.1 ± 1.6 | −5.7 ± 2.8 | −2.9 ± 2.3 | 4.9 ± 2.8 | 20 ± 16 | 4.7 ± 2.6 |
| | 60 | 6.7 ± 0.5 | 5.1 ± 1.5 | −9.4 ± 1.6 | −1.1 ± 1.1 | 2.1 ± 1.4 | 13 ± 9 | 2.3 ± 1.7 |
| | 100 | 5.3 ± 0.3 | 3.8 ± 0.9 | −12.5 ± 0.9 | −0.1 ± 0.5 | 1.0 ± 0.6 | 9 ± 5 | 1.2 ± 0.9 |
| | 200 | 3.8 ± 0.2 | 2.3 ± 0.5 | −16.4 ± 1.0 | +0.1 ± 0.3 | 0.6 ± 0.3 | 5 ± 4 | 0.6 ± 0.5 |
| 8×8 array, 12.5° | 36 | 9.5 ± 2.6 | 7.2 ± 1.6 | −1.7 ± 3.6 | −5.9 ± 4.5 | 6.8 ± 4.6 | 34 ± 36 | 7.6 ± 2.9 |
| | 60 | 7.2 ± 1.2 | 6.3 ± 1.7 | −5.6 ± 2.9 | −2.9 ± 2.6 | 3.8 ± 2.2 | 19 ± 16 | 4.8 ± 2.7 |
| | 100 | 5.7 ± 0.5 | 5.3 ± 1.5 | −9.1 ± 1.9 | −1.2 ± 1.2 | 1.7 ± 1.3 | 14 ± 9 | 2.5 ± 1.9 |
| | 200 | 4.3 ± 0.2 | 3.8 ± 1.1 | −12.5 ± 1.2 | −0.1 ± 0.5 | 0.8 ± 0.5 | 10 ± 7 | 1.2 ± 1.0 |

The peak power error has a sign: its mean is the bias, its ± the spread. The other errors are sizes.

**Read as an antenna engineer.** Take as "measured accurately": beamwidth within about 10 %, sidelobe level within
about 1.5 dB, peak power within 0.5 dB on average.

| Nodes | Spacing between nodes | 4×4 array (26°) | 6×6 array (17°) | 8×8 array (12.5°) |
|---|---|---|---|---|
| 36 | about 21° | beam and sidelobe level; direction to 2° | no: peak 3 dB low | no |
| 60 | about 16° | yes | not yet: peak 1 dB low, sidelobe level 2.3 dB | no |
| 100 | about 12° | yes | yes | not yet: peak 1 dB low, sidelobe level 2.5 dB |
| 200 | about 9° | yes | yes | yes |

- **The pattern in the table:** an antenna is measured accurately once the spacing between the nodes is about
  0.7 times its beamwidth or less (21° for 26°, 12° for 17°, 9° for 12.5°). This is read from these three antennas
  and holds for two narrower ones below; it is a rule of thumb, not a law.
- **The spacing follows from the number of nodes:** about √(4.66 / K) radians for K nodes down to 75°.
- **What goes wrong first with too few nodes is the peak power.** It reads low, because the top of the beam falls
  between the nodes and the spline cannot rise above what the nodes saw.
- **What is not measured at any of these counts: the nulls.** The RMSE over the whole dome stays above 3 dB even
  with 200 nodes, and section 3 shows that it sits on the nulls.

**More nodes and narrower beams: where the dome runs out.** The same study up to all 442 slots within 75°, with the
10×10 array (10° beam) and the 12×12 array (8.5° beam) added (`extended_sweep.csv`, 100 draws).

```bash
python scripts/summary_table.py --tables docs/figures/dome/extended_sweep.csv
```

| Antenna | Nodes | RMSE in the main lobe (dB) | Peak power error (dB) | Beam direction error (°) | Beamwidth error (%) | Sidelobe level error (dB) |
|---|---|---|---|---|---|---|
| 8×8 array, 12.5° | 300 | 3.0 ± 1.0 | 0.0 ± 0.4 | 0.6 ± 0.4 | 8 ± 6 | 0.9 ± 0.9 |
| | 442 | 2.0 ± 0.5 | +0.1 ± 0.3 | 0.4 ± 0.2 | 5 ± 4 | 0.6 ± 0.5 |
| 10×10 array, 10° | 100 | 6.4 ± 1.7 | −2.4 ± 2.3 | 2.7 ± 1.7 | 17 ± 14 | 4.2 ± 2.6 |
| | 200 | 5.6 ± 1.7 | −0.7 ± 1.0 | 1.1 ± 0.9 | 11 ± 9 | 2.0 ± 1.6 |
| | 300 | 4.9 ± 1.9 | −0.3 ± 0.8 | 0.9 ± 0.8 | 9 ± 8 | 1.6 ± 1.4 |
| | 400 | 4.3 ± 1.8 | +0.1 ± 0.3 | 0.6 ± 0.4 | 7 ± 6 | 1.0 ± 1.0 |
| 12×12 array, 8.5° | 200 | 5.5 ± 1.5 | −1.6 ± 1.8 | 1.6 ± 1.1 | 14 ± 11 | 3.0 ± 2.3 |
| | 300 | 4.7 ± 1.4 | −0.8 ± 1.4 | 1.2 ± 1.1 | 12 ± 8 | 2.4 ± 2.1 |
| | 400 | 4.1 ± 1.2 | 0.0 ± 0.5 | 0.7 ± 0.5 | 10 ± 6 | 1.5 ± 1.2 |
| | 442 | 3.9 ± 1.1 | 0.0 ± 0.5 | 0.6 ± 0.4 | 10 ± 6 | 1.3 ± 1.2 |

| Nodes | Spacing | 4×4 (26°) | 6×6 (17°) | 8×8 (12.5°) | 10×10 (10°) | 12×12 (8.5°) |
|---|---|---|---|---|---|---|
| 100 | about 12° | yes | yes | not yet | no | no |
| 200 | about 9° | yes | yes | yes | not yet | no |
| 300 | about 7° | yes | yes | yes | just about | not yet |
| 400 | about 6° | yes | yes | yes | yes | just about |
| 442, every slot | about 6° | yes | yes | yes | yes | yes |

- **The rule of 0.7 beamwidths holds for the two narrower arrays as well.** It predicts about 310 nodes for the
  10° beam and about 430 for the 8.5° beam; the runs give 300 to 400 and 400 to 442.
- **The narrowest beam the dome can measure is about 8.5°.** The slots are about 6° apart, so with every slot
  filled the nodes cannot be closer than that, and 6° is 0.7 of 8.5°. A narrower beam needs slots closer together,
  not more nodes.
- For the antennas that were already measured well, more nodes still lower the errors, but slowly.

**Against the steering angle.** RMSE in the main lobe, 800 cases per angle (100 at the top):

| Steered to | 0° | 11.5° | 23.6° | 36.9° | 53.1° |
|---|---|---|---|---|---|
| 4×4 array, 60 nodes | 2.7 dB | 2.7 dB | 2.8 dB | 3.0 dB | 3.3 dB |
| 4×4 array, 100 nodes | 1.6 dB | 1.7 dB | 1.8 dB | 1.9 dB | 2.0 dB |
| 6×6 array, 100 nodes | 3.2 dB | 3.7 dB | 3.5 dB | 3.8 dB | 4.1 dB |
| 8×8 array, 100 nodes | 5.0 dB | 5.2 dB | 5.8 dB | 5.4 dB | 4.8 dB |

Steering to 53° costs about 0.5 dB for the antennas that are measured well. For the 8×8 array on 100 nodes, which
is not, there is no trend. The table per angle is `summary_steering.csv`.

## 7. Why RBF

```bash
python scripts/sweep_nodes.py --set why --types array_4x4 --nodes 36 60 100 200 --seeds 100 --turn --positions config/slots_dome.csv \
    --theta-max 75 --score-max 75 --steer-u 0 0.2 0.4 0.6 0.8 --out out/why_4x4          # and the same for array_6x6 and array
python scripts/summary_table.py --tables docs/figures/dome/why_sweep.csv --method "Old cubic"
```

Three methods on exactly the same simulated measurements, 33 scan states × 100 draws each:

- **RBF**, the method of the dome;
- **the old cubic** of the previous dome;
- **a fit of spherical harmonics**, the standard way to describe a far field (Dash et al., 2025), in three versions:
  as first tried, and two tuned ones.

**Tuning the spherical-harmonic fit.** As first tried, it was fitted to the pattern in dB. Three settings were then
varied (`harmonics_sweep.csv`, `harmonics2_sweep.csv`, 30 draws):

| Setting | What was tried | Effect |
|---|---|---|
| What is fitted | dB, or the root of the amplitude as RBF uses | the root halves the error; the largest gain |
| Penalty on fine shapes | 0.0001 to 1 | 0.01 to 0.1 is best; weaker invents wiggles, stronger flattens the beam |
| Number of shapes | capped at degree 12 or 20, or never more than nodes | the higher cap helps at 200 nodes |

Two tuned versions are kept: **A**, root of the amplitude with penalty 0.01, and **B**, root of the amplitude with
penalty 0.1 and the higher cap.

| Antenna, nodes | | RBF | Old cubic | SH as first tried | SH tuned A | SH tuned B |
|---|---|---|---|---|---|---|
| 4×4 array, 100 | RMSE in the main lobe | 1.8 dB | 3.7 dB | 6.1 dB | 2.2 dB | 1.5 dB |
| | RMSE over the dome | 4.0 dB | 5.0 dB | 6.2 dB | 4.1 dB | 4.6 dB |
| | Peak power error | +0.1 dB | +1.0 dB | +4.0 dB | +0.2 dB | −1.1 dB |
| | Beamwidth error | 4 % | 14 % | 39 % | 8 % | 6 % |
| | Sidelobe level error | 0.5 dB | 1.9 dB | 3.3 dB | 1.0 dB | 0.7 dB |
| 6×6 array, 100 | RMSE in the main lobe | 3.8 dB | 6.7 dB | 10.9 dB | 4.8 dB | 3.2 dB |
| | RMSE over the dome | 5.3 dB | 6.3 dB | 8.0 dB | 5.7 dB | 5.8 dB |
| | Peak power error | −0.1 dB | +2.4 dB | +7.2 dB | +0.8 dB | −1.7 dB |
| | Beamwidth error | 9 % | 26 % | 43 % | 15 % | 10 % |
| | Sidelobe level error | 1.2 dB | 2.1 dB | 4.7 dB | 1.6 dB | 1.6 dB |
| 8×8 array, 200 | RMSE in the main lobe | 3.8 dB | 6.4 dB | 6.4 dB | 4.2 dB | 3.6 dB |
| | RMSE over the dome | 4.3 dB | 5.1 dB | 5.2 dB | 5.4 dB | 4.8 dB |
| | Peak power error | −0.1 dB | +2.0 dB | +1.3 dB | −1.5 dB | −1.4 dB |
| | Beamwidth error | 10 % | 25 % | 26 % | 6 % | 14 % |
| | Sidelobe level error | 1.2 dB | 2.4 dB | 2.5 dB | 1.8 dB | 1.8 dB |

- **Against the old cubic RBF is clearly better** on every line: about half the main-lobe error, and the old cubic
  overshoots the peak by 1 to 2.5 dB.
- **Untuned, the spherical-harmonic fit is the worst of the three.** That was our first result, and it was unfair to it.
- **Tuned, it is about as good as RBF.** Version B follows the shape of the main lobe 0.2 to 0.6 dB better than RBF.
  It pays for that with the peak: a strong penalty rounds off the top of the beam, so the peak reads 1 to 1.7 dB low.
  Version A has the peak about right but follows the shape less well. One number trades the one for the other.
- **RBF has the lowest error over the dome, the right peak power and the lowest sidelobe error** in all three cases.

**Why RBF is kept.**

1. It has no settings. The spherical-harmonic fit goes from 6 to 11 dB main-lobe error down to 1.5 to 3.6 dB
   depending on two settings, and the best values were found by comparing with the true pattern, which a real
   measurement does not have.
2. It gets the peak power right within 0.1 dB once there are enough nodes. For a phased array that is the number
   that is compared between scan states.
3. On the other measures the two are close, so nothing is given up.

With very few nodes (8×8 array on 36) all methods are about equally wrong.

The earlier comparison on other antennas is in `why_rbf.md`; it used the fit as first tried.

Reference: T. Dash, N. B. Onat, Y. Aslan and A. Yarovoy, "Using Spherical Harmonics to Model Mutual Coupling Effects
on Embedded Element Patterns", ICEAA 2025. They fit the complex field, amplitude and phase, of one element on a
dense grid over the whole sphere with 95 terms; the dome has power only at 36 to 442 points on part of the sphere.

## 8. How far down should the nodes go

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 array_6x6 array --nodes 40 100 200 --seeds 100 --turn --steer-u 0 0.2 0.4 0.6 0.8 \
    --positions config/slots_dome.csv --theta-max 60 --score-max 75 --out out/cov_60     # and 65, 70, ... 90
python scripts/compare_coverage.py                                                      # docs/figures/coverage.png
python scripts/show_slots.py --nodes 100 --sphere 60 75 90 117 --save docs/figures/coverage_sphere.png
```

The coverage angle is how far from the top the nodes go. With a fixed number of nodes there is a choice: a small
cap with the nodes close together, or a large one with the nodes further apart.

![The coverage angle on the dome](figures/coverage_sphere.png)

Grey: every slot. Dark: the slots filled. Red ring: the coverage angle. Black ring: the horizon. The last drawing,
117°, is every slot in subgroup 1's file: 100 nodes are then about 16° apart. The error study below stops at 90°,
the horizon, because the simulated antennas radiate upwards only.

The same number of nodes spread down to 60°, 65°, ... 90°. The error is always taken down to 75°, so every case is
judged on the same part of the dome. 100 draws.

![Errors against the coverage angle](figures/coverage.png)

RMSE over the dome down to 75°:

| Nodes down to | 60° | 65° | 70° | 75° | 80° | 85° | 90° |
|---|---|---|---|---|---|---|---|
| 4×4 array, 100 nodes | 5.2 dB | 4.2 dB | 4.0 dB | 4.0 dB | 4.1 dB | 4.3 dB | 4.4 dB |
| 6×6 array, 100 nodes | 5.9 dB | 5.1 dB | 5.1 dB | 5.3 dB | 5.4 dB | 5.7 dB | 5.9 dB |
| 8×8 array, 200 nodes | 5.2 dB | 4.4 dB | 4.2 dB | 4.3 dB | 4.4 dB | 4.4 dB | 4.5 dB |

The error rises on both sides, for two different reasons.

- **To the right, a larger coverage angle: the nodes are further apart.** The number of nodes is the same, the
  area grows. 100 nodes are about 9° apart down to 60°, 11° down to 75° and 12° down to 90°. The rise is slow:
  0.4 dB from 75° to 90° for the 4×4 array.
- **To the left, a smaller coverage angle: part of the scored region has no nodes.** With nodes down to 60°, the
  ring from 60° to 75° is about a third of the area the error is taken over, and the pattern there is a guess.

The dashed lines test the second reason. They are the same runs with the error taken only as far down as the
nodes go:

| Nodes down to 60° | Error down to 75° | Error down to 60° only |
|---|---|---|
| 4×4 array, 100 nodes | 5.2 dB | 4.0 dB |
| 6×6 array, 100 nodes | 5.9 dB | 4.9 dB |
| 8×8 array, 200 nodes | 5.2 dB | 4.1 dB |

Inside the part that has nodes the small cap is as good as the best case. The whole rise on the left is the ring
without nodes.

**Which angle is best.** The error over the dome is judged down to 75°, which favours 75° by construction. A
fairer test uses the measures of the beam itself, which do not depend on where the scoring stops, and looks at the
hardest case: the beam steered to the edge of the scan range, 53° from the top.

```bash
python scripts/compare_coverage.py --steer 53.1 --rows lobe point width --save docs/figures/coverage_edge.png
```

![Errors for the beam at the edge of the scan range](figures/coverage_edge.png)

Beam steered to 53°:

| Nodes down to | 60° | 65° | 70° | 75° | 80° | 85° | 90° |
|---|---|---|---|---|---|---|---|
| 4×4 array, 100 nodes, beam direction error | 1.9° | 0.8° | 0.7° | 0.7° | 0.7° | 0.8° | 0.9° |
| 4×4 array, 100 nodes, beamwidth error | 7 % | 4 % | 4 % | 4 % | 4 % | 5 % | 5 % |
| 6×6 array, 100 nodes, RMSE in the main lobe | 4.7 dB | 4.6 dB | 3.9 dB | 4.1 dB | 4.3 dB | 4.6 dB | 4.8 dB |
| 8×8 array, 200 nodes, beam direction error | 3.4° | 0.8° | 0.8° | 0.8° | 0.8° | 0.8° | 0.8° |
| 8×8 array, 200 nodes, beamwidth error | 17 % | 7 % | 8 % | 8 % | 8 % | 8 % | 8 % |

- **60° is too little.** A beam steered to 53° reaches beyond 60°, so part of the beam itself is not measured:
  the direction is off by 2° to 3.4° and the beamwidth by up to 17 %. This is a real loss, not an effect of the scoring.
- **65° to 75° is best,** depending on the antenna: the narrower the beam, the less far down the nodes need to go.
- **Beyond 75° nothing is gained.** With 200 nodes the errors stay flat; with fewer they grow steadily, because
  the nodes are spread thinner. Over all scan states:

| Nodes down to | 70° | 75° | 80° | 85° | 90° |
|---|---|---|---|---|---|
| 6×6 array, 40 nodes, peak power error | −2.1 dB | −2.5 dB | −2.6 dB | −2.9 dB | −3.4 dB |
| 6×6 array, 40 nodes, beam direction error | 3.4° | 4.1° | 4.6° | 5.0° | 5.7° |
| 8×8 array, 100 nodes, peak power error | −0.8 dB | −1.1 dB | −1.4 dB | −1.6 dB | −1.7 dB |
| 8×8 array, 100 nodes, sidelobe level error | 1.9 dB | 2.5 dB | 2.8 dB | 3.2 dB | 3.3 dB |

**The rule behind it.** The nodes have to cover the beam at the largest steering angle: its half-power part, and
a margin for its flank. Where the beams are when steered to 53°, read from the simulated patterns along the
steering direction:

| Antenna | Width pointing up | Width at 53° | Half-power beam | Within 10 dB of the peak until | Best in the runs |
|---|---|---|---|---|---|
| 4×4 array | 26° | 35° | 32° to 67° | 84° | 70° to 75° |
| 6×6 array | 17° | 25° | 39° to 65° | 79° | 70° |
| 8×8 array | 12.5° | 20° | 43° to 62° | 73° | 65° to 70° |

- A steered beam is wider in the direction it is steered in, and its peak sits a few degrees short of the steering
  angle (47° for the 4×4 array) because the elements radiate less towards the horizon.
- Every half-power beam ends beyond 60°. That is why 60° fails for all three arrays: the outer side of the beam
  itself has no nodes.
- The best coverage angle in the runs is a few degrees beyond the half-power edge and inside the 10 dB edge, and
  it is smaller for the narrower beams.

**The choice.** 75° is kept. It covers the half-power beam of all three arrays steered to 53° with 8° or more to
spare, and for the
narrower arrays it costs 0.1 to 0.3 dB against their own best angle. If the dome will only be used for narrow beams
or a smaller scan range, 65° to 70° is slightly better. Going beyond 75° only makes sense for a larger scan range.
The slots themselves go on to 117°.

## 9. Old dome against new dome

```bash
python scripts/sweep_nodes.py --set rbf --types array_4x4 array_6x6 --nodes 36 --seeds 100 --steer-u 0 0.2 0.4 0.6 0.8 \
    --positions config/slots_old36.csv --out out/old36
python scripts/sweep_nodes.py --set rbf --types array_4x4 array_6x6 --nodes 36 --seeds 100 --turn --steer-u 0 0.2 0.4 0.6 0.8 \
    --positions config/slots_dome.csv --theta-max 64 --out out/new36
python scripts/summary_table.py --tables docs/figures/dome/old36_sweep.csv
python scripts/show_slots.py --against config/slots_old36.csv --save docs/figures/domes_old_new.png
```

![The previous dome and the new dome with the same number of nodes](figures/domes_old_new.png)

Both domes are drawn at the same size; the previous one has a radius of 53 cm, the new one about 77 cm. On the left
the 36 positions of `config/slots_old36.csv`, on the right 36 of the new dome's slots, spread as far down.

36 nodes, RBF, the same scan states and measurement errors. The old dome's 36 positions go down to 64° from the
top, so on the new dome the 36 nodes are also spread down to 64°, and the errors are taken down to 64° on both.

| Antenna | Dome | RMSE in the main lobe | Peak power error | Beam direction error | Beamwidth error | Sidelobe level error |
|---|---|---|---|---|---|---|
| 4×4 array, 26° | old | 3.8 dB | +0.1 ± 0.4 dB | 1.0° | 8 % | 0.9 dB |
| | new | 3.7 dB | 0.0 ± 0.5 dB | 1.6° | 9 % | 1.1 dB |
| 6×6 array, 17° | old | 6.1 dB | −1.6 ± 1.2 dB | 3.7° | 19 % | 3.5 dB |
| | new | 5.7 dB | −1.9 ± 1.7 dB | 3.7° | 18 % | 3.5 dB |

- **With the same number of nodes the two domes do the same.** Every difference is well inside the spread.
- **So the layout of the panels is not what limits the dome.** What the new dome adds is room for more nodes:
  747 slots against 36.
- One difference in the test: the old dome has one fixed set of positions, the new dome a different selection of
  slots in every draw.

The old dome's 36 positions are those of `config/slots_old36.csv`. Where those angles come from is not documented,
and the 2021 paper mentions 41 nodes.

## 10. Earlier results that still hold

**The slots.** Subgroup 1's file has 747 slots on 21 panels, 76 to 78 cm from the centre, from 0° to 117° from the
top; 442 lie within 75°. Four things about that file are assumed and still have to be confirmed by subgroup 1:

- the top of the dome is the CAD's +y axis;
- φ = 0 lies along the CAD's +x axis;
- the antenna sits at the CAD origin;
- the slot number is the row number in the file.

![60 nodes on the dome](figures/slots_dome_60.png)

**The steered beam** was checked against MATLAB in u-v and in azimuth and elevation (`scripts/show_case.py`,
`scripts/show_case.m`): both put the beam in the same place.

![Steered beam](figures/case_steered_uv.png)

**Nodes needed** with RBF for beamwidth within 10 %, direction within 10 % of the beamwidth and sidelobe level
within 2 dB (24 November, 8 draws, 20 to 400 nodes):

| Antenna | Beamwidth | Nodes |
|---|---|---|
| Horn | 29° | 30 ± 1 |
| 4×4 array | 26° | 33 ± 5 |
| 5×5 array | 20° | 59 ± 12 |
| 6×6 array | 17° | 89 ± 12 |
| 8×8 array | 12.5° | 193 ± 23 |
| 10×10 array | 10° | 259 ± 52 |
| Dish | 9° | 351 ± 11 |

These counts agree with the table of section 6. For the dish, a single narrow beam without sidelobes, the old cubic
needs fewer nodes than RBF (220 against 351). That is the one case against RBF, and it is not explained.

## Not done

- No real measurement has been processed. Every number here is simulated.
- The calibration is simulated as ideal apart from the node errors: the reference pattern is known exactly.
- The antennas are ideal arrays from MATLAB, without mutual coupling.
- The four assumptions about the slot file are not confirmed.
- The spherical-harmonic fit was tuned against the true pattern, which favours it; how well it could be tuned on a real measurement is not known.
- Whether RBF would also follow the main lobe better with some smoothing, at the cost of the peak, was not tested here.
- The rule of 0.7 beamwidths rests on five array sizes, all with elements half a wavelength apart, and on our own accuracy targets.

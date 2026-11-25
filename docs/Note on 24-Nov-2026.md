# Note on 24 November 2026

What changed after the meeting of Monday 23 November: what was asked, what was built, where it is.
Every command runs from the repo root. Figures are in `docs/figures/`.

## What was asked

| Feedback | Answer | Section |
|---|---|---|
| Use real node positions | Subgroup 1's 747 slots are in `config/slots_dome.csv`; every study below uses them | 1, 4 |
| Check the pattern and plot for a steered beam | The test case steered to 20° and 40°, in u-v and azimuth-elevation, in Python and MATLAB | 2 |
| Show the integrated error over observation and steering angles | An error map, and the RMS error against the steering angle | 3 |
| What are the bars on the null depth plot? | One standard deviation over the repeats; now written in the plot | 5 |
| Test with real Wi-Fi nodes | The hub can draw a stored frame in u-v and azimuth-elevation; the export carries u, v, azimuth, elevation | 5 |
| Motivate the choice of RBF | `why_rbf.md` | |

## 1. The slots of the new dome

Subgroup 1 sent every place on the panels where a node can be mounted (`data/subgroup1/`, temporary).

```bash
python scripts/import_slots.py data/subgroup1/dome_points_spherical_def.csv   # writes config/slots_dome.csv
python scripts/show_slots.py                                                  # docs/figures/slots_dome.png
python scripts/show_slots.py --nodes 60 --save-active config/active_dome60.csv --save docs/figures/slots_dome_60.png
```

| | |
|---|---|
| Slots | 747, on 21 panels: 15 hexagons with 37 slots, 6 pentagons with 32 |
| Radius | 76 to 78 cm (the previous dome: 53 cm) |
| Spacing between neighbouring slots | about 6° |
| From the top | 0° to 117°: 272 slots within 60°, 442 within 75°, 542 above the horizon |

There are far more slots than there will be nodes, so the question is which slots to fill. `show_slots.py --nodes N`
picks N slots as evenly spread as the slots allow and writes them as an active set for the hub.

![60 nodes on the dome](figures/slots_dome_60.png)

Provisional, to be confirmed by subgroup 1:

- The file's own θ and φ are measured from the CAD's z axis and are **not** used: the top of the dome is the CAD's +y axis.
- Our x axis (φ = 0) is taken as the CAD's +x, our y axis as the CAD's −z. Where the antenna's x axis really points is not in the file.
- The antenna is assumed at the CAD origin, level with θ = 90°.
- The slot number (`pogo_id`) is the row number in the CAD file.

## 2. A steered beam

```bash
python scripts/show_case.py --positions config/slots_dome.csv --nodes 60 --theta0 20 --phi0 45 --uv --mat out/case.mat
python scripts/show_case.py --positions config/slots_dome.csv --nodes 60 --theta0 20 --phi0 45 --azel
matlab -batch "addpath('scripts'); show_case"        # MATLAB steers its own array to the same direction
```

The 4×4 array on 60 of the dome's slots:

| Beam | | Beamwidth | Direction off | Sidelobe level |
|---|---|---|---|---|
| θ 20°, φ 45° | True | 26.8° | | −11.8 dB |
| | Old cubic | 23.8° | 3.7° | −8.4 dB |
| | RBF | 25.0° | 1.5° | −12.2 dB |
| θ 40°, φ 100° | True | 28.7° | | −10.3 dB |
| | Old cubic | 25.6° | 3.3° | −3.8 dB |
| | RBF | 26.3° | 1.3° | −11.5 dB |

![Steered beam, Python](figures/case_steered_uv.png)

![Steered beam, MATLAB](figures/case_steered_matlab.png)

In u-v the steered pattern is the unsteered one shifted to (u₀, v₀) = (sin θ₀ cos φ₀, sin θ₀ sin φ₀); the Python and the
MATLAB figure put the beam at the same place.

## 3. Integrated error

```bash
python scripts/integrated_error.py --steer 0 11.5 23.6 36.9 53.1 --seeds 8 --turn   # 4 x 4 array on 60 slots: error_map.png, error_vs_steering.png
python scripts/integrated_error.py --type array_6x6 --nodes 100
```

Three errors, each integrated over the observation angles with the area of the dome as weight:

- RMS error in dB over the measured part of the dome, both patterns floored at −40 dB;
- RMS error in dB over the main lobe, the directions within 20 dB of the true peak;
- RMS error in linear power, in dB relative to the peak.

![Error map](figures/error_map.png)

The error sits on the nulls: the reconstruction fills them (red lines). In the beam and on the sidelobes it is small.

![Error against steering](figures/error_vs_steering.png)

| Steering | Old cubic, main lobe | RBF, main lobe | Old cubic, dome | RBF, dome |
|---|---|---|---|---|
| 0° | 4.7 dB | 2.7 dB | 5.8 dB | 4.8 dB |
| 11.5° | 4.8 dB | 2.6 dB | 6.1 dB | 4.9 dB |
| 23.6° | 5.7 dB | 2.9 dB | 6.5 dB | 5.1 dB |
| 36.9° | 5.3 dB | 3.0 dB | 6.3 dB | 5.3 dB |
| 53.1° | 5.8 dB | 3.2 dB | 6.7 dB | 5.6 dB |

The error grows slowly with the steering angle, about 0.5 dB in the main lobe from the top to 53°, and RBF stays
about 2 dB below the old cubic at every angle. 64 cases per angle: eight directions around the dome, eight random
draws, each draw on another even selection of 60 slots.

## 4. How many nodes, and how far down

The study was run again on the evening of 24 November with an even scheme of beam directions: the beam steered in
equal steps of u = sin θ (u = 0, 0.2, 0.4, 0.6, 0.8, which is 0°, 11.5°, 23.6°, 36.9°, 53.1° from the top), eight
directions around the dome at each, eight random draws: 264 cases per point, where the first run had 24. Every draw
fills another even selection of the slots (`--turn`), so a result does not rest on one lucky set of nodes. All
sixteen antennas, 20 to 400 nodes. The numbers below replace those of the first run.

```bash
python scripts/sweep_nodes.py --set shown --positions config/slots_dome.csv --theta-max 75 --score-max 75 \
    --steer-u 0 0.2 0.4 0.6 0.8 --seeds 8 --turn --nodes 20 30 40 60 80 100 120 160 200 300 400 --out out/dome_75
python scripts/compare_coverage.py                    # docs/figures/coverage.png, from the runs in docs/figures/dome
python scripts/steering_errors.py                     # docs/figures/steering_errors.png
python scripts/direction_errors.py                    # docs/figures/direction_errors.png
```

The tables are in `docs/figures/dome`: `sweep_to_75.csv` (the advisor reads it), `steering_to_75.csv` and `draws_to_75.csv` (the same errors
per steering angle and per random draw) and `sweep_to_60.csv` to `sweep_to_90.csv` (three antennas, for the coverage).

**Nodes needed** with RBF, nodes down to 75°, for beamwidth within 10 %, direction within 10 % of the beamwidth and
sidelobe level within 2 dB:

| Antenna | Beamwidth | On the dome's slots | Ideal even spread (22 November) |
|---|---|---|---|
| Patch | 59° | 20 or fewer | 10 |
| Horn | 29° | 30 ± 1 | 31 |
| 4×4 array | 26° | 33 ± 5 | 42 |
| 5×5 array | 20° | 59 ± 12 | 74 |
| 6×6 array | 17° | 89 ± 12 | 110 |
| 8×8 array | 12.5° | 193 ± 23 | 234 |
| 10×10 array | 10° | 259 ± 52 | 184 |
| Dish | 9° | 351 ± 11 | 346 |
| 12×12 array | 8.5° | more than 400 | more than 400 |

The ± is the spread (one standard deviation) of the count over the eight draws, each on its own selection of slots.
20 is the fewest nodes tested on the slots. The real slots need about as many nodes as the ideal layout: the panels
are not the limit. The old cubic reaches the targets for no array narrower than 26°. For the dish, a single narrow
beam, it needs fewer nodes than RBF (220 against 351); for every other antenna it needs two to ten times more.

![4×4 array on the dome's slots](figures/dome/nodes_array_4x4.png)

**How far down.** The same number of nodes spread down to 60°, 65°, ... 90°; the errors always taken down to 75°.

![Coverage](figures/coverage.png)

- Between about 65° and 85° the error over the dome hardly changes (4×4 array, 100 nodes: 4.0 to 4.3 dB between 65° and 85°).
- At 60° it is about 1 dB higher: the ring between 60° and 75° is then a guess.
- The beamwidth error does not depend on the coverage within the spread of the cases.

So there is no sharp best angle: anywhere from about 65° to 85° works, and 75° is the middle of that range.
The calibration with one wide reference antenna at the top argues for the lower half: the reference is 12 dB down
at 75° and 21 dB down at 85°, so nodes further down keep their own gain error unless the reference is tilted.

**Steering.** The errors per steering angle, 100 nodes:

![Errors against steering](figures/steering_errors.png)

| Steered to | 0° | 11.5° | 23.6° | 36.9° | 53.1° |
|---|---|---|---|---|---|
| 4×4 array, main-lobe error | 1.5 dB | 1.7 dB | 1.8 dB | 1.9 dB | 1.9 dB |
| 5×5 array | 3.0 dB | 2.5 dB | 2.6 dB | 2.8 dB | 3.2 dB |
| 6×6 array | 3.8 dB | 3.6 dB | 3.5 dB | 3.8 dB | 4.1 dB |
| Horn | 0.5 dB | 0.5 dB | 0.5 dB | 0.5 dB | 0.5 dB |

Steering out to 53° costs at most about 0.5 dB; the beam direction stays within 1.5°.

**Direction around the dome.** The numbers above average over the eight directions around the dome. To see whether
one of them is worse, the same errors are kept per direction (`directions_to_75.csv`: 4×4, 6×6 and horn, 100 nodes).
Every point is one beam direction, with the spread over the 8 draws as its bar:

![Errors against the direction around the dome](figures/direction_errors.png)

| Main-lobe error over the 33 directions | Lowest | Highest | Typical bar |
|---|---|---|---|
| 4×4 array | 1.4 dB | 2.2 dB | ± 0.3 dB |
| 6×6 array | 2.9 dB | 4.9 dB | ± 0.8 dB |
| Horn | 0.4 dB | 0.6 dB | ± 0.1 dB |

No angle around the dome is worse on every line, so the slot layout shows no weak spot, and averaging over the
directions is fair. The differences between directions are about as large as the bars. One hint, not more: the 6×6
array steered to 53° is worst along the rows of the array (4.5, 4.9, 4.9 dB at 0°, 90°, 180°) and better along its
diagonals (3.1 to 4.1 dB), which would be the array and not the dome; the fourth row direction, 270°, does not follow (3.8 dB). With 8 cases per direction a weak spot smaller
than about 1 dB would not be seen.

## 5. Small changes

- `scripts/null_depth.py`: the legend says what the bars are.
- `scripts/hub.py --view uv|azel` on `measure` and `reprocess`: the pattern on the u-v plane or in azimuth and elevation.
- `hub.py export`: every reading also has `u`, `v`, `az_deg`, `el_deg`.
- The repository was cleaned: the method comparison, the early guides and the literature reviews are on branch `23-Nov`.

## Not done

- The node counts carry a spread of 10 to 20 %; see the ± in section 4.
- The integrated error is shown for the 4×4 array on 60 nodes; other antennas run with `--type`.
- No real measurement has been processed yet.
- The advisor reads the study on the real slots by default (added after this note); `--layout ideal` gives the one on the ideal layout.

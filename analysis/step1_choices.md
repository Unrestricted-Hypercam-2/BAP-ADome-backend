# Choices for the analysis

One list of every choice the analysis rests on, made after the feedback of 30 Nov, Mate's reply of 1 Dec and the
feedback of 6 Dec. Everything in this folder is run with these choices and nothing else, so that all numbers, figures,
slides and thesis text come from one run.

Each choice says where it comes from:
**S** = asked by a supervisor, **R** = from a reference we read, **G** = given by another subgroup,
**O** = our own choice, still to be confirmed.

## The question

How many nodes does the dome need to measure a given antenna accurately, and where do they go?

## What is given

| | Choice | From |
|---|---|---|
| Dome | 747 slots on 21 panels, on a sphere of about 77 cm; antenna at the centre | G: subgroup 1's design file |
| Nodes | power only, no phase; the number of nodes is not given | G |

## What we choose

| # | Choice | What we take | From |
|---|---|---|---|
| 1 | True pattern | MATLAB Phased Array System Toolbox: flat square array, elements half a wavelength apart, cosine element, steered electronically. Array factor times element pattern. | O; the model is MATLAB's, not our own formula |
| 2 | Test antennas | square arrays of 3x3, 4x4, 5x5, 6x6, 7x7, 8x8, 10x10 and 12x12 elements; and to check that the beamwidth decides: a 4x8 array, 8x8 arrays tapered to -20, -25 and -30 dB sidelobes, a horn and a patch | O: the antenna is not given |
| 3 | Beam directions | 0°, 30°, 45° and 60° from the top, in two planes (along the array's side and along its diagonal). Each with the antenna turned 0°, 22.5°, 45° and 67.5° about the vertical, because the result depends on how a beam falls on the slots and the antenna's turn is not given. Replaces the 33 directions. | S (6 Dec: "a few scan angles like 0, 30, 45"); 60°, the two planes and the turns are O |
| 4 | Number of nodes | 60, 100, 200, 300, 400, 500, 747, spread evenly over the slots | O |
| 5 | Node errors | 2 dB spread between nodes, 0.5 dB between the two channels, 0.3 dB noise; one offset per node from a reference measurement with a wide antenna at the top (MATLAB's microstrip patch, full-wave model; a node more than 20 dB below its peak takes the common offset); 25 random draws for each beam direction and turn, so 100 cases per direction | O: waiting for subgroup 2's numbers |
| 6 | Reconstruction | radial basis functions (thin-plate spline) | O: settled in the group on 19 Nov |
| 7 | Error over the whole pattern | RMSE = sqrt( sum (Predicted - Actual)^2 / N ), in linear power, each pattern divided by its own peak, over N = 20 000 directions spread evenly over the upper half, about 1° apart. No weight, no threshold: with evenly spread directions each one stands for the same piece of the sphere. | S (formula given on 6 Dec; linear asked on 30 Nov) |
| 8 | Antenna measures | half-power beamwidth, sidelobe level, peak level, beam direction: reconstruction against true pattern | R: the first dome was judged this way (Musters, 2019) |
| 9 | How the beamwidth and the sidelobe level are measured | on two cuts through the beam (along the steering plane and across it), in steps of 0.25°: the width 3 dB below the peak, and the highest level outside the main lobe. The beamwidth error is the mean of the two cuts. | R: MATLAB's `beamwidth()` and `sidelobelevel()` work on a cut; our beamwidths equal MATLAB's within 0.03° and our sidelobe levels within 0.01 dB, for every antenna (tests/test_analysis.py) |
| 10 | "Accurate" | beamwidth within 10 %, sidelobe level within 1.5 dB, peak within 0.5 dB; the advisor lets the user change them. A sidelobe more than 30 dB below the peak is not judged. | peak: R (3GPP TR 38.903 budgets 0.5 dB for the error of a finite grid in the beam peak); 30 dB: R (the first dome was designed for sidelobes down to 30 dB); beamwidth and sidelobe: O, no published tolerance found. See `literature_targets.md` |
| 11 | Null depth | not a measure any more | S (6 Dec); R: the slots are 5.9° apart and power-only sampling asks for 2.9° to 4.8° for these antennas, so nulls cannot be resolved (rule in Musters eq. 2.23, factor two from Varela et al., 2021) |
| 12 | Coverage figure | dropped | S (30 Nov and 6 Dec: not clear what it shows) |

## Decided while reading (they were open)

1. **Beamwidth and sidelobe level** are read from cuts, as MATLAB does (choice 9). Before, we turned the solid angle
   within 3 dB into one angle, which was our own definition.
2. **No comparison grid in theta and phi any more.** The true pattern is computed by MATLAB in exactly the directions
   needed: at the slots, at the 20 000 even directions and along the cuts. Nothing is interpolated from a table, and
   the two faults of the 2° grid are gone.
3. **Steering to 60°.** A flat array with elements half a wavelength apart has no grating lobe up to 60°: the spacing
   must stay below 1/(1 + sin 60°) = 0.536 wavelengths (standard rule, textbook reference still to add). Its gain
   falls roughly as cos(theta) and the beam widens in the steering plane. ±60° is a usual scan range, and the default
   of MATLAB's `arrayscanloss`. Beyond 60° is not studied.

## To confirm with the supervisors

- choices 2, 3, 5 and 10 (test antennas, beam directions, node errors, what counts as accurate)

## What comes out

| Figure or table | Its one message |
|---|---|
| Table: nodes needed per antenna | a larger antenna needs more nodes; which measure fails first |
| Figure: true pattern, reconstruction, difference | what the method does and where the error sits |
| Figure: error against number of nodes, per antenna | where adding nodes stops helping |
| Figure: error against steering angle | whether steering costs nodes |
| Figure: the filled slots on the panels | where the nodes go (asked 6 Dec) |

## Steps

1. this list, agreed
2. read what is open (beamwidth definition, grid, steering range)
3. true patterns for the new beam directions (MATLAB)
4. one run of everything (Python, the existing tested code)
5. the five figures and tables above
6. slides and thesis text from this folder only

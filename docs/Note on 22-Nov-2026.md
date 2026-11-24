# Note on 22 November 2026

What changed after the meeting of Thursday 19 November: what was asked, what was built, where it is.
Every command runs from the repo root. Figures are in `docs/figures/`.

## What was asked

| Feedback | Answer | Where |
|---|---|---|
| Use MATLAB for the radiation patterns | The sixteen test antennas now come from MATLAB's antenna toolboxes | section 1 |
| Equations of an array's pattern, planar array, beam steering | Pattern multiplication figure; MATLAB agrees with our formula | sections 1, 2 |
| Spherical coordinates, u-v, azimuth-elevation (`uv2azel`) | One figure with the three ways to give a direction | section 2 |
| u-v and azimuth-elevation plots like the previous dome | `show_case.py --uv` and `--azel`, and the same in MATLAB | section 3 |
| Null level compared with the main beam | A null depth measure and a study | section 5 |

In every figure the true pattern is black, the previous dome's method (old cubic) orange-red, and RBF blue.

## 1. The test antennas come from MATLAB

`scripts/reference_patterns.m` computes sixteen antennas at 28 GHz and writes `config/dome_reference_patterns.mat`.
Python reads that file (`reference_patterns()` in `backend/synthetic.py`); these are the true patterns of every study.

```bash
cd config && matlab -batch "addpath('../scripts'); reference_patterns"   # needs the Phased Array System and Antenna Toolboxes
python scripts/show_reference.py --save docs/figures/reference_antennas.png
python scripts/compare_matlab.py
```

![The sixteen antennas](figures/reference_antennas.png)

Single antennas: dipole, open waveguide, Vivaldi, patch (58°), corner reflector (50°), small horn (41°), horn (29°),
dish (9°). Arrays at half a wavelength: 3×3 (35°), 4×4 (26°), 5×5, 6×6, 8×8, 10×10, 12×12 (8°), and an 8×2 fan beam.

Our own formulas stay in the code as `FORMULAS`. For all eight arrays, in six beam directions, MATLAB and the formula
agree to better than 0.01 dB above −30 dB.

![MATLAB against our formulas](figures/matlab_vs_formula.png)

## 2. Background figures

```bash
python scripts/explain_coordinates.py                              # docs/figures/coordinates.png
matlab -batch "addpath('scripts'); explain_coordinates"            # the same figure by MATLAB: coordinates_matlab.png
python scripts/explain_array.py docs/figures/array_explained.png
```

![Three ways to give a direction](figures/coordinates.png)

- Dome angles: θ from the top, φ around from the x axis.
- u-v: u = sin θ cos φ, v = sin θ sin φ. The top is the centre, the horizon the circle of radius 1.
- Azimuth-elevation as MATLAB's `uv2azel`: sin(el) = v, tan(az) = u / √(1 − u² − v²). The top is az = el = 0.

![Pattern multiplication](figures/array_explained.png)

## 3. One test case, in Python and in MATLAB

The 4×4 array on the previous dome's 36 positions: simulated readings with errors, calibrated, reconstructed.

```bash
python scripts/show_case.py                                         # seen from above
python scripts/show_case.py --azel                                  # azimuth and elevation
python scripts/show_case.py --uv --mat out/case.mat                 # u-v plane, and the case saved for MATLAB
matlab -batch "addpath('scripts'); show_case"                       # the same plots drawn by MATLAB: out/case_matlab.png
```

| | Beamwidth | Direction off | Sidelobe level |
|---|---|---|---|
| True pattern | 25.9° | 0.0° | −12.9 dB |
| Old cubic | 24.8° | 2.1° | −12.3 dB |
| RBF | 25.1° | 0.7° | −13.0 dB |

Python, u-v view (`case_uv.png`; `case_azel.png` and `case.png` are the other two views):

![The case in Python](figures/case_uv.png)

MATLAB (`scripts/show_case.m`). The true pattern is MATLAB's own `pattern` function, the conversion its own
`uv2azel`; the readings and the RBF reconstruction are read from the file Python wrote:

![The case in MATLAB](figures/case_matlab.png)

The cut through the peak is half a circle, −90° to +90°: below the horizon nothing is measured. A reconstruction is
drawn only as far out as the outermost node.

## 4. How many nodes: the study on MATLAB patterns, up to 400 nodes

```bash
python scripts/sweep_nodes.py              # about an hour; writes docs/figures/nodes_sweep.csv and nodes_<type>.png
python scripts/sweep_nodes.py --replot     # redraw the figures from the CSV
python scripts/advise.py --layout ideal --chart docs/figures/guideline.png
```

Nodes needed with RBF, calibrated, for beamwidth within 10 %, direction within 10 % of the beamwidth and sidelobe
level within 2 dB:

| Antenna | Beamwidth | Nodes |
|---|---|---|
| Patch | 58° | 10 |
| Corner reflector | 50° | 17 |
| Small horn | 41° | 20 |
| 3×3 array | 35° | 20 |
| Horn | 29° | 31 |
| 4×4 array | 26° | 42 |
| 5×5 array | 21° | 74 |
| 6×6 array | 17° | 110 |
| 8×8 array | 12.5° | 234 |
| 10×10 array | 10° | 184 |
| Dish | 9° | 346 |
| 12×12 array | 8° | not reached with 400 |

Rule of thumb: nodes ≈ 31 000 / beamwidth², beamwidth in degrees; the node spacing is then about 0.7 × the beamwidth.

![4×4 array](figures/nodes_array_4x4.png)

![Guideline](figures/guideline.png)

## 5. Null depth

The null depth is the lowest level between the main beam and the first sidelobe, in dB below the peak
(`null_depth` in `backend/metrics.py`). The study gives the 4×4 array nulls of a chosen depth, measures it on the
nodes, reconstructs with RBF, and reads the depth the dome shows.

```bash
python scripts/null_depth.py                              # previous dome, 100, 150, 200 nodes
python scripts/null_depth.py --nodes 40 60 100 200 400    # other node counts
```

![Null depth](figures/null_depth.png)

| Nodes | Deepest null the dome shows |
|---|---|
| 36 (previous dome) | −16 dB |
| 100 | −24 dB |
| 150 | −27 dB |
| 200 | −27 dB |
| 400 | −32 dB |

The result is the same without any measurement error: the node spacing and the interpolation set the limit.
Sidelobe level is reconstructed; null depth is not, unless the dome has hundreds of nodes.

## Not done

- The null depth study covers the 4×4 array pointing at the top only.
- The placement study and the older documents (`Advisor.md`) still use the
  formula antennas of before this week.
- Above 200 nodes the beamwidth error of wide beams rises again (patch: 6 % at 200, 10 % at 400), because RBF passes
  exactly through every node and keeps each node's leftover error.
- The node positions of the new dome, its number of nodes and its radius are not known yet.

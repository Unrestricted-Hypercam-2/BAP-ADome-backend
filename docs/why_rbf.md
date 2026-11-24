# Why the dome uses RBF

One page: what the interpolation has to do, what RBF is, why we chose it, and what it cannot do.
The numbers come from the sampling study (`scripts/sweep_nodes.py`, MATLAB antennas, calibrated; see `Advisor.md`).

## What the interpolation has to do

The nodes give one power reading each, at a few dozen directions on the dome. The interpolation estimates the
pattern in all directions between them. For this dome it must:

1. work for nodes at **any positions**, because the nodes can be moved between slots;
2. work on a **sphere**, without a seam at 0°/360° or a problem at the top;
3. use **power only**, since the nodes measure no phase;
4. need **no tuning** per antenna, because the antenna under test is unknown.

## What RBF is

A radial basis function (RBF) interpolant is one smooth surface through all readings:

    s(x) = sum over the nodes of  w_i · φ(|x − x_i|)  + a low-order polynomial,   φ(r) = r² ln r

- `x` is a direction as a point on the unit sphere, `x_i` the direction of node i. Distances are straight lines
  between those points in 3D, so nothing is flattened onto a map.
- `φ(r) = r² ln r` is the thin-plate spline. It has no shape parameter.
- The weights `w_i` follow from one condition: the surface equals the reading at every node.
- We fit the square root of the amplitude, not the dB values: a null is then a zero, not a deep pit.
- Smoothing is zero: with a few dozen nodes every reading is needed. With more than about 100 nodes a smoothing
  matched to the measured error per node can be switched on (`noise_db`).

Code: `backend/interpolation/rbf.py`, on SciPy's `RBFInterpolator`. Figure: `python scripts/explain_rbf.py`.

![What RBF and the old cubic draw between the nodes](figures/rbf_explained.png)

## Why RBF: the comparison

Five methods were implemented with the same interface and tested on the same simulated measurements.

| Method | Idea | Any node positions | Free settings |
|---|---|---|---|
| Old cubic (previous dome) | Cubic patches on triangles between the nodes, in the angles | yes, but with a seam and a pole | none |
| RBF | A thin-plate spline through the nodes on the sphere | yes | none |
| SH fit | A sum of spherical harmonics fitted to the readings | yes | degree, regularisation, horizon ring |
| Slepian | Spherical harmonics recombined to live on the measured part only | yes | the same |
| Lobe + RBF | Fit one beam shape, RBF on the rest | yes | assumes one clean beam |

RMS error in the main lobe (within 20 dB of the peak), in dB, smaller is better:

| Antenna, nodes | Old cubic | RBF | SH fit | Slepian | Lobe + RBF |
|---|---|---|---|---|---|
| Patch, 40 | 1.8 | **0.3** | 1.5 | 1.6 | 0.7 |
| Horn, 40 | 1.9 | **1.2** | 1.6 | 1.6 | 1.3 |
| 4×4 array, 80 | 3.4 | **2.2** | 4.4 | 4.4 | 3.1 |
| 6×6 array, 200 | 2.9 | **1.7** | 4.5 | 4.5 | 2.6 |

Nodes needed for beamwidth within 10 %, direction within 10 % of the beamwidth and sidelobe level within 2 dB:

| Antenna | Old cubic | RBF |
|---|---|---|
| Horn, 29° | 67 | 31 |
| 4×4 array, 26° | 143 | 42 |
| 5×5 array, 20° | 264 | 74 |
| 6×6 array, 17° | 350 | 110 |

What decided it:

- **RBF has the lowest error on every antenna we expect** (arrays), at every node count from 40 up.
- **The spherical-harmonic fits miss the beamwidth of arrays:** 18 to 44 % error for the 4×4, 6×6 and 8×8 arrays even with 400 nodes.
- **The old cubic needs about two to six times more nodes,** and its sidelobe error rises again at some node counts.
- **Lobe + RBF assumes one clean beam,** which an array with sidelobes is not; it is never better than RBF there.
- **RBF needs no settings.** Three ideas from the literature were tested and none improved it with few nodes:
  smoothing, fitting in power or in amplitude, and other building blocks (linear, cubic).

The same conclusion was reached for a similar problem in acoustics: magnitude-only directivity at 32 fixed points
on a sphere, where a thin-plate spline did best (Ackermann et al., 2021).

## What RBF cannot do

- **Narrow nulls.** A null between two nodes is smoothed over: with 36 nodes no null deeper than about −16 dB is
  shown (`scripts/null_depth.py`).
- **Beyond the outermost node** the surface is a guess; the plots leave that region blank.
- **Wide beams with very many nodes:** because the surface passes exactly through every reading, leftover node
  errors show as ripple (patch: beamwidth error 6 % at 200 nodes, 10 % at 400). Smoothing would fix that.
- All comparisons are on simulated measurements.

## References

Ackermann, D., Brinkmann, F., Zotter, F., Kob, M., & Weinzierl, S. (2021). Comparative evaluation of interpolation methods for the directivity of musical instruments. *EURASIP Journal on Audio, Speech, and Music Processing, 2021*, 36. https://doi.org/10.1186/s13636-021-00223-6

Keller, W., & Borkowski, A. (2019). Thin plate spline interpolation. *Journal of Geodesy*. https://doi.org/10.1007/s00190-019-01240-2

Musters, F. A., Coesoij, R. A., Migliore, M. D., Schettino, F., & Spirito, M. (2021). The Antenna Dome real-time distributed antenna pattern characterization system. *2021 97th ARFTG Microwave Measurement Conference*, 1–5. https://doi.org/10.1109/ARFTG52261.2021.9640079

Wahba, G. (1981). Spline interpolation and smoothing on the sphere. *SIAM Journal on Scientific and Statistical Computing, 2*(1), 5–16. https://doi.org/10.1137/0902002

The longer literature reviews and the first method comparison (November) are on the branch `23-Nov`.

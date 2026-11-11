# Which interpolation method the dome uses, and why

> Written on 5 and 6 November for the 36 old slots and the four methods of that week. The Stripy cubic in the
> tables has since been removed and two methods were added. The conclusion, RBF, still holds; the current study
> across antenna types and node counts is in `Advisor.md`, and `guide.md` explains it from the start.

Draft with the numbers filled in. The sweeps are on fake beams on the 36 old slot positions, with 0.3 dB noise per
antenna unless stated; the check on two real frames from the old dome is in the section before last.

## The question

The dome samples an antenna's radiation pattern at a few dozen fixed points on a hemisphere, and the backend has to
turn those points into a continuous pattern. Four methods were implemented with the same call signature in
`backend/metrics.py`: the cubic interpolation of the previous dome project (a MATLAB port, `griddata` after
rotating the pole away), a C1 cubic on a spherical triangulation (Stripy), a thin-plate-spline radial basis function
on the unit sphere (RBF), and a regularised spherical-harmonic fit of degree 6 (SH fit). "Better" is judged the way an
antenna engineer would: error where the dome has slots, the position and level of the peak, the half-power beamwidth,
invented sidelobes, and how well a method predicts a node it did not see.

## Method

- Five test beams: cos^n with n = 5, 20, 60 (wide to narrow, no sidelobes) and Airy patterns with ka = 6 and 10
  (with sidelobes at -17.6 dB). Each pointed in 33 directions over the dome, three noise seeds, so 99 cases per beam.
- Every method was tuned once on a separate set of directions (`scripts/tune_methods.py`); the defaults were already
  within 0.01 dB of the best setting, far below the 0.3 dB case-to-case spread, so the ranking does not depend on
  tuning. The old cubic has no settings to tune.
- Each method runs with its own default for the horizon ring (a ring of -46 dB points added at the horizon): on for
  the two cubics and the SH fit, which otherwise extrapolate wildly past the last slot ring, off for RBF, which
  extrapolates smoothly on its own. The tables in `sweep_methods` show every method both ways.
- Metrics are defined in `docs/method_comparison.md`. The headline is the area-weighted RMS error in dB over the part
  of the dome that has slots (theta <= 60), clipped at -40 dB.

Reproduce: `python scripts/sweep_methods.py --seeds 3`, `python scripts/sweep_curves.py --vary noise`,
`python scripts/sweep_curves.py --vary missing`.

## Results

RMS error in dB over theta <= 60, mean over 99 cases per beam, each method at its own defaults (best in bold):

| beam | Old cubic | Stripy cubic | RBF | SH fit |
|---|---|---|---|---|
| cos n=5 | 1.31 | 1.44 | **0.94** | 1.06 |
| cos n=20 | 0.97 | 1.04 | **0.72** | 1.30 |
| cos n=60 | 1.18 | 1.47 | **1.13** | 1.70 |
| Airy ka=6 | 4.99 | 4.91 | 4.85 | **4.76** |
| Airy ka=10 | 6.04 | 5.96 | **5.84** | 5.94 |

The cos n=20 beam in more detail, the shape closest to what the dome is meant to measure:

| metric | Old cubic | Stripy cubic | RBF | SH fit |
|---|---|---|---|---|
| RMS dB, theta <= 60 | 0.97 | 1.04 | 0.72 | 1.30 |
| peak position error, deg | 3.51 | 3.33 | 1.38 | 5.03 |
| peak level error, dB | 0.91 | 1.11 | 0.20 | 1.04 |
| beamwidth error, deg | -2.18 | -2.81 | +1.95 | +1.63 |
| sidelobe error, dB | +1.01 | -0.09 | +3.81 | -0.18 |
| leave-one-out, dB | 2.67 | 2.77 | 1.52 | 2.39 |

Paired against RBF on the same cases (same beam, same noise), cos n=20 with the horizon ring on for every method:
old cubic +0.08 +- 0.09 dB, Stripy +0.15 +- 0.09 dB, SH fit +0.41 +- 0.22 dB. The old cubic's margin is about equal
to its spread, so with the ring on the two are close; the SH fit loses in every case.

Against noise and against missing nodes (RMS dB left, leave-one-out right, band is one standard deviation):

![error against noise](figures/error_vs_noise.png)

![error against missing nodes](figures/error_vs_missing.png)

The curves do not cross. RBF is lowest at every noise level up to 2 dB and with up to 10 of 36 nodes silent, and its
error grows more slowly with missing nodes than the others.

## Verdict

**RBF is the default reconstruction method** (`rbf` in `backend/metrics.py`, used by `process_frame`).

- It has the lowest error on every cos beam and on the sharper Airy beam, the best peak position and level by a clear
  margin, and the lowest leave-one-out error, which is the number that can be checked on real data.
- It works without the horizon ring, so it does not depend on the assumed -46 dB floor at the horizon that the old
  code hard-wired.
- It costs 2 to 3 ms per frame.

Why not the others:

- **Old cubic** is close on RMS when the ring is on, but misses the peak by 3.5 degrees against 1.4, and leave-one-out
  shows 2 to 3 dB misses at hull nodes where it falls back to nearest-neighbour.
- **Stripy cubic** needs its gradient capped to stay stable on the sliver triangles between the horizon ring and the
  few slots, and is never better than the old cubic.
- **SH fit** is the smoothest and would be the natural choice for a dense dome, but degree 6 cannot represent a sharp
  beam with 36 samples: it widens the beam, misses the peak by 5 degrees, and is 20 to 30 times slower (about 70 ms
  per frame). It wins only on the widest Airy beam, by 0.1 dB.

Two honest caveats. First, RBF's sidelobe number for cos n=20 (+3.8 dB) comes from outside the sampled area, beyond
theta 60, where it extrapolates freely without the ring; inside the slots there are no invented sidelobes. Second,
no method resolves the Airy sidelobes: with 36 slots all four sit at 5 to 6 dB RMS on those beams, so the dome in its
current layout measures main lobes, not sidelobe structure. More slots, not another method, is what changes that.

## Check on real data

Two real frames from the previous dome arrived on 6 November (`data/old_dome/`, same 36 slots, no per-node
calibration): a WR28 open waveguide with a broad beam and a BBox phased array with a sharper one. Leave-one-out RMS in
dB per method, computed with `loo_misses` on the measured values:

| method | WR28 waveguide | BBox array |
|---|---|---|
| Old cubic | 2.78 | 3.87 |
| Stripy cubic | 2.55 | 3.47 |
| RBF | **2.09** | 3.64 |
| SH fit | 2.63 | 4.40 |

RBF is best on the waveguide, Stripy slightly ahead on the array, the SH fit last on both. The differences between
methods are smaller than on fake data, and every method has single-node misses of 5 to 10 dB on both frames. That is
the real lesson of these frames: the node-to-node spread of the old detectors is larger than the difference between
any two methods, which is why per-node calibration matters more than the choice of interpolation. Nothing in the
ranking argues against RBF as the default. The old chain bottomed out at -40.6 dBm and no node sat on the floor at
these transmit powers, so the -40 dB clip in the metrics is reasonable.

Reproduce: `python scripts/import_mat.py data/old_dome/*.mat`, then `hub.py reprocess --session N --frame 1 --cut`.

## Smoothing: tried and rejected

RBF runs with smoothing 0, so the surface passes through every measured value. Leave-one-out against smoothing on
the two real frames and two fake ones (`rbf(..., smoothing=s)`):

| LOO RMS dB | s=0 | s=0.3 | s=1 | s=3 | s=10 |
|---|---|---|---|---|---|
| BBox array (real) | **3.64** | 3.88 | 4.25 | 4.49 | 4.67 |
| WR28 waveguide (real) | 2.09 | **1.78** | 1.79 | 1.97 | 2.22 |
| fake cos n=20, 0.3 dB noise | **1.47** | 1.57 | 2.02 | 2.90 | 3.71 |
| fake cos n=20, 2 dB noise | 2.27 | **1.92** | 2.27 | 3.08 | 3.87 |

Noisy or broad data prefers a little smoothing at the nodes, clean or sharp data prefers none. Letting each frame
choose its smoothing by leave-one-out was then tested against the true pattern on the fake sweeps: equal to plain
RBF up to 1 dB noise and slightly worse above it (1.03 against 0.97 dB at 1.5 dB noise, 1.21 against 1.13 at 2 dB).
Lower leave-one-out at the nodes did not mean a better pattern, because smoothing flattens the peak. Smoothing 0
stays the default; the gain on the waveguide frame is within what detector spread explains.

## Still open

- **Calibrated real frames.** The leave-one-out numbers above include detector spread. After per-node calibration
  on the new dome the same check should be repeated; the method differences will then be visible.
- **Horizon level.** The -46 dB ring is inherited from the old project. RBF does not need it, but if a cubic is ever
  preferred the level should come from a real measurement near the horizon.

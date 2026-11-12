# Guide: the interpolation work from the bottom

Written for someone new to the project. Read it top to bottom; every section says where the code is and how to see
the result yourself. Commands run from the repo root with the virtual environment active
(`source .venv/bin/activate`).

## 1. The problem

The dome has a limited number of nodes. Each one reports the power it receives in its own direction. Between the
nodes nothing is measured. **Interpolation** fills in the gaps: from the node values it estimates the pattern in
every direction. **Sampling** is the question behind it: how many nodes are needed for the estimate to be good
enough. Our deliverable is the answer to that question per kind of antenna.

The nodes sit wherever the panels put them, on a hemisphere. So the textbook methods for points on a line (linear
interpolation, Newton, cubic spline) or on a regular grid (bilinear, bicubic) do not apply. The problem is called
scattered-data interpolation on a sphere.

## 2. The old method

The previous dome's MATLAB code flattened the dome onto a sheet with theta and phi as plain x and y, connected the
nodes into triangles, and laid a smooth cubic patch over each triangle. It needed two tricks: a ring of invented
-46 dB points at the horizon so the pattern closes off, and a rotation that moves the top of the dome away from the
place where the flat sheet misbehaves. Ported to Python in `backend/interpolation/cubic_old.py` as the baseline to
beat. Its proper name is triangulation-based cubic interpolation.

## 3. The method the dome uses: RBF

Picture the measured values as nails of different heights. Bend a thin metal sheet so it touches every nail; it
takes the shape with the least bending. That surface is the thin-plate spline, the two-dimensional version of the
cubic spline. It is computed as a sum of one building block per node, each depending only on the distance to that
node (a radial basis function), with the weights solved so the sum hits every measured value.

The one adaptation to the dome: distance is measured between the nodes as points x, y, z in space, not on a flat
sheet. Nodes that are close on the dome are close for the method, and no pole trick is needed.
Code: `backend/interpolation/rbf.py`, four lines of substance.

![what each method draws between the nodes](figures/rbf_explained.png)

Both methods pass through the nodes; they differ in between. On the right slope the old cubic bends away from the
truth, because it depends on the shape of one triangle. Both overshoot the peak, because no node sits on it: only
more nodes fix that. Redraw with `python scripts/explain_rbf.py`.

## 4. The other candidates

| Method | Idea | Outcome |
|---|---|---|
| Spherical-harmonic fit (`sh_fit.py`) | add up wave shapes that live on a whole sphere, the standard in antenna measurement | needs more nodes than RBF |
| Slepian fit (`slepian.py`) | the same waves, recombined so they live on the measured cap only | equal to the harmonic fit with the horizon ring; much better on wide patterns without it; RBF still ahead |
| Lobe+RBF (`lobe_rbf.py`) | first fit a single beam shape, then RBF on what is left | best when the antenna really has one clean beam, no gain otherwise; our own combination |

A linear method was removed as not a candidate. A Gaussian-process method was removed earlier: same family as RBF,
nothing gained.

## 5. How the methods are judged

The supervisor's recipe: take a synthetic antenna whose true pattern is known, sample it at the nodes in two
polarisations, give every node a random error, reconstruct, and compare with the truth. Repeat for more and more
nodes, with and without calibration. Script: `scripts/sweep_nodes.py`. Seven antennas stand for the kinds of shape:
short dipole and half-wave dipole (very wide), patch (wide), horn (30 degrees), narrow horn (20 degrees), array
(narrow with sidelobes), fan (narrow one way, wide the other).

The score is the RMS error in dB inside the main lobe. Figures: `docs/figures/nodes_<antenna>.png`.

## 6. What came out

Nodes needed for 1 dB error in the main lobe, with calibration:

| Antenna | Old cubic | RBF | Slepian | Lobe+RBF |
|---|---|---|---|---|
| dipole (short) | not reached | 10 | 103 | 20 |
| half-wave dipole | not reached | 11 | 101 | 26 |
| patch | 108 | 17 | 80 | 28 |
| horn | 40 | 30 | 72 | 10 |
| narrow horn | 62 | 53 | 163 | 35 |
| array, fan | not reached | not reached | not reached | not reached |

The numbers are where the mean error curve crosses 1 dB, interpolated between the tested node counts. Close to the target the answer is not sharp: at 30 nodes the horn's error is 1.00 dB with a spread of 0.14 dB over beam directions and random draws, so read every number as "about".

- RBF is the best general method; the old cubic needs several times more nodes.
- Without calibration nothing gets below about 1 dB, however many nodes.
- Antennas with sidelobes are beyond this dome: the sidelobes are narrower than any realistic node spacing.
- Three ideas from the literature were tested as options on RBF (smoothing matched to the node error, fitting
  linear power, fitting amplitude). None needs fewer nodes than plain RBF. Details in `Advisor.md`.

## 7. The advisor

The supervisor asked for a tool that turns antenna size and acceptable error into a number of nodes.

```
python scripts/advise_page.py        # it opens http://localhost:8050 in the browser
python scripts/advise.py --size-cm 3 --freq-ghz 28 --error 1   # the same in the terminal
```

It converts size to beamwidth (about 60 degrees divided by the size in wavelengths), reads the study's curves, and
prints the node count with and without calibration. The whole guideline as one figure:

![nodes needed against beamwidth](figures/guideline.png)

## 8. Where to read more

`Advisor.md` for the study and every tested variant, `method_comparison.md` for the metrics, the three
`literature_*.md` files for the papers behind the choices.

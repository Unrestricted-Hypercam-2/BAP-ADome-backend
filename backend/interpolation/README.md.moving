# backend/interpolation

The interpolation methods. All have the same signature, `method(theta, phi, values, q_theta, q_phi, **kw)`: measured
angles and dB values in, the pattern on the query grid out. `METHODS` in `__init__.py` is the table the comparison
scripts and charts iterate, in display order.

| File | Method | Role |
|---|---|---|
| `cubic_old.py` | The previous dome's method, ported from MATLAB | Baseline from the old project |
| `rbf.py` | Thin-plate-spline RBF on the unit sphere | The dome's default |
| `sh_fit.py` | Regularised spherical-harmonic fit | The antenna-measurement standard, full sphere |
| `slepian.py` | The harmonic fit in the basis adapted to a hemisphere | The standard, done right for a cap |
| `lobe_rbf.py` | A fitted cos^n lobe plus RBF on the residual | Our own adaptation; candidate |
| `_common.py` | The horizon ring and the pole rotation the methods share | |

To add a method: one file here with the same signature, one line in `METHODS`, one colour in `backend/plot.py`, and the
comparison scripts, tests and charts pick it up without further changes.

`rbf` takes two options tested in `docs/Advisor.md`: `domain` (fit dB, linear power or amplitude) and `noise_db`
(smooth the spline until it misses the samples by the known node error). Neither is on by default.

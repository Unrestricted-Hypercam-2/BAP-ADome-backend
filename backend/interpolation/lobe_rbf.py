# Lobe-residual RBF: fit a cos^n main lobe (direction, width, level) to the samples, then interpolate only what is
# left with the RBF. The lobe carries the peak and the beamwidth with four parameters that a few dozen samples pin
# down well, and it extrapolates sensibly past the last slot ring; the residual is small and smooth, where RBF works best.
import numpy as np
from scipy.optimize import least_squares

from backend.geom import angular_distance
from backend.interpolation.rbf import rbf


def _lobe(p, theta, phi, floor):  # cos^n lobe in dB, floored at the data's own floor so far-side nodes leave no residual step
    gamma = np.radians(angular_distance(theta, phi, p[0], p[1]))
    return np.maximum(p[2] + 10 * p[3] * np.log10(np.maximum(np.cos(gamma), 1e-6)), floor)


# Fit the lobe from a few starting directions (the strongest samples) and keep the best; robust loss so outliers do not steer it
def fit_lobe(theta, phi, values):
    theta, phi, values = (np.asarray(a, dtype=float) for a in (theta, phi, values))
    best = None
    for k in np.argsort(values)[::-1][:3]:
        r = least_squares(lambda p: _lobe(p, theta, phi, values.min()) - values, [theta[k], phi[k], values.max(), 5.0],
                          bounds=([0, -360, -80, 0], [90, 720, 20, 300]), loss="soft_l1", f_scale=2.0)
        if best is None or r.cost < best.cost:
            best = r
    return best.x


def lobe_rbf(theta, phi, values, q_theta, q_phi, pad_db=None, smoothing=0.0):
    theta, phi, values = (np.asarray(a, dtype=float) for a in (theta, phi, values))
    p, floor = fit_lobe(theta, phi, values), values.min()
    residual = rbf(theta, phi, values - _lobe(p, theta, phi, floor), q_theta, q_phi, pad_db=pad_db, smoothing=smoothing, domain="db")  # a difference in dB, not a level
    return _lobe(p, np.asarray(q_theta, dtype=float), np.asarray(q_phi, dtype=float), floor) + residual

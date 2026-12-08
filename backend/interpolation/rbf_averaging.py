# Thin-plate-spline RBF on the unit sphere that averages the node errors. It differs from rbf.py in two ways. Every node
# gets its own smoothing weight, proportional to its level in the fitted quantity, because a node error of a fixed
# number of dB is larger in absolute terms where the level is high. And the amount of smoothing is chosen from the
# readings alone with the unbiased predictive risk estimate (Mallows' Cp), from the node error that is assumed.
import numpy as np
from scipy.linalg import eigh, qr

from backend.geom import sph2cart
from backend.interpolation.rbf import NODE_ERROR_DB

DB_PER_DECADE = 40.0   # the fitted quantity is the root of the amplitude, as in rbf.py
WEIGHT_FLOOR_DB = -30.0  # below the peak: nodes lower than this all get the weight of this level
FLOOR_DB = -60.0       # below the peak: the lowest level the result is given
GRID = np.logspace(-8, 6, 57)  # candidate amounts of smoothing


def _xyz(theta, phi):
    return np.column_stack(sph2cart(np.ravel(theta).astype(float), np.ravel(phi).astype(float)))


def _tps(a, b):  # thin-plate spline r^2 ln r on the chord distance between directions
    r = np.sqrt(np.maximum(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1), 0))
    return np.where(r > 0, r * r * np.log(np.where(r > 0, r, 1)), 0.0)


# theta, phi, values: the nodes and their readings in dB; q_theta, q_phi: the directions asked for. noise_db: the error
# of a reading after its offset, in dB; 0 makes the spline pass through the readings
def rbf_averaging(theta, phi, values, q_theta, q_phi, noise_db=NODE_ERROR_DB, **_):
    values = np.asarray(values, float)
    X, Q = _xyz(theta, phi), _xyz(q_theta, q_phi)
    k, peak = DB_PER_DECADE, values.max()
    y, n = 10 ** ((values - peak) / k), len(values)
    s = np.maximum(y, 10 ** (WEIGHT_FLOOR_DB / k))
    s = s / np.sqrt(np.mean(s * s))          # smoothing weight per node
    K, P = _tps(X, X), np.column_stack([np.ones(n), X])
    Q2 = qr(P)[0][:, 4:]                     # what is left after the plane of the spline is taken out
    B, C = Q2.T @ K @ Q2, Q2.T @ (s[:, None] ** 2 * Q2)
    mu, V = eigh((B + B.T) / 2, (C + C.T) / 2)
    mu, z = np.maximum(mu, 0), V.T @ (Q2.T @ y)
    if noise_db:
        e = noise_db * np.log(10) / k * np.sqrt(np.mean(np.maximum(y, 10 ** (WEIGHT_FLOOR_DB / k)) ** 2))  # the node error in the fitted quantity, in the units of s
        risk = lambda lam: lam * lam * np.sum((z / (mu + lam)) ** 2) + 2 * e * e * np.sum(mu / (mu + lam))  # misfit + 2 e^2 x effective parameters
        lam = min(GRID, key=risk)
    else:
        lam = GRID[0]
    c = Q2 @ (V @ (z / (mu + lam)))
    d = np.linalg.lstsq(P, y - K @ c - lam * s * s * c, rcond=None)[0]
    out = _tps(Q, X) @ c + np.column_stack([np.ones(len(Q)), Q]) @ d
    return (peak + k * np.log10(np.maximum(out, 10 ** (FLOOR_DB / k)))).reshape(np.shape(q_theta))

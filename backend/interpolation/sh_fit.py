# Regularised least-squares fit of real spherical harmonics, the antenna-measurement standard for a full sphere.
import numpy as np
from scipy.special import sph_harm_y

from backend.interpolation._common import PAD_DB, _with_horizon_pad


# Real spherical harmonics up to degree L, one column per (l, m); also returns the degree of each column
def _sh_basis(theta, phi, L):
    t, p = np.radians(theta), np.radians(phi)
    cols, degrees = [], []
    for l in range(L + 1):
        for m in range(-l, l + 1):
            y = sph_harm_y(l, abs(m), t, p)
            cols.append(y.real if m == 0 else np.sqrt(2) * (y.real if m > 0 else y.imag))
            degrees.append(l)
    return np.column_stack(cols), np.array(degrees)


# Regularised least-squares spherical-harmonic fit, done in dB clipped at `floor`.
# Fitting linear power instead gives tiny absolute errors that are huge in dB, see README.
def sh_fit(theta, phi, values, q_theta, q_phi, L=6, reg=1e-3, pad_db=PAD_DB, floor=-40):  # ring on by default: without it the fit runs away near the horizon
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    y = np.maximum(values, floor) - floor  # shift so the l=0 term carries the floor level
    A, deg = _sh_basis(theta, phi, L)
    penalty = reg * deg * (deg + 1)  # Laplacian-style: l=0 free, higher degrees cost more
    coef = np.linalg.solve(A.T @ A + np.diag(penalty), A.T @ y)
    Aq, _ = _sh_basis(np.ravel(q_theta), np.ravel(q_phi), L)
    return (Aq @ coef + floor).reshape(np.shape(q_theta))

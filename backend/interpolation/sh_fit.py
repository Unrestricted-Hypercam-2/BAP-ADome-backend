# Regularised least-squares fit of real spherical harmonics, the antenna-measurement standard for a full sphere.
from functools import lru_cache

import numpy as np
from scipy.special import sph_harm_y

from backend.interpolation._common import PAD_DB, _with_horizon_pad
from backend.interpolation.rbf import DB_PER_DECADE, FLOOR_DB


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


# The basis on a query grid, kept: a study asks for the same grid and degree thousands of times
@lru_cache(maxsize=8)
def _query_basis(theta_bytes, phi_bytes, L):
    return _sh_basis(np.frombuffer(theta_bytes), np.frombuffer(phi_bytes), L)[0]


# Regularised least-squares spherical-harmonic fit, by default done in dB clipped at `floor`.
# Fitting linear power instead gives tiny absolute errors that are huge in dB, see README. domain: as for rbf, fit
# the dB values, the power, the amplitude or its root, each relative to the highest sample
def sh_fit(theta, phi, values, q_theta, q_phi, L=6, reg=1e-3, pad_db=PAD_DB, floor=-40, domain="db"):  # ring on by default: without it the fit runs away near the horizon
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    k, peak = DB_PER_DECADE[domain], values.max()
    y = np.maximum(values, floor) - floor if k is None else 10 ** ((values - peak) / k)  # in dB: shift so the l=0 term carries the floor level
    A, deg = _sh_basis(theta, phi, L)
    penalty = reg * deg * (deg + 1)  # Laplacian-style: l=0 free, higher degrees cost more
    coef = np.linalg.solve(A.T @ A + np.diag(penalty), A.T @ y)
    q_t, q_p = (np.ascontiguousarray(np.ravel(a), dtype=float) for a in (q_theta, q_phi))
    fit = _query_basis(q_t.tobytes(), q_p.tobytes(), L) @ coef
    out = fit + floor if k is None else peak + k * np.log10(np.maximum(fit, 10 ** (FLOOR_DB / k)))  # a fit that dips under zero has no dB value
    return out.reshape(np.shape(q_theta))

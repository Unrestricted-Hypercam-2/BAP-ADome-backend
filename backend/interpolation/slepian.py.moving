# Slepian fit: the spherical-harmonic fit done in the basis adapted to a cap. Slepian functions are the band-limited
# functions most concentrated in the measured region (Simons, Dahlen & Wieczorek, SIAM Review 2006); for a hemisphere
# about half of the (L+1)^2 harmonics are useful and the rest only fit noise, which is why the plain harmonic fit loses.
from functools import lru_cache

import numpy as np

from backend.interpolation._common import PAD_DB, _with_horizon_pad
from backend.interpolation.sh_fit import _sh_basis


# Slepian basis for the cap theta <= cap_deg, as columns in spherical-harmonic coefficient space, with their concentration
# eigenvalues; D = integral over the cap of Y Y^T by quadrature on a 1-degree grid, so conventions match _sh_basis exactly
@lru_cache(maxsize=None)
def _slepian_vectors(L, cap_deg):
    t = np.arange(0.5, cap_deg, 1.0)
    p = np.arange(0.5, 360, 1.0)
    T, P = np.meshgrid(t, p, indexing="ij")
    A, _ = _sh_basis(np.ravel(T), np.ravel(P), L)
    w = np.sin(np.radians(np.ravel(T))) * np.radians(1.0) ** 2
    D = (A * w[:, None]).T @ A
    lam, V = np.linalg.eigh(D)
    order = np.argsort(lam)[::-1]
    return lam[order], V[:, order]


# Fit all (L+1)^2 Slepian functions by regularised least squares in dB. Two penalties: the harmonic fit's degree
# penalty reg * l(l+1), rotated into the Slepian basis, which keeps the fit well posed where there are no samples, plus
# a concentration penalty reg_cap * (1 - lambda) / lambda that nearly switches off the functions living in the unseen
# half of the sphere. With reg_cap = 0 this is exactly sh_fit in another basis
def slepian(theta, phi, values, q_theta, q_phi, L=6, reg=1e-3, reg_cap=1e-2, cap_deg=110.0, pad_db=PAD_DB, floor=-40):
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    lam, V = _slepian_vectors(L, float(cap_deg))
    lam = np.clip(lam, 1e-6, 1)
    y = np.maximum(values, floor) - floor
    A, deg = _sh_basis(theta, phi, L)
    S = A @ V
    penalty = reg * V.T @ np.diag(deg * (deg + 1)) @ V + reg_cap * np.diag((1 - lam) / lam)
    coef = np.linalg.solve(S.T @ S + penalty, S.T @ y)
    Aq, _ = _sh_basis(np.ravel(q_theta), np.ravel(q_phi), L)
    return ((Aq @ V) @ coef + floor).reshape(np.shape(q_theta))

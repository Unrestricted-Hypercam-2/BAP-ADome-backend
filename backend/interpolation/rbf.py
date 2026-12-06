# Thin-plate-spline radial basis function on the unit sphere (chord distance), the dome's default method.
import numpy as np
from scipy.interpolate import RBFInterpolator

from backend.geom import sph2cart
from backend.interpolation._common import _with_horizon_pad

# The quantity the spline is fitted to, as the dB that make one decade of it. The root of the amplitude sits between dB,
# which dives at every null, and the amplitude, where the low levels are too small against the peak to be followed
DB_PER_DECADE = {"db": None, "power": 10.0, "amplitude": 20.0, "root_amplitude": 40.0}
FLOOR_DB = -60.0  # below the peak; a spline in power or amplitude can dip under zero, which has no dB value
NODE_ERROR_DB = 0.5  # what a node's reading is taken to be off by after its offset (the error between its two channels); our assumption until subgroup 2 has measured it


# Smoothing at which the spline misses the samples by noise_db RMS (Morozov's discrepancy principle, as in Hesse,
# Sloan & Womersley 2017): the misfit grows with the smoothing, so bisect on its logarithm
def _matched_smoothing(misfit, noise_db, lo=-8.0, hi=4.0):
    if misfit(10.0 ** hi) <= noise_db:
        return 10.0 ** hi
    for _ in range(14):  # 12 decades halved 14 times: the smoothing is found within 0.2 %
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if misfit(10.0 ** mid) < noise_db else (lo, mid)
    return 10.0 ** lo


# Thin-plate-spline RBF on the unit sphere (xyz space), no rotation trick needed. domain: fit the dB values, the
# linear power, the field amplitude or its square root; the root is the default, the best of the four on the antenna
# measures in the sampling study. noise_db: error per node in dB, NODE_ERROR_DB unless given; the spline is smoothed until it
# misses the samples by that much instead of passing through them. kernel: the building block, any name scipy's
# RBFInterpolator knows without a shape setting (thin_plate_spline, linear, cubic, quintic)
def rbf(theta, phi, values, q_theta, q_phi, pad_db=None, smoothing=0.0, domain="root_amplitude", noise_db=NODE_ERROR_DB, kernel="thin_plate_spline"):  # ring off by default: RBF extrapolates smoothly without it
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(sph2cart(theta, phi))
    qts = np.column_stack(sph2cart(np.ravel(q_theta), np.ravel(q_phi)))
    k, peak = DB_PER_DECADE[domain], values.max()
    y = values if k is None else 10 ** ((values - peak) / k)
    back = (lambda v: v) if k is None else (lambda v: peak + k * np.log10(np.maximum(v, 10 ** (FLOOR_DB / k))))
    fit = lambda s: RBFInterpolator(pts, y, kernel=kernel, smoothing=s)
    if noise_db:
        smoothing = _matched_smoothing(lambda s: np.sqrt(np.mean((back(fit(s)(pts)) - values) ** 2)), noise_db)
    return back(fit(smoothing)(qts)).reshape(np.shape(q_theta))

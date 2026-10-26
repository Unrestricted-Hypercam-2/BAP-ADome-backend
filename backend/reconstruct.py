import numpy as np
from scipy.interpolate import RBFInterpolator, griddata

from backend.geom import sph2cart

PAD_DB = -46  # level the old MATLAB code assumed on the horizon


# Regular (theta, phi) grid over the upper hemisphere as two 2D arrays
def hemisphere_grid(step=2):
    theta = np.arange(0, 90.001, step)
    phi = np.arange(0, 360.001, step)
    return np.meshgrid(theta, phi, indexing="ij")


# Add a ring of floor-level points on the horizon so the pattern closes off
def _with_horizon_pad(theta, phi, values, pad_db):
    theta, phi, values = (np.asarray(a, dtype=float) for a in (theta, phi, values))
    if pad_db is None:
        return theta, phi, values
    ring = np.arange(0, 360, 5.0)
    return (np.concatenate([theta, np.full(ring.size, 90.0)]),
            np.concatenate([phi, ring]),
            np.concatenate([values, np.full(ring.size, pad_db)]))


# Rotate so the old code's projection axis (-x) becomes the pole, return the new (theta, phi) in degrees
def _rotated_angles(theta, phi):
    x, y, z = (np.where(np.abs(v) < 1e-12, 0.0, v) for v in sph2cart(theta, phi))  # kill rounding noise at the pole
    xr, yr, zr = z, y, -x  # same axis swap as cart2angle(z, y, -x) in the MATLAB
    return np.degrees(np.arccos(np.clip(zr, -1, 1))), np.degrees(np.arctan2(yr, xr))


# Python version of the old MATLAB method: horizon padding, rotate away from the pole, cubic griddata
def cubic_old(theta, phi, values, q_theta, q_phi, pad_db=PAD_DB):
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(_rotated_angles(theta, phi))
    qts = np.column_stack(_rotated_angles(np.ravel(q_theta), np.ravel(q_phi)))
    out = griddata(pts, values, qts, method="cubic")
    gaps = np.isnan(out)  # queries outside the triangulated area
    if gaps.any():
        out[gaps] = griddata(pts, values, qts[gaps], method="nearest")
    return out.reshape(np.shape(q_theta))


# Thin-plate-spline RBF on the unit sphere (xyz space), no rotation trick needed
def rbf(theta, phi, values, q_theta, q_phi, pad_db=PAD_DB, smoothing=0.0):
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(sph2cart(theta, phi))
    qts = np.column_stack(sph2cart(np.ravel(q_theta), np.ravel(q_phi)))
    fit = RBFInterpolator(pts, values, kernel="thin_plate_spline", smoothing=smoothing)
    return fit(qts).reshape(np.shape(q_theta))


# Area-weighted RMS error in dB over theta <= theta_max, both patterns clipped to the plot floor
def rms_error_db(estimate, truth, theta, floor=-40, theta_max=90):
    w = np.sin(np.radians(theta)) * (theta <= theta_max)  # grid cells shrink towards the top
    d = np.maximum(estimate, floor) - np.maximum(truth, floor)
    return float(np.sqrt(np.sum(w * d**2) / np.sum(w)))

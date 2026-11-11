# Shared by the interpolation methods: the horizon ring of floor-level points and the pole-rotation trick of the old code.
import numpy as np

from backend.geom import angular_distance, sph2cart

PAD_DB = -46  # level the old MATLAB code assumed on the horizon


# Add a ring of floor-level points on the horizon so the pattern closes off
def _with_horizon_pad(theta, phi, values, pad_db):
    theta, phi, values = (np.asarray(a, dtype=float) for a in (theta, phi, values))
    if pad_db is None:
        return theta, phi, values
    ring = np.arange(0, 360, 5.0)
    gap = angular_distance(90.0, ring[:, None], theta[None, :], phi[None, :]).min(axis=1) >= 3  # only where no slot is
    ring = ring[gap]
    return (np.concatenate([theta, np.full(ring.size, 90.0)]),
            np.concatenate([phi, ring]),
            np.concatenate([values, np.full(ring.size, pad_db)]))


# Rotate so the old code's projection axis (-x) becomes the pole, return the new (theta, phi) in degrees
def _rotated_angles(theta, phi):
    x, y, z = (np.where(np.abs(v) < 1e-12, 0.0, v) for v in sph2cart(theta, phi))  # kill rounding noise at the pole
    xr, yr, zr = z, y, -x  # same axis swap as cart2angle(z, y, -x) in the MATLAB
    return np.degrees(np.arccos(np.clip(zr, -1, 1))), np.degrees(np.arctan2(yr, xr))

# The previous dome's method, ported from MATLAB: horizon ring, rotate the pole away, scipy cubic griddata.
import numpy as np
from scipy.interpolate import griddata

from dome.interpolation._common import PAD_DB, _rotated_angles, _with_horizon_pad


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

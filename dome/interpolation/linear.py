# The naive baseline: the old cubic's triangulation with linear patches instead of cubic ones. Here to show what
# interpolation choice is worth; not a candidate for the dome.
import numpy as np
from scipy.interpolate import griddata

from dome.interpolation._common import PAD_DB, _rotated_angles, _with_horizon_pad


def linear(theta, phi, values, q_theta, q_phi, pad_db=PAD_DB):
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(_rotated_angles(theta, phi))
    qts = np.column_stack(_rotated_angles(np.ravel(q_theta), np.ravel(q_phi)))
    out = griddata(pts, values, qts, method="linear")
    gaps = np.isnan(out)  # queries outside the triangulated area
    if gaps.any():
        out[gaps] = griddata(pts, values, qts[gaps], method="nearest")
    return out.reshape(np.shape(q_theta))

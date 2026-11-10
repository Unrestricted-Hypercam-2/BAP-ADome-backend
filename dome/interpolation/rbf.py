# Thin-plate-spline radial basis function on the unit sphere (chord distance), the dome's default method.
import numpy as np
from scipy.interpolate import RBFInterpolator

from dome.geom import sph2cart
from dome.interpolation._common import _with_horizon_pad


# Thin-plate-spline RBF on the unit sphere (xyz space), no rotation trick needed
def rbf(theta, phi, values, q_theta, q_phi, pad_db=None, smoothing=0.0):  # ring off by default: RBF extrapolates smoothly without it
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(sph2cart(theta, phi))
    qts = np.column_stack(sph2cart(np.ravel(q_theta), np.ravel(q_phi)))
    fit = RBFInterpolator(pts, values, kernel="thin_plate_spline", smoothing=smoothing)
    return fit(qts).reshape(np.shape(q_theta))

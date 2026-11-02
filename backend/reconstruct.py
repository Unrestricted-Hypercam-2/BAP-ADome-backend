# Pattern reconstruction from the sampled points: four interpolation methods (old MATLAB cubic, Stripy cubic, RBF,
# spherical-harmonic fit) that all share the same call signature, plus the error metrics used to compare them.
import numpy as np
from scipy.interpolate import RBFInterpolator, griddata
from scipy.special import sph_harm_y

from backend.geom import angular_distance, sph2cart

try:
    import stripy
except ImportError:  # optional: PyPI has no working Windows wheel; only the Stripy cubic method needs it
    stripy = None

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
def rbf(theta, phi, values, q_theta, q_phi, pad_db=None, smoothing=0.0):  # ring off by default: RBF extrapolates smoothly without it
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(sph2cart(theta, phi))
    qts = np.column_stack(sph2cart(np.ravel(q_theta), np.ravel(q_phi)))
    fit = RBFInterpolator(pts, values, kernel="thin_plate_spline", smoothing=smoothing)
    return fit(qts).reshape(np.shape(q_theta))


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


# Renka's C1 cubic on a Delaunay triangulation of the sphere itself (Stripy), so no rotation trick is needed
def stripy_cubic(theta, phi, values, q_theta, q_phi, pad_db=PAD_DB, grad_max_db_per_deg=1.0):  # ring on by default: outside the data hull Stripy extrapolates wildly
    if stripy is None:
        raise ImportError("stripy is not installed, see README")
    theta, phi, values = _with_horizon_pad(theta, phi, values, pad_db)
    pts = np.column_stack(sph2cart(theta, phi))
    k = 2 + np.argmax(np.abs(np.cross(pts[0], pts[1]) @ pts[2:].T))  # stripy refuses if its first 3 points share a great circle
    order = np.arange(len(pts)); order[[2, k]] = order[[k, 2]]
    tri = stripy.sTriangulation(np.radians(phi[order]), np.radians(90 - theta[order]), permute=False)  # stripy wants lon, lat
    g = np.asarray(tri.gradient_xyz(values[order]))
    g *= np.minimum(1, grad_max_db_per_deg * 57.3 / np.maximum(np.linalg.norm(g, axis=0), 1e-9))  # shortcut: Renka's slope estimate makes the cubic swing by hundreds of dB on sliver triangles (dense ring next to few slots); capped, revisit if sharp beams need steeper slopes
    out, _ = tri.interpolate_cubic(np.radians(np.ravel(q_phi)), np.radians(90 - np.ravel(q_theta)), values[order], grad=g)
    return out.astype(float).reshape(np.shape(q_theta))


METHODS = {"Old cubic": cubic_old, **({"Stripy cubic": stripy_cubic} if stripy else {}), "RBF": rbf, "SH fit": sh_fit}


# Area-weighted RMS error in dB over theta <= theta_max, both patterns clipped to the plot floor
def rms_error_db(estimate, truth, theta, floor=-40, theta_max=90):
    w = np.sin(np.radians(theta)) * (theta <= theta_max)  # grid cells shrink towards the top
    d = np.maximum(estimate, floor) - np.maximum(truth, floor)
    return float(np.sqrt(np.sum(w * d**2) / np.sum(w)))


# Same, but in linear power with the peak at 1: a 1 dB miss on the main lobe outweighs 10 dB in a null
def rms_error_lin(estimate, truth, theta, theta_max=90):
    w = np.sin(np.radians(theta)) * (theta <= theta_max)
    d = 10 ** (np.asarray(estimate) / 10) - 10 ** (np.asarray(truth) / 10)
    return float(np.sqrt(np.sum(w * d**2) / np.sum(w)))


# How far (degrees) and how much (dB) the reconstructed peak is off from the true one
def peak_error(estimate, truth, theta, phi):
    i, j = np.unravel_index(np.argmax(estimate), np.shape(estimate))
    k, l = np.unravel_index(np.argmax(truth), np.shape(truth))
    angle = angular_distance(theta[i, j], phi[i, j], theta[k, l], phi[k, l])
    return float(angle), float(estimate[i, j] - truth[k, l])


# Leave-one-out misses: each sample predicted from all the others, estimate minus measured in dB, both clipped at
# `floor` like rms_error_db. Needs no true pattern, so it also scores real frames
def loo_misses(method, theta, phi, values, floor=-40, **kw):
    theta, phi, values = (np.asarray(a, dtype=float) for a in (theta, phi, values))
    out = np.empty(values.size)
    for i in range(values.size):
        keep = np.arange(values.size) != i
        est = np.ravel(method(theta[keep], phi[keep], values[keep], theta[i:i + 1], phi[i:i + 1], **kw))[0]
        out[i] = max(est, floor) - max(values[i], floor)
    return out


# Solid angle (sr) of every cell of a regular (theta, phi) grid
def _cell_area(theta, phi):
    dt, dp = np.radians(theta[1, 0] - theta[0, 0]), np.radians(phi[0, 1] - phi[0, 0])
    area = np.sin(np.radians(theta)) * dt * dp
    if np.isclose(phi[0, -1] - phi[0, 0], 360):
        area[:, -1] = 0  # the phi = 360 column repeats phi = 0
    return area


# Equivalent half-power beamwidth in degrees: the solid angle within `drop_db` of the peak, expressed as a cone
def beamwidth_deg(z, theta, phi, drop_db=3):
    cap = np.sum(_cell_area(theta, phi) * (z >= z.max() - drop_db))
    return float(2 * np.degrees(np.arccos(1 - cap / (2 * np.pi))))


# Sidelobe error in dB: highest level outside the true main lobe, estimate minus truth. The main lobe reaches to the
# nearest grid cell that is `rel_db` below the true peak; nan when the truth never drops that far
def sidelobe_error(estimate, truth, theta, phi, rel_db=-20, floor=-40):
    k, l = np.unravel_index(np.argmax(truth), np.shape(truth))
    below = truth < truth[k, l] + rel_db
    if not below.any():
        return float("nan")
    dist = angular_distance(theta, phi, theta[k, l], phi[k, l])
    outside = dist >= dist[below].min()
    return float(np.maximum(estimate[outside], floor).max() - np.maximum(truth[outside], floor).max())

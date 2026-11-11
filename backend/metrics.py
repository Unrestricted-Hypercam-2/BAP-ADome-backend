# The evaluation grid, the error metrics and leave-one-out; the methods themselves live one per file in backend/interpolation.
import numpy as np

from backend.geom import angular_distance
from backend.interpolation import METHODS, PAD_DB, cubic_old, lobe_rbf, rbf, sh_fit, slepian  # re-exported for the scripts and tests


# Regular (theta, phi) grid over the upper hemisphere as two 2D arrays
def hemisphere_grid(step=2):
    theta = np.arange(0, 90.001, step)
    phi = np.arange(0, 360.001, step)
    return np.meshgrid(theta, phi, indexing="ij")


# Area-weighted RMS error in dB over theta <= theta_max, both patterns clipped to the plot floor; with `above_db`
# only where the true pattern is within that many dB of its peak, i.e. the main lobe
def rms_error_db(estimate, truth, theta, floor=-40, theta_max=90, above_db=None):
    w = np.sin(np.radians(theta)) * (theta <= theta_max)  # grid cells shrink towards the top
    if above_db is not None:
        w = w * (truth >= np.max(truth) - above_db)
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

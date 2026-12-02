# The evaluation grid, the error metrics and leave-one-out; the methods themselves live one per file in backend/interpolation.
import numpy as np

from backend.geom import angular_distance, cart2sph, sph2cart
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


# Normalised mean square error in dB, linear first and then dB: the squared difference of the two field amplitudes,
# area-weighted over theta <= theta_max, divided by that of the true pattern itself. 0 dB = an error as large as the pattern
def nmse_db(estimate, truth, theta, theta_max=90):
    w = np.sin(np.radians(theta)) * (theta <= theta_max)
    a, b = 10 ** (np.asarray(estimate) / 20), 10 ** (np.asarray(truth) / 20)  # amplitudes; a null adds next to nothing, so no floor is needed
    with np.errstate(divide="ignore"):
        return float(10 * np.log10(np.sum(w * (a - b) ** 2) / np.sum(w * b**2)))


# The same two errors with the true power as weight (times the cell area), so an error counts by how much power is
# where it is made and a null or the floor counts for next to nothing: the RMS of the dB error, and the RMS error in
# linear power in dB re peak. No floor and no main-lobe limit are needed
def weighted_errors(estimate, truth, theta, theta_max=90):
    p = 10 ** (np.asarray(truth) / 10)
    w = np.sin(np.radians(theta)) * (theta <= theta_max) * p
    with np.errstate(divide="ignore"):
        return (float(np.sqrt(np.sum(w * (estimate - truth) ** 2) / np.sum(w))),
                float(5 * np.log10(np.sum(w * (10 ** (np.asarray(estimate) / 10) - p) ** 2) / np.sum(w))))


# The integrated errors of one reconstruction, each pattern relative to its own peak: they compare the shapes, and a
# level that is off as a whole is no error here (peak_error carries it). RMS in dB over the dome to theta_max and over
# the main lobe (within 20 dB of the true peak), the RMS error in linear power in dB re peak, the normalised MSE, and
# the two power-weighted errors
def shape_errors(estimate, truth, theta, theta_max=90):
    est, tru = estimate - np.max(estimate), truth - np.max(truth)
    with np.errstate(divide="ignore"):
        level = float(10 * np.log10(rms_error_lin(est, tru, theta, theta_max)))
    weighted, level_w = weighted_errors(est, tru, theta, theta_max)
    return {"rms": rms_error_db(est, tru, theta, theta_max=theta_max), "lobe": rms_error_db(est, tru, theta, theta_max=theta_max, above_db=20),
            "level": level, "nmse": nmse_db(est, tru, theta, theta_max), "weighted": weighted, "level_w": level_w}


# How far (degrees) and how much (dB) the reconstructed peak is off from the true one
def peak_error(estimate, truth, theta, phi):
    i, j = np.unravel_index(np.argmax(estimate), np.shape(estimate))
    k, l = np.unravel_index(np.argmax(truth), np.shape(truth))
    angle = angular_distance(theta[i, j], phi[i, j], theta[k, l], phi[k, l])
    return float(angle), float(estimate[i, j] - truth[k, l])


# Beam direction (theta, phi in degrees): the centre of the region within `drop_db` of the peak, weighted by solid angle.
# The single highest cell wanders over the flat top of a beam with every node error; the centre of the half-power region does not
def beam_direction(z, theta, phi, drop_db=3):
    w = _cell_area(theta, phi) * (z >= np.max(z) - drop_db)
    x, y, up = sph2cart(theta, phi)
    t, p = cart2sph(np.sum(w * x), np.sum(w * y), np.sum(w * up))
    return float(t), float(p)


# Pointing error in degrees: the angle between the beam directions of the reconstruction and of the true pattern
def pointing_error(estimate, truth, theta, phi):
    return float(angular_distance(*beam_direction(estimate, theta, phi), *beam_direction(truth, theta, phi)))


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


# Main lobe as a mask over the grid: every cell reached from the peak without ever going uphill. Nulls and the floor
# between the lobes belong to it, the sidelobes themselves do not, because reaching one means climbing again
def main_lobe(z, theta, phi):
    ring = bool(np.isclose(phi[0, -1] - phi[0, 0], 360))  # the phi = 360 column repeats phi = 0
    v = z[:, :-1] if ring else z
    lobe = np.zeros(v.shape, bool)
    lobe[np.unravel_index(np.argmax(v), v.shape)] = True
    while True:
        level = np.pad(np.where(lobe, v, -np.inf), 1, constant_values=-np.inf)  # level of the lobe cells, with a border that never lets anything in
        if ring:
            level[:, 0], level[:, -1] = level[:, -2], level[:, 1]
        if theta[0, 0] == 0 and lobe[0].any():  # the top row is one point
            lobe[0] = True
            level[1, :] = v[0, 0]
        grow = ~lobe & (v <= np.max([level[:-2, 1:-1], level[2:, 1:-1], level[1:-1, :-2], level[1:-1, 2:]], axis=0))
        if not grow.any():
            return np.column_stack([lobe, lobe[:, 0]]) if ring else lobe
        lobe |= grow


# Sidelobe level in dB relative to the peak: the highest level outside the main lobe, up to theta_max; nan without sidelobes
def sidelobe_level(z, lobe, theta, theta_max=90):
    beside = ~lobe & (theta <= theta_max)
    return float(z[beside].max() - z.max()) if beside.any() else float("nan")


# Sidelobe level error in dB: the sidelobe level of the reconstruction minus that of the true pattern, both taken
# outside the true main lobe and each relative to its own peak; nan when the true pattern has no sidelobes
def sidelobe_level_error(estimate, truth, theta, phi, theta_max=90):
    lobe = main_lobe(truth, theta, phi)
    return sidelobe_level(estimate, lobe, theta, theta_max) - sidelobe_level(truth, lobe, theta, theta_max)


# Angle from the top, in degrees, of the first sidelobe along the cut at azimuth phi: the first peak after the first
# null. pattern is a callable (theta, phi) -> dB with its beam at the top; nan when the cut never climbs again
def first_sidelobe_deg(pattern, phi, theta_max=90, step=0.25):
    t = np.arange(0, theta_max + step / 2, step)
    z = np.asarray(pattern(t, np.full_like(t, phi)), dtype=float)
    rising = np.where(np.diff(z) > 0)[0]  # the first step uphill is the null
    if not len(rising):
        return float("nan")
    falling = np.where(np.diff(z[rising[0]:]) < 0)[0]
    return float(t[rising[0] + falling[0]] if len(falling) else t[-1])


# Null depth in dB below the peak along the cut at azimuth phi: the lowest level between the beam at the top and the
# first sidelobe at `theta_sidelobe`, an angle taken from the true pattern so that truth and reconstruction are read
# over the same stretch. A reconstruction that fills the null in gives a number closer to zero
def null_depth(pattern, phi, theta_sidelobe, step=0.25):
    t = np.arange(0, theta_sidelobe + step / 2, step)
    z = np.asarray(pattern(t, np.full_like(t, phi)), dtype=float)
    return float(z.min() - z.max())

# Synthetic data for testing without hardware: the test antennas (ANTENNAS, patterns computed by MATLAB; FORMULAS, our
# own formulas beside them), frames in the hub's format from any pattern, and synthetic slot layouts for the node-count sweeps.
from pathlib import Path

import numpy as np
from scipy.special import j1

from backend.detector import ADC_MAX, V_PER_DB, VREF, dbm_to_counts
from backend.geom import angular_distance, cart2sph, sph2cart

FLOOR_DB = -60
POL_SPLIT = 0.8       # fraction of the power seen by antenna 1


# Gain in dB of a cos^n beam pointing at (theta0, phi0), relative to its peak
def beam_db(theta, phi, theta0=0, phi0=0, n=20):
    gamma = np.radians(angular_distance(theta, phi, theta0, phi0))
    lin = np.clip(np.cos(gamma), 0, None) ** n  # no radiation behind the beam
    return np.maximum(10 * np.log10(lin + 1e-12), FLOOR_DB)


# Circular-aperture (Airy) pattern in dB: main lobe plus sidelobes (first one -17.6 dB before the cos obliquity
# factor); ka sets the beamwidth
def airy_db(theta, phi, theta0=0, phi0=0, ka=10):
    gamma = np.radians(angular_distance(theta, phi, theta0, phi0))
    x = ka * np.sin(gamma)
    lin = np.where(x < 1e-9, 1.0, (2 * j1(x) / np.where(x < 1e-9, 1.0, x)) ** 2)
    lin = lin * np.clip(np.cos(gamma), 0, None)  # obliquity: tapers to zero at 90 degrees, nothing behind the beam
    return np.maximum(10 * np.log10(lin + 1e-12), FLOOR_DB)


# Dipole doughnut: null along the axis, 0 dB all round the perpendicular plane. Short (Hertzian) dipole sin(gamma) of
# the angle from the axis, 90 degrees wide in the E plane; half-wave dipole cos(pi/2 cos gamma) / sin gamma, the usual
# real antenna, 78 degrees. Default axis horizontal, so the dome sees a broad lobe at the zenith and two nulls at the horizon
def dipole_db(theta, phi, axis_theta=90, axis_phi=0, half_wave=False):
    gamma = np.radians(angular_distance(theta, phi, axis_theta, axis_phi))
    s = np.abs(np.sin(gamma)) + 1e-12
    lin = np.cos(np.pi / 2 * np.cos(gamma)) / s if half_wave else s
    return np.maximum(20 * np.log10(lin), FLOOR_DB)


# Uniform planar array of nx by ny elements at half-wave spacing steered to (theta0, phi0), times a cos(theta) element
# factor; first sidelobes at -13 dB. nx != ny gives a fan beam, narrow in one plane and wide in the other
def array_db(theta, phi, theta0=0, phi0=0, nx=8, ny=8, spacing=0.5):
    t, p, t0, p0 = (np.radians(np.asarray(a, dtype=float)) for a in (theta, phi, theta0, phi0))
    u, v = np.sin(t) * np.cos(p) - np.sin(t0) * np.cos(p0), np.sin(t) * np.sin(p) - np.sin(t0) * np.sin(p0)

    def factor(n, w):
        psi = np.pi * spacing * w  # half the phase step between elements
        return np.where(np.abs(np.sin(psi)) < 1e-9, 1.0, np.sin(n * psi) / (n * np.sin(np.where(np.abs(np.sin(psi)) < 1e-9, 1.0, psi))))

    lin = (factor(nx, u) * factor(ny, v)) ** 2 * np.clip(np.cos(t), 0, None) / np.cos(t0)  # 0 dB at the steering direction
    return np.maximum(10 * np.log10(lin + 1e-12), FLOOR_DB)


# Direction (theta, phi) expressed in the frame of an antenna whose boresight points at (theta0, phi0): the local
# angle from boresight and the local azimuth, by rotating the direction vectors with the boresight back to the zenith
def _local_angles(theta, phi, theta0, phi0):
    t, p, t0, p0 = (np.radians(np.asarray(a, dtype=float)) for a in (theta, phi, theta0, phi0))
    x, y, z = np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)
    ax, ay = -np.sin(p0), np.cos(p0)  # rotation axis in the horizontal plane, perpendicular to the boresight azimuth
    c, s_ = np.cos(-t0), np.sin(-t0)  # Rodrigues rotation by -theta0 about that axis brings the boresight to z
    dot = ax * x + ay * y
    xr = x * c + (ay * z) * s_ + ax * dot * (1 - c)
    yr = y * c + (-ax * z) * s_ + ay * dot * (1 - c)
    zr = z * c + (ax * y - ay * x) * s_
    return np.degrees(np.arccos(np.clip(zr, -1, 1))), np.degrees(np.arctan2(yr, xr))


# Rectangular microstrip patch (dominant mode, Balanis): two radiating slots of width w a length l apart, in
# wavelengths, with the cos phi / cos theta sin phi polarisation factors and a smooth back lobe; about 60 degrees
# wide. Not a cos^n shape
def patch_db(theta, phi, theta0=0, phi0=0, w=0.5, l=0.49):
    t, p = _local_angles(theta, phi, theta0, phi0)
    t, p = np.radians(t), np.radians(p)
    z = np.pi * w * np.sin(t) * np.sin(p)
    slot = np.where(np.abs(z) < 1e-9, 1.0, np.sin(np.where(np.abs(z) < 1e-9, 1.0, z)) / np.where(np.abs(z) < 1e-9, 1.0, z))
    pair = np.cos(np.pi * l * np.sin(t) * np.cos(p))
    lin = (np.cos(p) ** 2 + (np.cos(t) * np.sin(p)) ** 2) * (slot * pair) ** 2 * ((1 + np.cos(t)) / 2) ** 2  # obliquity taper: a finite ground plane leaks a -12 dB back lobe instead of a cliff
    return np.maximum(10 * np.log10(lin + 1e-12), FLOOR_DB)


# Our own formulas for the antenna types, each (theta, phi, theta0, phi0) -> dB with the peak at 0 dB. The study takes its
# patterns from MATLAB (ANTENNAS, at the end of this file); these stay as a second implementation: the arrays are checked
# against MATLAB in the tests, and they stand in for an array steered to a direction MATLAB did not compute
FORMULAS = {
    "dipole": lambda t, p, t0, p0: dipole_db(t, p, 90, p0),
    "half_wave_dipole": lambda t, p, t0, p0: dipole_db(t, p, 90, p0, half_wave=True),
    "patch": lambda t, p, t0, p0: patch_db(t, p, t0, p0),
    "horn": lambda t, p, t0, p0: beam_db(t, p, t0, p0, 20),
    "narrow_horn": lambda t, p, t0, p0: beam_db(t, p, t0, p0, 45),
    "array_3x3": lambda t, p, t0, p0: array_db(t, p, t0, p0, 3, 3),  # 14.5 dB gain, 35 degree beam
    "array_4x4": lambda t, p, t0, p0: array_db(t, p, t0, p0, 4, 4),  # 17 dB, 26 degrees
    "array_5x5": lambda t, p, t0, p0: array_db(t, p, t0, p0, 5, 5),  # 19 dB, 21 degrees
    "array_6x6": lambda t, p, t0, p0: array_db(t, p, t0, p0, 6, 6),  # 20.5 dB, 17 degrees
    "array": lambda t, p, t0, p0: array_db(t, p, t0, p0, 8, 8),      # 23 dB, 13 degrees
    "array_10x10": lambda t, p, t0, p0: array_db(t, p, t0, p0, 10, 10),  # 25 dB, 10 degrees
    "array_12x12": lambda t, p, t0, p0: array_db(t, p, t0, p0, 12, 12),  # 26.5 dB, 8 degrees
    "fan": lambda t, p, t0, p0: array_db(t, p, t0, p0, 8, 2),
}
SIDELOBES = ("array_3x3", "array_4x4", "array_5x5", "array_6x6", "array", "array_10x10", "array_12x12", "fan")  # the arrays: a beam with a regular set of sidelobes; the others are a single beam or a doughnut
UNEVEN = ("dipole", "waveguide", "vivaldi", "fan")  # much wider in one plane than in the other, so one beamwidth says little: studied, but no reference for the guideline


# Random detector errors for a slot table: one gain error per node (what calibration removes) and a smaller one per
# channel (the within-node asymmetry we accept), both in dB, reproducible from the seed
def draw_node_errors(positions, node_db=2.0, channel_db=0.5, seed=0, per_slot=False):  # per_slot: a node's errors depend on its slot only, not on which others are filled
    if per_slot:
        node = {p: float(np.random.default_rng([seed, p]).normal(0, node_db)) for p in positions}
        chan = {p: tuple(float(x) for x in np.random.default_rng([seed, p, 1]).normal(0, channel_db, 2)) for p in positions}
        return node, chan
    rng = np.random.default_rng(seed)
    node = {p: float(rng.normal(0, node_db)) for p in positions}
    chan = {p: tuple(float(x) for x in rng.normal(0, channel_db, 2)) for p in positions}
    return node, chan


# Build measurement_data in Tytus' format: {pogo_id: {"pogo_ID", "node_ID", "antenna_1_avg", ...}}
def synthetic_frame(positions, theta0=0, phi0=0, n=20, peak_dbm=0, noise_db=0.3, missing=(), seed=0, active=None, pattern=None,
                     node_offsets=None, channel_offsets=None, pol_split=POL_SPLIT):  # {pogo_id: dB} per node, {pogo_id: (dB, dB)} per channel, see draw_node_errors
    rng = np.random.default_rng(seed)
    if pattern is None:
        pattern = lambda t, p: beam_db(t, p, theta0, phi0, n)  # default: cos^n beam; any (theta, phi) -> dB works
    pol_db = 10 * np.log10([pol_split, 1 - pol_split])  # how the power splits over the node's two antennas
    data = {}
    for node_id, (pogo_id, (theta, phi)) in enumerate(positions.items(), start=1):
        if pogo_id in missing or (active is not None and pogo_id not in active):  # silent node, or absorber slot
            continue
        gain = pattern(theta, phi)
        dbm = (peak_dbm + gain + pol_db + rng.normal(0, noise_db, 2) + (node_offsets or {}).get(pogo_id, 0)
               + np.asarray((channel_offsets or {}).get(pogo_id, (0.0, 0.0))))  # one value per antenna
        counts = np.rint(dbm_to_counts(dbm)).astype(int)
        std_dev = int(round(3 * noise_db * V_PER_DB / VREF * ADC_MAX))
        data[pogo_id] = {
            "pogo_ID": pogo_id,
            "node_ID": node_id,
            "antenna_1_avg": int(counts[0]),
            "antenna_2_avg": int(counts[1]),
            "antenna_1_std_dev": std_dev,
            "antenna_2_std_dev": std_dev,
        }
    return data


# Synthetic slot layouts for the node-count sweeps: a 200-slot candidate grid and uniform / beam-centred subsets of it
# n candidate slots evenly spread over theta <= theta_max (Fibonacci spiral on the cap), ids 1..n
def candidate_grid(n=200, theta_max=90):
    i = np.arange(n) + 0.5
    z = 1 - (1 - np.cos(np.radians(theta_max))) * i / n  # equal-area steps in cos(theta)
    theta = np.degrees(np.arccos(z))
    phi = np.degrees(i * np.pi * (3 - np.sqrt(5))) % 360  # golden angle
    return {k + 1: (float(t), float(p)) for k, (t, p) in enumerate(zip(theta, phi))}


# Angular distance matrix (degrees) between all slots, in table order
def _distances(positions):
    th = np.array([t for t, _ in positions.values()])
    ph = np.array([p for _, p in positions.values()])
    return angular_distance(th[:, None], ph[:, None], th[None, :], ph[None, :])


# k slots as evenly spread as possible: start at the top, then always add the slot farthest from the chosen ones.
# With a seed it starts from a random slot instead, which gives another, equally even selection
def uniform_subset(positions, k, seed=None):
    ids = list(positions)
    d = _distances(positions)
    chosen = [int(np.argmin([t for t, _ in positions.values()])) if seed is None else int(np.random.default_rng(seed).integers(len(ids)))]  # slot closest to theta = 0
    nearest = d[chosen[0]].copy()
    while len(chosen) < k:
        nxt = int(np.argmax(nearest))
        chosen.append(nxt)
        nearest = np.minimum(nearest, d[nxt])
    return {ids[i] for i in chosen}


# The same slots, each moved by a random small angle in a random direction: where the nodes really sit when they are
# mounted `rms_deg` off (RMS angle between the true and the tabled position). Reproducible from the seed
def displaced(positions, rms_deg, seed=0):
    if not rms_deg:
        return dict(positions)
    rng = np.random.default_rng(seed)
    out = {}
    for k, (theta, phi) in positions.items():
        p = np.array(sph2cart(theta, phi))
        step = rng.normal(0, np.radians(rms_deg) / np.sqrt(2), 3)   # sqrt(2): two directions on the surface share the RMS
        step -= step @ p * p                                          # keep only the part along the surface
        t, f = cart2sph(*(p + step))[:2]
        out[k] = (float(t), float(f) % 360)
    return out


# k slots, a fraction of them the nearest to (theta0, phi0), the rest spread over what is left
def nonuniform_subset(positions, k, theta0, phi0, dense_fraction=0.6):
    ids = list(positions)
    dist = np.array([angular_distance(t, p, theta0, phi0) for t, p in positions.values()])
    dense = [ids[i] for i in np.argsort(dist)[: int(round(dense_fraction * k))]]
    rest = {p: positions[p] for p in ids if p not in dense}
    return set(dense) | uniform_subset(rest, k - len(dense))


# The test antennas computed by MATLAB's antenna toolboxes (scripts/reference_patterns.m): a truth we did not write
# ourselves. {name: pattern}, each (theta, phi, theta0, phi0) -> dB relative to its peak like the entries of ANTENNAS,
# read from the file's azimuth-elevation tables by linear interpolation. An array is steered electronically, so it only
# has the beam directions MATLAB computed; the other antennas are turned to (theta0, phi0)
def reference_patterns(path="config/dome_reference_patterns.mat"):
    from scipy.interpolate import RegularGridInterpolator
    from scipy.io import loadmat
    mat = loadmat(path)
    az, el = mat["az"].ravel().astype(float), mat["el"].ravel().astype(float)
    directions = [tuple(d) for d in mat["directions"]]
    along_x = ("horn", "small_horn", "waveguide", "vivaldi", "dipole")  # MATLAB draws these along x (the dipole along z): turned so that they point at the top

    def table(values):  # rows are elevation, columns azimuth
        return RegularGridInterpolator((el, az), np.maximum(values - values.max(), FLOOR_DB).astype(float))

    def read(tab, theta, phi, turn=False):
        x, y, z = sph2cart(theta, phi)
        if turn:
            x, z = z, -x  # the dome's z axis is the antenna's x axis
        return tab((np.degrees(np.arcsin(np.clip(z, -1, 1))), np.degrees(np.arctan2(y, x))))

    def array(key):
        tabs = {d: table(mat[key][:, :, i]) for i, d in enumerate(directions)}
        def pattern(theta, phi, theta0=0, phi0=0):
            if (theta0, phi0) not in tabs:
                raise ValueError(f"{key} was not computed for the beam at theta {theta0}, phi {phi0}; add it to scripts/reference_patterns.m")
            return read(tabs[(theta0, phi0)], theta, phi)
        return pattern

    def single(key):
        tab = table(mat[key])
        return lambda theta, phi, theta0=0, phi0=0: read(tab, *_local_angles(theta, phi, theta0, phi0), turn=key in along_x)

    return {k: (array if mat[k].ndim == 3 else single)(k) for k in mat if not k.startswith("__") and k not in ("fc", "az", "el", "directions")}


# The antenna types of the study, each (theta, phi, theta0, phi0) -> dB with the peak at 0 dB, all computed by MATLAB:
# a dipole lying flat (doughnut), an open waveguide, a Vivaldi, a patch, a corner reflector, a small horn and a horn, a
# dish, square arrays from 3 x 3 to 12 x 12 elements and a fan beam from an 8 x 2 array. Widest first, then the arrays
def _study_antennas():
    ref = reference_patterns(Path(__file__).parent.parent / "config" / "dome_reference_patterns.mat")

    def array(name):  # MATLAB's table where it has the beam direction, our formula (the same to 0.1 dB) elsewhere
        def pattern(t, p, t0=0, p0=0):
            try:
                return ref[name](t, p, t0, p0)
            except ValueError:
                return FORMULAS[name](t, p, t0, p0)
        return pattern

    out = {"dipole": lambda t, p, t0=0, p0=0: ref["dipole"](t, np.asarray(p, dtype=float) - p0)}  # stays flat, turned about the vertical only
    out.update({n: ref[n] for n in ("waveguide", "vivaldi", "patch", "corner_reflector", "small_horn", "horn", "dish")})
    out.update({n: array(n) for n in SIDELOBES})
    return out


ANTENNAS = _study_antennas()

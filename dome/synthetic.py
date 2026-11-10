# Synthetic data for testing without hardware: test beam shapes (cos^n, Airy), a generator that produces
# measurement frames in the hub's format from any pattern, and synthetic slot layouts for the node-count sweeps.
import numpy as np
from scipy.special import j1

from dome.detector import ADC_MAX, V_PER_DB, VREF, dbm_to_counts
from dome.geom import angular_distance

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


# Build measurement_data in Tytus' format: {pogo_id: {"pogo_ID", "node_ID", "antenna_1_avg", ...}}
def synthetic_frame(positions, theta0=0, phi0=0, n=20, peak_dbm=0, noise_db=0.3, missing=(), seed=0, active=None, pattern=None,
                     node_offsets=None):  # node_offsets: {pogo_id: dB} gain error of that node's detector, what calibration must remove
    rng = np.random.default_rng(seed)
    if pattern is None:
        pattern = lambda t, p: beam_db(t, p, theta0, phi0, n)  # default: cos^n beam; any (theta, phi) -> dB works
    pol_db = 10 * np.log10([POL_SPLIT, 1 - POL_SPLIT])
    data = {}
    for node_id, (pogo_id, (theta, phi)) in enumerate(positions.items(), start=1):
        if pogo_id in missing or (active is not None and pogo_id not in active):  # silent node, or absorber slot
            continue
        gain = pattern(theta, phi)
        dbm = peak_dbm + gain + pol_db + rng.normal(0, noise_db, 2) + (node_offsets or {}).get(pogo_id, 0)  # one value per antenna
        counts = np.rint(dbm_to_counts(dbm)).astype(int)
        max_dev = int(round(3 * noise_db * V_PER_DB / VREF * ADC_MAX))
        data[pogo_id] = {
            "pogo_ID": pogo_id,
            "node_ID": node_id,
            "antenna_1_avg": int(counts[0]),
            "antenna_2_avg": int(counts[1]),
            "antenna_1_max_dev": max_dev,
            "antenna_2_max_dev": max_dev,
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


# k slots as evenly spread as possible: start at the top, then always add the slot farthest from the chosen ones
def uniform_subset(positions, k):
    ids = list(positions)
    d = _distances(positions)
    chosen = [int(np.argmin([t for t, _ in positions.values()]))]  # slot closest to theta = 0
    nearest = d[chosen[0]].copy()
    while len(chosen) < k:
        nxt = int(np.argmax(nearest))
        chosen.append(nxt)
        nearest = np.minimum(nearest, d[nxt])
    return {ids[i] for i in chosen}


# k slots, a fraction of them the nearest to (theta0, phi0), the rest spread over what is left
def nonuniform_subset(positions, k, theta0, phi0, dense_fraction=0.6):
    ids = list(positions)
    dist = np.array([angular_distance(t, p, theta0, phi0) for t, p in positions.values()])
    dense = [ids[i] for i in np.argsort(dist)[: int(round(dense_fraction * k))]]
    rest = {p: positions[p] for p in ids if p not in dense}
    return set(dense) | uniform_subset(rest, k - len(dense))

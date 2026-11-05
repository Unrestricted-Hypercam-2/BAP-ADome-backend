# Fake data for testing without hardware: test beam shapes (cos^n, Airy), a placeholder detector/ADC model
# and a generator that produces measurement_data in the hub's format.
import numpy as np
from scipy.special import j1

from backend.geom import angular_distance

# placeholder detector/ADC model until group 2 gives the real numbers
V_PER_DB = 0.029      # LTC5596 slope
V_AT_0DBM = 2.0
VREF, ADC_MAX = 3.3, 4095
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


def dbm_to_counts(dbm):
    return (V_AT_0DBM + V_PER_DB * np.asarray(dbm)) / VREF * ADC_MAX


def counts_to_dbm(counts):
    return (np.asarray(counts) / ADC_MAX * VREF - V_AT_0DBM) / V_PER_DB


# Add the two antenna powers in linear units, return dB per reading
def total_power_db(located):
    a1 = counts_to_dbm([r["antenna_1_avg"] for r in located])
    a2 = counts_to_dbm([r["antenna_2_avg"] for r in located])
    return 10 * np.log10(10 ** (a1 / 10) + 10 ** (a2 / 10))


# Build measurement_data in Tytus' format: {pogo_id: {"pogo_ID", "node_ID", "antenna_1_avg", ...}}
def fake_measurement(positions, theta0=0, phi0=0, n=20, peak_dbm=0, noise_db=0.3, missing=(), seed=0, active=None, pattern=None,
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

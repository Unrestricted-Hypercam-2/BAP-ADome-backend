# The measures of the analysis: the plain RMSE in linear power, and the beamwidth and sidelobe level read from a cut
# through the beam, as MATLAB's beamwidth() and sidelobelevel() do. A cut is a level in dB against the angle along it.
import numpy as np


# RMSE = sqrt(sum (Predicted - Actual)^2 / N) in linear power, each pattern divided by its own peak; as a fraction of the peak
def rmse_linear(estimate_db, truth_db):
    p = 10 ** ((np.asarray(estimate_db) - np.max(estimate_db)) / 10)
    a = 10 ** ((np.asarray(truth_db) - np.max(truth_db)) / 10)
    return float(np.sqrt(np.mean((p - a) ** 2)))


# Where the level crosses `level` between two neighbouring points, by a straight line
def _crossing(a0, a1, l0, l1, level):
    return a0 + (a1 - a0) * (level - l0) / (l1 - l0)


# Width in degrees of the beam on a cut, `drop` dB below its peak: from the peak outwards to the first crossing on
# either side. nan when the beam does not come down that far before the cut ends
def cut_beamwidth(angle, level_db, drop=3):
    i = int(np.nanargmax(level_db)); want = level_db[i] - drop
    edges = []
    for step in (-1, 1):
        j = i
        while 0 <= j + step < len(angle) and level_db[j + step] >= want:  # a nan ends the walk as well
            j += step
        k = j + step
        if not (0 <= k < len(angle)) or np.isnan(level_db[k]):
            return float("nan")
        edges.append(_crossing(angle[j], angle[k], level_db[j], level_db[k], want))
    return float(edges[1] - edges[0])


# The main lobe on a cut: from the peak downhill to the first minimum on either side, as a pair of angles
def main_lobe(angle, level_db):
    i = int(np.nanargmax(level_db)); span = []
    for step in (-1, 1):
        j = i
        while 0 <= j + step < len(angle) and level_db[j + step] <= level_db[j]:  # a nan ends the walk as well
            j += step
        span.append(float(angle[j]))
    return tuple(span)


# Sidelobe level on a cut in dB below its own peak: the highest level outside the main lobe `lobe`; nan without any
def cut_sidelobe_level(angle, level_db, lobe):
    outside = (angle < lobe[0]) | (angle > lobe[1])
    if not np.isfinite(level_db[outside]).any():
        return float("nan")
    return float(np.nanmax(level_db[outside]) - np.nanmax(level_db))


# Beam direction as a unit vector: the middle of all directions within `drop` dB of the peak. The directions are
# evenly spread, so the plain mean of their unit vectors is that middle
def beam_direction(xyz, level_db, drop=3):
    v = xyz[level_db >= np.max(level_db) - drop].mean(axis=0)
    return v / np.linalg.norm(v)


# The lobes of a cut by a peak search (scipy's find_peaks): a lobe is a maximum that stands at least `prominence` dB
# above the dips beside it, so a ripple on a flank is no lobe. Returns the highest sidelobe in dB below the main peak
# and the angle it is at, and the level of the first null next to the main lobe (the shallower one when there are two).
# nan where the cut shows no separate sidelobe
def lobes(angle, level_db, prominence=1.0):
    from scipy.signal import find_peaks
    y = np.where(np.isfinite(level_db), level_db, np.nanmin(level_db) - 200.0)
    y = np.concatenate([[y.min() - 200.0], y, [y.min() - 200.0]])  # so that a maximum at the end of the cut counts as a peak
    peaks = find_peaks(y, prominence=prominence)[0]
    main = peaks[np.argmax(y[peaks])]
    others = peaks[peaks != main]
    if not len(others):
        return {"sidelobe_db": float("nan"), "sidelobe_at": float("nan"), "null_db": float("nan")}
    best = others[np.argmax(y[others])]
    nulls = [y[min(main, p):max(main, p) + 1].min() for p in (others[others < main][-1:].tolist() + others[others > main][:1].tolist())]
    return {"sidelobe_db": float(y[best] - y[main]), "sidelobe_at": float(angle[best - 1]), "null_db": float(max(nulls) - y[main])}

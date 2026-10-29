# Synthetic slot layouts for the node-count sweeps: a 200-slot candidate grid and uniform / beam-centred subsets of it.
import numpy as np

from backend.geom import angular_distance

# Test layouts only: evenly spread slots over the hemisphere, not a real panel design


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

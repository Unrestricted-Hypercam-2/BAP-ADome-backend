# Ways of placing n nodes on a dome that reaches theta_max degrees from the top, each as an (n, 2) array of theta and
# phi in degrees. These place points freely; the dome's own way, choosing among the slots of the panels, is
# uniform_subset in backend/synthetic.py (farthest-first: always the slot farthest from those already chosen).
import numpy as np

from backend.geom import sph2cart
from backend.synthetic import candidate_grid


# Fibonacci lattice: equal steps in height, each point turned on by the golden angle
def fibonacci(n, theta_max):
    return np.array(list(candidate_grid(n, theta_max).values()))


# Spiral: points along one spiral from the top down, in equal steps of height, with the step along the spiral equal to
# the distance between two turns (the generalised spiral of Saff and Kuijlaars, cut off at theta_max)
def spiral(n, theta_max):
    h = 1 - (1 - np.cos(np.radians(theta_max))) * (np.arange(n) + 0.5) / n
    whole = 2 * n / (1 - np.cos(np.radians(theta_max)))  # points a whole sphere would have at this density
    phi = np.cumsum(3.6 / np.sqrt(whole) / np.sqrt(1 - h ** 2))  # radians; 3.6 is the constant of the whole-sphere spiral
    return np.column_stack([np.degrees(np.arccos(h)), np.degrees(phi) % 360])


# Igloo (thinned equiangular): rings at equal steps of theta, and on each ring as many points as its length allows,
# so the step in phi is the step in theta divided by sin(theta). The step is searched so that the count is n or just
# under; the few points still missing go to the rings where the points are furthest apart
def igloo(n, theta_max):
    def rings(step):
        theta = np.arange(0, theta_max + 1e-9, step)
        return theta, np.maximum(1, np.round(360 * np.sin(np.radians(theta)) / step).astype(int))
    lo, hi = 0.1, 90.0  # degrees: the count falls as the step grows
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if rings(mid)[1].sum() > n else (lo, mid)
    theta, count = rings(hi)
    for _ in range(n - count.sum()):
        count[np.argmax(np.sin(np.radians(theta)) / count)] += 1
    return np.array([(t, (k + 0.5 * (i % 2)) * 360 / c) for i, (t, c) in enumerate(zip(theta, count)) for k in range(c)])  # every other ring half a step on


SCHEMES = {"fibonacci": fibonacci, "spiral": spiral, "igloo": igloo}


# How far, in degrees, the worst-covered direction within `within` degrees of the top is from its nearest node
# (nodes: rows of theta and phi)
def largest_hole(nodes, within=90.0, probes=40000):
    xyz = lambda pts: np.column_stack(sph2cart(np.asarray(pts)[:, 0], np.asarray(pts)[:, 1]))
    probe = fibonacci(probes, 117.0)  # directions about 1 degree apart over the dome
    probe = xyz(probe[probe[:, 0] <= within])
    return float(np.degrees(np.arccos(np.clip(probe @ xyz(nodes).T, -1, 1))).min(axis=1).max())

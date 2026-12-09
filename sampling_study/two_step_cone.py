# The cone for a beam whose direction is not known: n1 nodes farthest first, a reconstruction, its beam direction (the
# middle of the -3 dB region), and then the other n - n1 nodes by the cone rule around that estimate. The step-1 nodes
# stay where they are. The cone is sized with the antenna's own beamwidth, which the advisor knows from size and frequency.
# Same beam directions, turns and draws as simulate_measurements.py, so the rows compare one to one with its cases.
import argparse
import csv
from functools import partial
from multiprocessing import Pool

import numpy as np

from backend.geom import cart2sph, sph2cart
from sampling_study.pattern_measures import beam_direction
from sampling_study.simulate_measurements import (ERRORS, SIDELOBE_SPACING, _data, _filled, cone_deg, errors, reconstruct, setting, true_hpbw)


# Slots of the dome: the n1 farthest-first ones kept, then the cone around (theta0, phi_b) filled farthest first up to
# the density of the sidelobe rule (or 3/4 of all nodes), then the rest of the coverage
def cone_after(keep, n, within, theta0, phi_b, size, share=0.75):
    pts = _data()[0]
    ids = [int(k) for k, (t, _) in zip(pts["slot_id"].ravel(), pts["slots"]) if t <= within]
    where = {k: i for i, k in enumerate(ids)}
    tp = {int(k): (float(t), float(p)) for k, (t, p) in zip(pts["slot_id"].ravel(), pts["slots"])}
    xyz = np.array([sph2cart(*tp[k]) for k in ids])
    dist = np.arccos(np.clip(xyz @ xyz.T, -1, 1))
    from_beam = np.degrees(np.arccos(np.clip(xyz @ np.array(sph2cart(theta0, phi_b)), -1, 1)))
    alpha = cone_deg(size, theta0)
    inside = np.flatnonzero(from_beam <= alpha)
    solid = np.degrees(1) ** 2 * 2 * np.pi * (1 - np.cos(np.radians(alpha)))
    n_cone = min(len(inside), int(np.ceil(solid / (SIDELOBE_SPACING * true_hpbw(size)) ** 2)), round(share * n))
    chosen = [where[k] for k in keep]
    nearest = dist[chosen].min(axis=0)
    while len(chosen) < n:
        in_cone = int(np.isin(chosen, inside).sum())
        pool = inside if in_cone < n_cone and len(set(inside) - set(chosen)) else np.arange(len(ids))
        nxt = int(pool[np.argmax(nearest[pool])])
        chosen.append(nxt)
        nearest = np.minimum(nearest, dist[nxt])
    return tuple(sorted(ids[i] for i in chosen))


def angle_deg(a, b):
    return float(np.degrees(np.arccos(np.clip(np.dot(a, b), -1, 1))))


def run(job, n1, draws, within=90):
    size, n = job
    pts = _data()[0]
    rows = []
    for d, (theta0, phi0) in enumerate(pts["directions"]):
        for t, turn in enumerate(pts["turns"].ravel()):
            s1 = setting(size, n1, d, t, "slots", within)
            on_dome = np.column_stack(sph2cart(s1["even"][:, 0], s1["even"][:, 1] + turn))
            m = s1["scored"]
            true_dir = np.array(sph2cart(float(theta0), float(phi0) + float(turn)))
            for draw in range(draws):
                est1, _ = reconstruct(s1, draw + 10000 * t, ERRORS["standard_slot"])  # a kept node has the same errors in both steps
                v = beam_direction(on_dome[m], est1[m])
                th, ph = (float(x) for x in cart2sph(*v)[:2])
                filled = cone_after(_filled(n1, within), n, within, round(th, 6), round(ph % 360, 6), size)
                s2 = setting(size, n, d, t, "slots", within, filled=filled)
                est_even, est_cuts = reconstruct(s2, draw + 10000 * t, ERRORS["standard_slot"])
                rows.append([f"two{n1}", size, n, int(theta0), int(phi0), float(turn), draw, angle_deg(v, true_dir), *errors(s2, est_even, est_cuts)])
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sizes", nargs="*", default=["3", "4", "5", "6", "7", "8", "9", "10"])
    p.add_argument("--nodes", type=int, nargs="*", default=[50, 75, 100, 150, 200])
    p.add_argument("--n1", type=int, default=36)
    p.add_argument("--draws", type=int, default=8)
    p.add_argument("--out", default="sampling_study/data/cases_two_step.csv")
    a = p.parse_args()
    jobs = [(s, n) for n in sorted(a.nodes, reverse=True) for s in a.sizes if n > a.n1]
    with Pool() as pool, open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scheme", "size", "nodes", "theta0", "phi0", "turn", "draw", "step1_dir_deg", "rmse_pct", "width_along_pct", "width_across_pct", "sidelobe_db", "peak_db", "direction_deg"])
        for rows in pool.imap_unordered(partial(run, n1=a.n1, draws=a.draws), jobs):
            w.writerows(rows); f.flush()

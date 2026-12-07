# Step 15: the spacing the chosen slots really have, next to the even spacing sqrt(solid angle / nodes) of step 10.
# The slots sit on panels with gaps between them, so the question is which measure of spacing the error follows:
# the even spacing, or the largest hole (the direction that is farthest from any node).
#   python -m analysis.step15_spacing      # writes analysis/figures/table_spacing.md
import numpy as np

from analysis.advisor import BEAMWIDTH
from analysis.layouts import fibonacci
from analysis.step5_figures import OUT, TARGET, load
from analysis.step10_rule import spacing
from analysis.step14_summary import FILES, summary
from backend.geom import sph2cart
from backend.positions import load_positions
from backend.synthetic import uniform_subset

_xyz = lambda pts: np.column_stack(sph2cart(np.asarray(pts)[:, 0], np.asarray(pts)[:, 1]))


# How far, in degrees, the worst-covered direction within `within` degrees of the top is from its nearest node
def largest_hole(nodes, within=90.0, probes=40000):
    probe = fibonacci(probes, 117.0)  # directions about 1 degree apart over the dome
    probe = _xyz(probe[probe[:, 0] <= within])
    return float(np.degrees(np.arccos(np.clip(probe @ _xyz(nodes).T, -1, 1))).min(axis=1).max())


# The ratio spacing / beamwidth at which the error of `key` comes within its target, per array: read between the
# two tested numbers of nodes on a log scale of the error; none if the first tested number already meets it or none does
def crossing(s, sp, key, col):
    sizes, nodes, out = sorted({z for z, _ in s}), sorted({n for _, n in s}), {}
    for z in sizes:
        e = np.array([s[(z, n)][key][col] for n in nodes]); x = np.array([sp[n] / BEAMWIDTH[z] for n in nodes])
        i = next((k for k in range(len(nodes)) if (e[k:] <= TARGET[key]).all()), None)
        if i:
            f = (np.log(TARGET[key]) - np.log(e[i - 1])) / (np.log(e[i]) - np.log(e[i - 1]))
            out[z] = float(x[i - 1] + f * (x[i] - x[i - 1]))
    return out


if __name__ == "__main__":
    from pathlib import Path
    parts = [load(f) for f in FILES if Path(f).exists()]
    s = summary({k: np.concatenate([p[k] for p in parts]) for k in parts[0]})
    slots, nodes, sizes = load_positions("config/slots_dome.csv"), sorted({n for _, n in s}), sorted({z for z, _ in s})
    hole = {n: largest_hole([slots[k] for k in uniform_subset(slots, n)]) for n in nodes}
    even = {n: spacing(n) for n in nodes}
    lines = ["| Nodes | Even spacing (°) | Largest hole above the antenna's plane (°) |", "|---|---|---|"] + [f"| {n} | {even[n]:.1f} | {hole[n]:.1f} |" for n in nodes]
    lines += ["", "Ratio spacing / beamwidth at which the beamwidth error comes within 10 %:", "",
              "| Error taken as | Spacing taken as | " + " | ".join(f"{z}x{z}" for z in sizes) + " | Mean | Spread (std / mean) |", "|---|---|" + "---|" * (len(sizes) + 2)]
    for col, what in ((0, "mean over the beam directions"), (1, "worst beam direction")):
        for name, sp in (("even spacing", even), ("largest hole", hole)):
            c = crossing(s, sp, "width_pct", col); v = np.array(list(c.values()))
            lines.append(f"| {what} | {name} | " + " | ".join(f"{c[z]:.2f}" if z in c else "-" for z in sizes) + f" | {v.mean():.2f} | {v.std() / v.mean():.2f} |")
    (OUT / "table_spacing.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

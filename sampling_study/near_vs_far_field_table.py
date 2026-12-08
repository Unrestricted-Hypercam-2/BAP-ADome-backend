# Is the dome far enough from the antenna? The far-field pattern of every square array (antenna_patterns_arrays.m) against what
# the same array gives at the dome's radius (pattern_at_dome_radius.m), with the same measures as everywhere else.
#   python -m sampling_study.near_vs_far_field_table
# Writes sampling_study/results/near_vs_far_field.md
import warnings
from pathlib import Path

import numpy as np
from scipy.io import loadmat

from sampling_study.pattern_measures import cut_beamwidth, cut_sidelobe_level, main_lobe, rmse_linear

ANGLE = np.arange(-90, 90.25, 0.25)
CM = 29.9792458 / 28  # wavelength at 28 GHz


# For one array: the mean over the beam directions of how far the pattern at the dome's radius is from the far-field one, and the
# level left in the first nulls of the beam at the top (in the far field a null goes to zero)
def compare(size, far, near):
    rows = []
    for d in range(far[f"cuts_{size}"].shape[0]):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fc, nc = far[f"cuts_{size}"][d], near[f"cuts_{size}"][d]
            lobes = [main_lobe(ANGLE, c) for c in fc]
            width = np.nanmean([100 * abs(cut_beamwidth(ANGLE, n) / cut_beamwidth(ANGLE, f) - 1) for f, n in zip(fc, nc)])
            sidelobe = abs(np.nanmax([cut_sidelobe_level(ANGLE, n, l) for n, l in zip(nc, lobes)]) - np.nanmax([cut_sidelobe_level(ANGLE, f, l) for f, l in zip(fc, lobes)]))
            at = lambda c, a: c[np.argmin(np.abs(ANGLE - a))] - np.nanmax(c)  # level at one angle of a cut, dB below its peak
            null = np.nanmean([at(n, edge) for n, l in zip(nc, lobes) for edge in l if np.isfinite(at(n, edge))])  # at the far field's first nulls
        rows.append([100 * rmse_linear(near[f"even_{size}"][:, d], far[f"even_{size}"][:, d]), width, sidelobe, null])
    return [*np.nanmean(rows, axis=0)[:3], rows[0][3]]  # the nulls for the beam at the top only: a steered beam's cut can end before its null


if __name__ == "__main__":
    far, near = loadmat("sampling_study/data/true_patterns.mat"), loadmat("sampling_study/data/near_field.mat")
    radius = 100 * float(near["radius"].ravel()[0])
    lines = [f"| Antenna | Far field starts at | Dome radius | RMSE between the two patterns | Beamwidth differs by | Sidelobe level differs by | Level in the first nulls at {radius:g} cm, beam at the top |",
             "|---|---|---|---|---|---|---|"]
    for size in near["sizes"].ravel():
        start = 2 * (size / 2 * CM * np.sqrt(2)) ** 2 / CM
        rmse, width, sidelobe, null = compare(size, far, near)
        lines.append(f"| {size}x{size} | {start:.0f} cm | {'far enough' if start <= radius else 'too close'} | {rmse:.2f} % | {width:.1f} % | {sidelobe:.2f} dB | {null:.0f} dB |")
    Path("sampling_study/results/near_vs_far_field.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

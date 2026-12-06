# Step 9: an independent check of the interpolation. The same node readings are interpolated by our RBF (Python) and
# by MATLAB's own scattered-data interpolation (step9_matlab_interpolation.m), and both are scored against the true
# pattern with the same measures. Two commands, with MATLAB in between:
#   python -m analysis.step9_interpolation_check export     # writes analysis/data/interpolation_cases.mat
#   matlab -batch "run('analysis/step9_matlab_interpolation.m')"
#   python -m analysis.step9_interpolation_check            # writes analysis/figures/table_interpolation.md
import sys
from pathlib import Path

import numpy as np
from scipy.io import loadmat, savemat

from analysis.measures import rmse_linear
from analysis.step4_run import errors, node_values, setting, split
from backend.interpolation import rbf

CASES = [(4, 100, 0), (6, 200, 1), (6, 200, 5), (8, 400, 0), (8, 747, 2), (12, 747, 6)]  # array size, nodes, beam direction (number in the list of step 2)
DRAW = 0
NAMES = {"ours": "our RBF (Python, on the sphere)", "natural": "MATLAB scatteredInterpolant, natural neighbour", "v4": "MATLAB griddata, biharmonic spline (v4)"}


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        out = {}
        for i, (size, n, d) in enumerate(CASES):
            s = setting(size, n, d)
            theta, phi, values = node_values(s, DRAW)
            out.update({f"theta_{i}": theta, f"phi_{i}": phi, f"values_{i}": values, f"q_theta_{i}": s["q_theta"], f"q_phi_{i}": s["q_phi"]})
        savemat("analysis/data/interpolation_cases.mat", {"cases": len(CASES), **out})
        sys.exit(print(f"{len(CASES)} cases written"))

    theirs = loadmat("analysis/data/interpolation_matlab.mat")
    lines = ["| Case | Interpolation | RMSE | Beamwidth error | Sidelobe level error | Peak level error | RMSE against our RBF |", "|---|---|---|---|---|---|---|"]
    for i, (size, n, d) in enumerate(CASES):
        s = setting(size, n, d)
        ours = split(s, rbf(*node_values(s, DRAW), s["q_theta"], s["q_phi"], noise_db=None))  # without smoothing: MATLAB's functions pass through the readings too
        theta0, phi0 = loadmat("analysis/data/points.mat")["directions"][d]
        for key in NAMES:
            est = ours if key == "ours" else split(s, theirs[f"{key}_{i}"].ravel())
            rmse, along, across, sidelobe, peak, _ = errors(s, *est)
            apart = "" if key == "ours" else f"{100 * rmse_linear(est[0], ours[0]):.2f} %"
            lines.append(f"| {size}x{size}, {n} nodes, beam {theta0:.0f}° from the top | {NAMES[key]} | {rmse:.2f} % | {np.nanmean([along, across]):.1f} % | {sidelobe:.2f} dB | {abs(peak):.2f} dB | {apart} |")
    Path("analysis/figures/table_interpolation.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

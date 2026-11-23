# Shared scoring for the comparison scripts: every error metric of one method on one case, so compare_methods,
# sweep_methods and sweep_curves report the same numbers under the same names.
import numpy as np

from backend.metrics import beamwidth_deg, loo_misses, peak_error, pointing_error, rms_error_db, rms_error_lin, sidelobe_error, sidelobe_level_error

METRICS = ["RMS dB <=60", "RMS dB <=90", "RMS lin <=60", "RMS lin <=90", "peak off deg", "|peak dB|",
           "HPBW err deg", "sidelobe dB", "LOO dB", "beamwidth err %", "direction err deg", "sidelobe level err dB"]  # the last three: the antenna measures


# Reconstruct with `method` and score against `truth`; LOO is the one metric that uses the samples instead of the truth
def case_errors(method, theta, phi, values, truth, grid_theta, grid_phi, **kw):
    est = method(theta, phi, values, grid_theta, grid_phi, **kw)
    angle, level = peak_error(est, truth, grid_theta, grid_phi)
    loo = loo_misses(method, theta, phi, values, **kw)
    width, true_width = beamwidth_deg(est, grid_theta, grid_phi), beamwidth_deg(truth, grid_theta, grid_phi)
    return est, {"RMS dB <=60": rms_error_db(est, truth, grid_theta, theta_max=60),
                 "RMS dB <=90": rms_error_db(est, truth, grid_theta),
                 "RMS lin <=60": rms_error_lin(est, truth, grid_theta, theta_max=60),
                 "RMS lin <=90": rms_error_lin(est, truth, grid_theta),
                 "peak off deg": angle, "|peak dB|": abs(level),
                 "HPBW err deg": width - true_width,
                 "sidelobe dB": sidelobe_error(est, truth, grid_theta, grid_phi),
                 "LOO dB": float(np.sqrt(np.mean(loo**2))),
                 "beamwidth err %": 100 * abs(width - true_width) / true_width,
                 "direction err deg": pointing_error(est, truth, grid_theta, grid_phi),
                 "sidelobe level err dB": abs(sidelobe_level_error(est, truth, grid_theta, grid_phi, theta_max=float(np.max(theta))))}  # nan for a pattern without sidelobes

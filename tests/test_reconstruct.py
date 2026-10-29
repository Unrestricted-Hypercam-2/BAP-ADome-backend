# Tests for the reconstruction methods and error metrics on the old 36 slots.
import numpy as np
import pytest

from backend.fake import beam_db, fake_measurement, total_power_db
from backend.positions import load_positions, locate
from backend.reconstruct import METHODS, cubic_old, gp, hemisphere_grid, peak_error, rbf, rms_error_db, rms_error_lin, sh_fit, stripy_cubic

ALL = list(METHODS.values())
INTERPOLATORS = [(cubic_old, 1e-6), (rbf, 1e-6), (stripy_cubic, 0.02)]  # reproduce the samples (stripy: float32, 0.01 dB fuzz at hull nodes); SH and GP smooth


# 36 old dome positions as arrays
@pytest.fixture(scope="module")
def dome():
    pos = load_positions("config/slots_old36.csv")
    return np.array([pos[k][0] for k in pos]), np.array([pos[k][1] for k in pos])


# Flat field in, flat field out (no padding, otherwise the horizon ring pulls it down)
@pytest.mark.parametrize("method", ALL)
def test_constant_field(dome, method):
    gt, gp = hemisphere_grid(10)
    out = method(dome[0], dome[1], np.full(36, -12.0), gt, gp, pad_db=None)
    assert out == pytest.approx(-12.0, abs=1e-5)


# Interpolators reproduce the measured values at the sample points
@pytest.mark.parametrize("method, tol", INTERPOLATORS)
def test_exact_at_samples(dome, method, tol):
    values = np.random.default_rng(1).uniform(-30, 0, 36)
    out = method(dome[0], dome[1], values, dome[0], dome[1], pad_db=None)
    assert out == pytest.approx(values, abs=tol)


# A pattern that is a degree-2 harmonic in dB is recovered exactly by an L=2 fit
def test_sh_recovers_bandlimited_pattern(dome):
    gt, gp = hemisphere_grid(5)
    def pattern(theta):
        return -20 + 10 * np.cos(np.radians(theta)) ** 2  # -20..-10 dB, above the -40 floor
    est = sh_fit(dome[0], dome[1], pattern(dome[0]), gt, gp, L=2, reg=1e-8, pad_db=None)
    assert est == pytest.approx(pattern(gt), abs=1e-3)


# Output has the same shape as the query grid
@pytest.mark.parametrize("method", ALL)
def test_output_shape(dome, method):
    gt, gp = hemisphere_grid(10)
    assert method(dome[0], dome[1], np.zeros(36), gt, gp).shape == gt.shape


# A fake beam is recovered to within a couple of dB where the dome has points (theta <= 60)
@pytest.mark.parametrize("method", ALL)
def test_fake_beam_error(method):
    pos = load_positions("config/slots_old36.csv")
    located, _ = locate(fake_measurement(pos, 30, 45, 20, noise_db=0.3), pos)
    th = [r["theta_deg"] for r in located]
    ph = [r["phi_deg"] for r in located]
    gt, gp = hemisphere_grid(2)
    est = method(th, ph, total_power_db(located), gt, gp)
    assert rms_error_db(est, beam_db(gt, gp, 30, 45, 20), gt, theta_max=60) < 2.5


# Error metric: identical patterns give 0, a constant 3 dB offset gives 3
def test_rms_error():
    gt, _ = hemisphere_grid(10)
    a = np.full(gt.shape, -10.0)
    assert rms_error_db(a, a, gt) == 0
    assert rms_error_db(a + 3, a, gt) == pytest.approx(3)


# Linear error: identical patterns give 0; +3 dB on a -10 dB field is 0.1 * (10^0.3 - 1) = 0.0995 of peak power
def test_rms_error_lin():
    gt, _ = hemisphere_grid(10)
    a = np.full(gt.shape, -10.0)
    assert rms_error_lin(a, a, gt) == 0
    assert rms_error_lin(a + 3, a, gt) == pytest.approx(0.0995, abs=1e-3)


# Peak error: a beam reconstructed 4 degrees off and 1 dB low reports exactly that
def test_peak_error():
    gt, gp = hemisphere_grid(2)
    truth = beam_db(gt, gp, 30, 44, 20)  # phi on the 2-degree grid so the sampled peak is exactly 0 dB
    est = beam_db(gt, gp, 34, 44, 20) - 1
    angle, level = peak_error(est, truth, gt, gp)
    assert angle == pytest.approx(4, abs=1e-6)
    assert level == pytest.approx(-1, abs=1e-6)


# GP uncertainty: small at a measured point, larger in a gap, and the mean comes back with the same shape
def test_gp_uncertainty(dome):
    values = beam_db(dome[0], dome[1], 30, 45, 20)
    q_theta = np.array([[dome[0][0], 80.0]])  # a sample point and an empty spot near the horizon
    q_phi = np.array([[dome[1][0], 100.0]])
    mean, std = gp(dome[0], dome[1], values, q_theta, q_phi, return_std=True)
    assert mean.shape == std.shape == (1, 2)
    assert std[0, 0] < std[0, 1]

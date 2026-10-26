import numpy as np
import pytest

from backend.fake import beam_db, fake_measurement, total_power_db
from backend.positions import load_positions, locate
from backend.reconstruct import METHODS, cubic_old, hemisphere_grid, rbf, rms_error_db, sh_fit

ALL = list(METHODS.values())
INTERPOLATORS = [cubic_old, rbf]  # pass exactly through the samples; the SH fit is a smoothed least-squares fit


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
    assert out == pytest.approx(-12.0, abs=1e-6)


# Interpolators reproduce the measured values at the sample points
@pytest.mark.parametrize("method", INTERPOLATORS)
def test_exact_at_samples(dome, method):
    values = np.random.default_rng(1).uniform(-30, 0, 36)
    out = method(dome[0], dome[1], values, dome[0], dome[1], pad_db=None)
    assert out == pytest.approx(values, abs=1e-6)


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

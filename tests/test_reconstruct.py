# Checks the five interpolation methods and the error measures on the old 36 slots, and the RBF options.
from functools import partial

import numpy as np
import pytest

from backend.detector import total_power_db
from backend.synthetic import beam_db, synthetic_frame
from backend.positions import load_positions, locate
from backend.metrics import METHODS, cubic_old, hemisphere_grid, slepian, nmse_db, peak_error, rbf, rms_error_db, rms_error_lin, sh_fit, shape_errors

ALL = list(METHODS.values())
INTERPOLATORS = [(cubic_old, 1e-6), (partial(rbf, noise_db=None), 1e-6)]  # reproduce the samples; the fits smooth


# 36 old dome positions as arrays
@pytest.fixture(scope="module")
def dome():
    pos = load_positions("config/slots_old36.csv")
    return np.array([pos[k][0] for k in pos]), np.array([pos[k][1] for k in pos])


# Flat field in, flat field out (no padding, otherwise the horizon ring pulls it down)
@pytest.mark.parametrize("method", ALL)
def test_constant_field(dome, method):
    if method is slepian:
        pytest.skip("the Slepian fit is only well posed with the horizon ring, which pulls a flat field down")
    gt, gp = hemisphere_grid(10)
    out = method(dome[0], dome[1], np.full(36, -12.0), gt, gp, pad_db=None)
    assert out == pytest.approx(-12.0, abs=1e-5)


# Interpolators reproduce the measured values at the sample points (the RBF with its smoothing switched off)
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


# The harmonic fit can also work on the root of the amplitude, as RBF does: a pattern whose root amplitude is a
# degree-2 harmonic (1 at the top, 0.5 on the horizon) is then recovered exactly by an L=2 fit, which the fit in dB cannot do
def test_sh_fit_on_the_root_amplitude(dome):
    gt, gp = hemisphere_grid(5)
    def pattern(theta):
        return -10 + 40 * np.log10(0.5 + 0.5 * np.cos(np.radians(theta)) ** 2)
    est = sh_fit(dome[0], dome[1], pattern(dome[0]), gt, gp, L=2, reg=1e-8, pad_db=None, domain="root_amplitude")
    assert est == pytest.approx(pattern(gt), abs=1e-3)
    in_db = sh_fit(dome[0], dome[1], pattern(dome[0]), gt, gp, L=2, reg=1e-8, pad_db=None)
    assert np.abs(in_db - pattern(gt)).max() > 0.01


# Output has the same shape as the query grid
@pytest.mark.parametrize("method", ALL)
def test_output_shape(dome, method):
    gt, gp = hemisphere_grid(10)
    assert method(dome[0], dome[1], np.zeros(36), gt, gp).shape == gt.shape


# A fake beam is recovered to within a couple of dB where the dome has points (theta <= 60)
@pytest.mark.parametrize("method", ALL)
def test_fake_beam_error(method):
    pos = load_positions("config/slots_old36.csv")
    located, _ = locate(synthetic_frame(pos, 30, 45, 20, noise_db=0.3), pos)
    th = [r["theta_deg"] for r in located]
    ph = [r["phi_deg"] for r in located]
    gt, gp = hemisphere_grid(2)
    est = method(th, ph, total_power_db(located), gt, gp)
    assert rms_error_db(est, beam_db(gt, gp, 30, 45, 20), gt, theta_max=60) < 2.5


# Error metric: identical patterns give 0, a constant 3 dB offset gives 3; restricted to the main lobe it ignores
# an error placed where the truth is 30 dB down
def test_rms_error():
    gt, gp = hemisphere_grid(10)
    a = np.full(gt.shape, -10.0)
    assert rms_error_db(a, a, gt) == 0
    assert rms_error_db(a + 3, a, gt) == pytest.approx(3)
    truth = beam_db(gt, gp, 0, 0, 20)
    est = truth + 5 * (truth < -30)
    assert rms_error_db(est, truth, gt) > 1 and rms_error_db(est, truth, gt, above_db=20) == 0


# Linear error: identical patterns give 0; +3 dB on a -10 dB field is 0.1 * (10^0.3 - 1) = 0.0995 of peak power
def test_rms_error_lin():
    gt, _ = hemisphere_grid(10)
    a = np.full(gt.shape, -10.0)
    assert rms_error_lin(a, a, gt) == 0
    assert rms_error_lin(a + 3, a, gt) == pytest.approx(0.0995, abs=1e-3)


# Normalised mean square error, linear first and then dB: +3 dB everywhere is 10^(3/20) - 1 = 0.41 of the amplitude,
# squared 0.17 = -7.7 dB, whatever the level of the pattern; a miss in a -40 dB null hardly counts; identical gives -inf
def test_nmse_db():
    gt, gp = hemisphere_grid(10)
    a = np.full(gt.shape, -10.0)
    assert nmse_db(a + 3, a, gt) == pytest.approx(-7.69, abs=0.01) and nmse_db(a - 17, a - 20, gt) == pytest.approx(-7.69, abs=0.01)
    assert nmse_db(a, a, gt) == -np.inf
    truth = np.where(gt > 60, -40.0, 0.0)
    assert nmse_db(truth + 10 * (gt > 60), truth, gt) < -30   # 10 dB off, but only where there is no power
    assert nmse_db(truth + 3, truth, gt, theta_max=60) == pytest.approx(-7.69, abs=0.01)


# The integrated errors compare the shapes: each pattern relative to its own peak, so a reconstruction that is 3 dB
# too high everywhere has no shape error (the peak power error carries that), and a wrong sidelobe does
def test_shape_errors():
    gt, gp = hemisphere_grid(4)
    truth = beam_db(gt, gp, 20, 40, 20)
    same = shape_errors(truth + 3, truth, gt, theta_max=75)
    assert same["rms"] < 1e-9 and same["lobe"] < 1e-9 and same["nmse"] < -200 and same["level"] < -100  # nothing but rounding
    bumped = truth + 6 * (truth < -25)
    e = shape_errors(bumped, truth, gt, theta_max=75)
    assert e["rms"] > 1 and e["lobe"] == 0 and e["nmse"] < -20   # off outside the main lobe only, where little power is


# With the true power as weight, an error counts by how much power is where it is made: 6 dB wrong far below the
# peak is next to nothing, 2 dB wrong on the flank of the beam is nearly the full 2 dB
def test_shape_errors_weighted_by_power():
    gt, gp = hemisphere_grid(4)
    truth = beam_db(gt, gp, 20, 40, 20)
    same = shape_errors(truth + 3, truth, gt, theta_max=75)
    assert same["weighted"] < 1e-9 and same["level_w"] < -100
    low = shape_errors(truth + 6 * (truth < -25), truth, gt, theta_max=75)
    assert low["weighted"] < 0.5 < low["rms"]
    flank = shape_errors(truth - 2 * ((truth < -1) & (truth > -10)), truth, gt, theta_max=75)
    assert 1 < flank["weighted"] < 2 and flank["weighted"] > flank["rms"] and flank["level_w"] > low["level_w"]


# Peak error: a beam reconstructed 4 degrees off and 1 dB low reports exactly that
def test_peak_error():
    gt, gp = hemisphere_grid(2)
    truth = beam_db(gt, gp, 30, 44, 20)  # phi on the 2-degree grid so the sampled peak is exactly 0 dB
    est = beam_db(gt, gp, 34, 44, 20) - 1
    angle, level = peak_error(est, truth, gt, gp)
    assert angle == pytest.approx(4, abs=1e-6)
    assert level == pytest.approx(-1, abs=1e-6)


# Leave-one-out: a flat field is predicted exactly from the other points, a smooth -20..-10 dB pattern within 1.5 dB RMS (old cubic: nearest-neighbour fallback on hull nodes)
@pytest.mark.parametrize("method", ALL)
def test_loo_misses(dome, method):
    from backend.metrics import loo_misses
    flat = loo_misses(method, dome[0], dome[1], np.full(36, -12.0), pad_db=None)
    assert flat.shape == (36,)
    if method is not slepian:  # see test_constant_field
        assert flat == pytest.approx(0.0, abs=1e-5)
    smooth = loo_misses(method, dome[0], dome[1], -20 + 10 * np.cos(np.radians(dome[0])) ** 2, pad_db=None)
    assert np.sqrt(np.mean(smooth**2)) < 1.5


# Half-power beamwidth: cos^20 drops 3 dB at acos(0.5^(1/20)) = 15.0 degrees from the axis, so HPBW = 30
def test_beamwidth_deg():
    from backend.metrics import beamwidth_deg
    gt, gp = hemisphere_grid(1)
    assert beamwidth_deg(beam_db(gt, gp, 0, 0, 20), gt, gp) == pytest.approx(30, abs=1.5)
    assert beamwidth_deg(beam_db(gt, gp, 40, 90, 20), gt, gp) == pytest.approx(30, abs=1.5)  # same beam, tilted


# Sidelobe error: identical patterns give 0. cos^20 is 20 dB down at acos(10^-0.1) = 37.4 degrees, so a bump centred
# 40 degrees out sits outside the main lobe; truth's highest level out there is the -20..-22 dB boundary cell (2 degree
# grid, 1.15 dB/deg slope), so a -15 dB bump reads about +6 dB, and raising it by 5 dB raises the error by exactly 5
def test_sidelobe_error():
    from backend.metrics import sidelobe_error
    gt, gp = hemisphere_grid(2)
    truth = beam_db(gt, gp, 0, 0, 20)
    assert sidelobe_error(truth, truth, gt, gp) == 0
    bump15 = np.maximum(truth, beam_db(gt, gp, 40, 0, 60) - 15)  # invented lobe outside the main lobe
    bump10 = np.maximum(truth, beam_db(gt, gp, 40, 0, 60) - 10)
    assert sidelobe_error(bump15, truth, gt, gp) == pytest.approx(6, abs=1.5)
    assert sidelobe_error(bump10, truth, gt, gp) - sidelobe_error(bump15, truth, gt, gp) == pytest.approx(5, abs=1e-6)
    assert np.isnan(sidelobe_error(truth, np.full(gt.shape, -10.0), gt, gp))  # flat truth has no main lobe edge


# Sidelobe level: the highest lobe beside the main lobe, relative to the peak. A uniform 8 x 8 array has its first
# sidelobes 13 dB down wherever it points; a single smooth beam has none. The error compares reconstruction and truth
# each against its own peak, so a level shift costs nothing and sidelobes drawn 3 dB too high read +3
def test_sidelobe_level_error():
    from backend.metrics import main_lobe, sidelobe_level, sidelobe_level_error
    from backend.synthetic import array_db
    gt, gp = hemisphere_grid(2)
    for t0, p0 in ((0, 0), (20, 44)):
        truth = array_db(gt, gp, t0, p0, 8, 8)
        lobe = main_lobe(truth, gt, gp)
        assert lobe[np.unravel_index(np.argmax(truth), truth.shape)] and not lobe.all()
        assert -14.5 < sidelobe_level(truth, lobe, gt) < -11.5
        assert sidelobe_level_error(truth, truth, gt, gp) == 0
        assert sidelobe_level_error(truth - 2, truth, gt, gp) == pytest.approx(0, abs=1e-9)
        assert sidelobe_level_error(np.where(lobe, truth, truth + 3), truth, gt, gp) == pytest.approx(3, abs=1e-9)
    top = array_db(gt, gp, 0, 0, 8, 8)
    assert np.isnan(sidelobe_level(top, main_lobe(top, gt, gp), gt, theta_max=10))  # nothing but main lobe that close to the top
    horn = beam_db(gt, gp, 30, 44, 20)
    assert main_lobe(horn, gt, gp).all() and np.isnan(sidelobe_level_error(horn, horn, gt, gp))


# Slepian basis: for a hemisphere about half of the (L+1)^2 harmonics are concentrated (Shannon number), and a pattern
# that is a degree-2 harmonic in dB is recovered by an L=2 Slepian fit, like the plain harmonic fit
def test_slepian_basis_and_fit(dome):
    from backend.interpolation.slepian import _slepian_vectors
    lam, V = _slepian_vectors(6, 90.0)
    assert lam.sum() == pytest.approx(49 / 2, abs=0.05) and abs((lam > 0.5).sum() - 24.5) <= 2  # Shannon number of a hemisphere, with the half-concentrated pair
    gt, gp = hemisphere_grid(5)
    pattern = lambda theta: -20 + 10 * np.cos(np.radians(theta)) ** 2
    est = slepian(dome[0], dome[1], pattern(dome[0]), gt, gp, L=2, reg=1e-8, reg_cap=1e-8, cap_deg=90.0, pad_db=None)
    assert est == pytest.approx(pattern(gt), abs=0.05)  # 0.014 in practice: without the ring the edge is poorly conditioned


# Fitting linear power or amplitude instead of dB still passes through the samples, with the smoothing switched off
@pytest.mark.parametrize("domain", ["power", "amplitude", "root_amplitude"])
def test_rbf_domain_exact_at_samples(dome, domain):
    values = np.random.default_rng(1).uniform(-30, 0, 36)
    assert rbf(dome[0], dome[1], values, dome[0], dome[1], domain=domain, noise_db=None) == pytest.approx(values, abs=1e-5)


# With a known node error the spline misses the samples by that much, in every domain, and is closer to the truth
@pytest.mark.parametrize("domain", ["db", "power", "amplitude", "root_amplitude"])
def test_rbf_smoothing_matches_noise(dome, domain):
    truth = beam_db(dome[0], dome[1], 20, 45, 4)
    noisy = truth + np.random.default_rng(3).normal(0, 1.0, 36)
    fitted = rbf(dome[0], dome[1], noisy, dome[0], dome[1], domain=domain, noise_db=1.0)
    assert np.sqrt(np.mean((fitted - noisy) ** 2)) == pytest.approx(1.0, abs=0.05)
    if domain == "db":
        assert np.sqrt(np.mean((fitted - truth) ** 2)) < np.sqrt(np.mean((noisy - truth) ** 2))  # closer to the truth than the noisy samples


# The RBF's building block can be changed; whichever is used, without smoothing the surface passes through the measured values
@pytest.mark.parametrize("kernel", ["thin_plate_spline", "linear", "cubic"])
def test_rbf_kernels_pass_through_samples(kernel):
    from backend.interpolation import rbf
    from backend.synthetic import beam_db, candidate_grid
    pos = candidate_grid(40, 75)
    th = np.array([t for t, _ in pos.values()]); ph = np.array([p for _, p in pos.values()])
    v = beam_db(th, ph, 20, 45, 20)
    assert np.allclose(rbf(th, ph, v, th, ph, kernel=kernel, noise_db=None), v, atol=1e-6)


# Pointing error: the centre of the half-power region, so a beam moved 5 degrees reads 5 whatever its level, and one
# node reading 1 dB high on the flat top of a wide beam does not move it the way it moves the single highest cell
def test_pointing_error():
    from backend.metrics import beam_direction, pointing_error
    gt, gp = hemisphere_grid(2)
    truth = beam_db(gt, gp, 30, 120, 20)
    t, p = beam_direction(truth, gt, gp)
    assert (t, p) == (pytest.approx(30, abs=0.5), pytest.approx(120, abs=1))
    assert pointing_error(beam_db(gt, gp, 35, 120, 20) - 2, truth, gt, gp) == pytest.approx(5, abs=0.5)
    wide = beam_db(gt, gp, 30, 120, 2)                                    # 90 degrees wide
    bumped = wide + beam_db(gt, gp, 44, 120, 400) / 40 + 1                # +1 dB in a small spot 14 degrees off the axis
    assert peak_error(bumped, wide, gt, gp)[0] > 10 and pointing_error(bumped, wide, gt, gp) < 3


# Null depth along a cut: the lowest level between the beam and the first sidelobe, in dB below the peak. A made-up cut
# that falls 1 dB per degree to a null at 30 degrees and climbs to a sidelobe of -13 dB at 45 has a 30 dB null; the
# measure finds the sidelobe angle itself, and gives nan for a single beam, which has no sidelobe to end the null
def test_null_depth():
    from backend.metrics import first_sidelobe_deg, null_depth
    cut = lambda theta, phi: np.where(theta <= 30, -theta, np.where(theta <= 45, -30 + (theta - 30) * 17 / 15, -13 - (theta - 45))).astype(float)
    assert first_sidelobe_deg(cut, 0) == pytest.approx(45, abs=0.3)
    assert null_depth(cut, 0, 45) == pytest.approx(-30, abs=0.3)
    assert null_depth(lambda t, p: cut(t, p) + 7, 0, 45) == pytest.approx(-30, abs=0.3)  # relative to the peak, whatever the level
    assert np.isnan(first_sidelobe_deg(lambda t, p: -t.astype(float), 0))


# By default the spline takes the readings to be off by the error a node has left after its offset, and does not follow
# them exactly: on a flat pattern read with 0.5 dB of error the highest point of the reconstruction stays close to
# the true level, where the plain spline (noise_db=None) takes over the largest of the errors
def test_rbf_smooths_to_the_node_error_by_default():
    from backend.synthetic import candidate_grid
    nodes = np.array(list(candidate_grid(300, 90).values()))
    readings = np.random.default_rng(0).normal(0, 0.5, len(nodes))  # the true pattern is 0 dB everywhere
    gt, gp = hemisphere_grid(4)
    plain = rbf(nodes[:, 0], nodes[:, 1], readings, gt, gp, noise_db=None).max()
    default = rbf(nodes[:, 0], nodes[:, 1], readings, gt, gp).max()
    assert plain > 1.0 and default < 0.5 * plain


# The averaging RBF: on 802 readings of a 4x4 array with a node error of 0.5 dB, the error it was made for, it is closer
# to the true pattern within 10 dB of the peak than the RBF used before; with no node error assumed it passes through
# the readings
def test_rbf_averaging():
    from backend.interpolation.rbf_averaging import rbf_averaging
    from backend.synthetic import array_db
    pos = {k: v for k, v in load_positions("config/slots_dome_1107.csv").items() if v[0] <= 90}
    theta, phi = np.array([v[0] for v in pos.values()]), np.array([v[1] for v in pos.values()])
    gt, gp = hemisphere_grid(2)
    truth = array_db(gt, gp, 20, 30, 4, 4)
    main = truth > truth.max() - 10
    clean = array_db(theta, phi, 20, 30, 4, 4)
    rms = lambda est: float(np.sqrt(np.mean((est[main] - truth[main]) ** 2)))
    old, new = [], []
    for seed in range(4):
        noisy = clean + np.random.default_rng(seed).normal(0, 0.5, clean.size)
        old.append(rms(rbf(theta, phi, noisy, gt, gp)))
        new.append(rms(rbf_averaging(theta, phi, noisy, gt, gp)))
    assert np.mean(new) < 0.85 * np.mean(old)
    assert rbf_averaging(theta, phi, clean, theta, phi, noise_db=0) == pytest.approx(clean, abs=0.05)

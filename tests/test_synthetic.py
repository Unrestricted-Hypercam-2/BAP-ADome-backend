# Checks the synthetic antennas, the node error model, the frame format, the slot layouts and the detector round trip.
import numpy as np
import pytest

from backend.detector import counts_to_dbm, dbm_to_counts
from backend.geom import angular_distance
from backend.synthetic import airy_db, beam_db, candidate_grid, nonuniform_subset, synthetic_frame, uniform_subset


def test_angular_distance():
    assert angular_distance(0, 0, 90, 0) == pytest.approx(90)
    assert angular_distance(30, 10, 30, 10) == pytest.approx(0)
    assert angular_distance(45, 0, 45, 180) == pytest.approx(90)


# Beam peaks at its pointing direction and falls off away from it
def test_beam_shape():
    assert beam_db(30, 45, theta0=30, phi0=45) == pytest.approx(0, abs=1e-6)
    assert beam_db(0, 0, theta0=30, phi0=45) < -1
    assert beam_db(90, 225, theta0=30, phi0=45) == -60  # behind the beam -> floor


def test_counts_round_trip():
    dbm = np.array([-30.0, -10.0, 0.0])
    assert counts_to_dbm(dbm_to_counts(dbm)) == pytest.approx(dbm)


def test_synthetic_frame_format():
    positions = {1: (0.0, 0.0), 2: (40.0, 90.0), 3: (60.0, 200.0)}
    data = synthetic_frame(positions, missing=[3])
    assert set(data) == {1, 2}  # pogo 3 is missing
    assert set(data[1]) == {"pogo_ID", "node_ID", "antenna_1_avg", "antenna_2_avg",
                            "antenna_1_std_dev", "antenna_2_std_dev"}
    assert all(isinstance(v, int) for v in data[1].values())
    assert data[1]["antenna_1_avg"] > data[2]["antenna_1_avg"]  # pogo 1 is on boresight


# Airy pattern: 0 dB at the pointing direction, first sidelobe at -17.6 dB minus the cos(gamma) obliquity loss,
# a null in between, floor behind the beam
def test_airy_shape():
    ka = 10
    assert airy_db(30, 45, theta0=30, phi0=45, ka=ka) == pytest.approx(0, abs=1e-6)
    null = 30 + np.degrees(np.arcsin(3.8317 / ka))      # first zero of J1
    sidelobe = 30 + np.degrees(np.arcsin(5.1356 / ka))  # first maximum of 2J1(x)/x after the null, 30.9 deg off
    assert airy_db(null, 45, theta0=30, phi0=45, ka=ka) < -50
    assert airy_db(sidelobe, 45, theta0=30, phi0=45, ka=ka) == pytest.approx(-17.57 - 0.67, abs=0.05)  # 10 log10 cos(30.9) = -0.67
    assert airy_db(90, 225, theta0=30, phi0=45, ka=ka) == -60


# synthetic_frame can sample any pattern function instead of the cos^n beam
def test_synthetic_frame_custom_pattern():
    positions = {1: (0.0, 0.0), 2: (40.0, 90.0)}
    data = synthetic_frame(positions, pattern=lambda t, p: np.where(np.asarray(t) > 20, 0.0, -20.0))
    assert data[2]["antenna_1_avg"] > data[1]["antenna_1_avg"]  # pogo 2 sees the 0 dB region


# Smallest angle from each point to any other point
def nearest_neighbour_deg(positions):
    th = np.array([t for t, _ in positions.values()])
    ph = np.array([p for _, p in positions.values()])
    d = angular_distance(th[:, None], ph[:, None], th[None, :], ph[None, :])
    np.fill_diagonal(d, np.inf)
    return d.min(axis=1)


# 200 ids, all on the upper hemisphere, spread evenly (no clumps, no big holes)
def test_candidate_grid_is_even():
    positions = candidate_grid(200)
    assert sorted(positions) == list(range(1, 201))
    assert all(0 <= t <= 90 for t, _ in positions.values())
    nn = nearest_neighbour_deg(positions)
    assert nn.max() / nn.min() < 2.5
    assert nn.mean() == pytest.approx(np.degrees(np.sqrt(2 * np.pi / 200)), rel=0.3)  # ~ ideal spacing on a hemisphere


# k slots from the table, spread out: the closest pair is still far apart compared with the ideal spacing
def test_uniform_subset_is_spread():
    positions = candidate_grid(200)
    active = uniform_subset(positions, 36)
    assert len(active) == 36 and active <= set(positions)
    nn = nearest_neighbour_deg({p: positions[p] for p in active})
    ideal = np.degrees(np.sqrt(2 * np.pi / 36))
    assert nn.min() > 0.5 * ideal
    assert uniform_subset(positions, 36) == active  # deterministic
    other = uniform_subset(positions, 36, seed=1)   # another even selection: it starts from a random slot instead of the top one
    assert len(other) == 36 and other != active and uniform_subset(positions, 36, seed=1) == other


# k slots with most of them packed around a chosen direction, the rest spread over the dome
def test_nonuniform_subset_concentrates_near_target():
    positions = candidate_grid(200)
    active = nonuniform_subset(positions, 36, theta0=30, phi0=45)
    assert len(active) == 36 and active <= set(positions)
    near = sum(angular_distance(*positions[p], 30, 45) < 25 for p in active)
    assert near >= 18  # at least half within 25 degrees of the target
    assert any(angular_distance(*positions[p], 30, 45) > 60 for p in active)  # but the far side is not empty


# Dipole doughnut: a null along the axis, the maximum (0 dB) perpendicular to it, the same all the way round
def test_dipole_db():
    from backend.synthetic import dipole_db
    assert dipole_db(90, 0, axis_theta=90, axis_phi=0) < -50          # looking along the axis
    assert dipole_db(0, 0, axis_theta=90, axis_phi=0) == pytest.approx(0, abs=1e-9)   # zenith is perpendicular to a horizontal axis
    assert dipole_db(90, 90, axis_theta=90, axis_phi=0) == pytest.approx(0, abs=1e-9)
    assert dipole_db(45, 90, axis_theta=90, axis_phi=0) == pytest.approx(0, abs=1e-9)  # whole ring perpendicular to the axis


# Half-wave dipole: same nulls and ring, but the textbook 78 degree E-plane beamwidth instead of the short dipole's 90
def test_half_wave_dipole_db():
    from backend.synthetic import dipole_db
    assert dipole_db(0, 0, half_wave=True) == pytest.approx(0, abs=1e-9)
    assert dipole_db(90, 0, half_wave=True) < -50
    assert dipole_db(39, 0, half_wave=True) == pytest.approx(-3, abs=0.1)    # 39 degrees off the ring = half of 78
    assert dipole_db(39, 0) == pytest.approx(-2.2, abs=0.1)                   # the short dipole is wider there


# Planar array: peak at the steering direction, first sidelobe of an 8-element uniform array near -13 dB,
# and an 8 x 2 array is narrow in one plane and wide in the other
def test_array_db():
    from backend.synthetic import array_db
    from backend.metrics import beamwidth_deg, hemisphere_grid
    assert array_db(20, 60, 20, 60, 8, 8) == pytest.approx(0, abs=1e-6)
    t = np.arange(0, 60, 0.1)
    cut = array_db(t, 0, 0, 0, 8, 8)
    mins = np.where((cut[1:-1] < cut[:-2]) & (cut[1:-1] < cut[2:]))[0] + 1   # first null
    first_sidelobe = cut[mins[0]:].max()
    assert -14.5 < first_sidelobe < -12.5
    gt, gp = hemisphere_grid(1)
    assert beamwidth_deg(array_db(gt, gp, 0, 0, 8, 8), gt, gp) == pytest.approx(13, abs=2)
    fan = array_db(gt, gp, 0, 0, 8, 2)
    narrow = np.where(fan[:, 0] >= -3)[0].max(); wide = np.where(fan[:, 90] >= -3)[0].max()  # 8 elements along phi 0: narrow there, wide across
    assert wide > 2 * narrow


# Node and channel errors: drawn once per node, reproducible from the seed, and a channel error shows only on that channel
def test_node_and_channel_errors():
    from backend.synthetic import draw_node_errors
    from backend.positions import load_positions
    pos = load_positions("config/slots_old36.csv")
    node, chan = draw_node_errors(pos, node_db=2.0, channel_db=0.5, seed=1)
    node2, chan2 = draw_node_errors(pos, node_db=2.0, channel_db=0.5, seed=1)
    assert node == node2 and chan == chan2 and set(node) == set(pos)
    assert 1.0 < np.std(list(node.values())) < 3.0 and 0.25 < np.std([c[0] for c in chan.values()]) < 0.75
    clean = synthetic_frame(pos, 30, 45, 20, noise_db=0)
    only_chan = synthetic_frame(pos, 30, 45, 20, noise_db=0, channel_offsets={5: (3.0, 0.0)})
    assert counts_to_dbm(only_chan[5]["antenna_1_avg"]) - counts_to_dbm(clean[5]["antenna_1_avg"]) == pytest.approx(3.0, abs=0.05)
    assert only_chan[5]["antenna_2_avg"] == clean[5]["antenna_2_avg"]


# The sixteen antenna types of the study are callable with a pointing direction and peak at 0 dB
def test_antenna_types():
    from backend.synthetic import ANTENNAS, SIDELOBES
    from backend.metrics import beamwidth_deg, hemisphere_grid, main_lobe, sidelobe_level
    gt, gp = hemisphere_grid(2)
    assert list(ANTENNAS) == ["dipole", "waveguide", "vivaldi", "patch", "corner_reflector", "small_horn", "horn", "dish", "array_3x3", "array_4x4",
                              "array_5x5", "array_6x6", "array", "array_10x10", "array_12x12", "fan"]
    for name, f in ANTENNAS.items():
        z = f(gt, gp, 20, 45)
        assert z.shape == gt.shape and z.max() == pytest.approx(0, abs=0.5), name
    assert ANTENNAS["array_4x4"](gt, gp, 30, 45).max() == pytest.approx(0, abs=0.2)  # a beam direction MATLAB did not compute: our formula stands in
    widths = {n: beamwidth_deg(ANTENNAS[n](gt, gp, 0, 0), gt, gp) for n in ANTENNAS}
    assert 27 < widths["horn"] < widths["small_horn"] < widths["corner_reflector"] < widths["patch"] < 62  # the small horn and the corner reflector fill the gap between horn and patch
    # the arrays are the types with a regular set of sidelobes, about 13 dB down, from a 35 degree beam (3 x 3) to an 8 degree one (12 x 12)
    for name in SIDELOBES:
        z = ANTENNAS[name](gt, gp, 0, 0)
        assert -15 < sidelobe_level(z, main_lobe(z, gt, gp), gt, theta_max=75) < -11, name
    squares = [widths[n] for n in SIDELOBES if n != "fan"]
    assert squares == sorted(squares, reverse=True) and squares[0] == pytest.approx(35, abs=2) and squares[-1] == pytest.approx(8.5, abs=1.5)


# The test antennas computed by MATLAB's toolboxes (scripts/reference_patterns.m), read as functions of the dome angles
def test_matlab_reference_patterns():
    from backend.metrics import beam_direction, hemisphere_grid
    from backend.synthetic import FORMULAS, reference_patterns
    ref = reference_patterns()
    GT, GP = hemisphere_grid(2)
    assert len(ref) == 16
    for name in set(ref) - {"dipole"}:  # every beam points at the top; a dipole has no single beam
        values = ref[name](GT, GP, 0, 0)
        assert values.max() == pytest.approx(0, abs=0.05), name  # relative to the peak
        assert angular_distance(*beam_direction(values, GT, GP), 0, 0) < (10 if name == "vivaldi" else 3), name  # the Vivaldi's beam is wide and a little lopsided
    assert ref["dipole"](0, 0, 0, 0) > -1 and ref["dipole"](90, 0, 0, 0) < -15  # lying flat along phi = 0: strongest at the top, a null along its axis
    # a single antenna is turned to where it should point
    assert angular_distance(*beam_direction(ref["horn"](GT, GP, 30, 45), GT, GP), 30, 45) < 3
    # MATLAB's arrays are our own array formula in every beam direction of the study, wherever the pattern is above -30 dB
    for name in ("array_3x3", "array_4x4", "array", "array_12x12", "fan"):
        for t0, p0 in [(0, 0), (20, 45), (20, 225), (40, 100), (40, 280), (55, 160)]:
            ours = FORMULAS[name](GT, GP, t0, p0)
            ours, strong = ours - ours.max(), ours > ours.max() - 30
            assert np.abs(ref[name](GT, GP, t0, p0) - ours)[strong].max() < 0.5, (name, t0, p0)
    with pytest.raises(ValueError):
        ref["array_4x4"](GT, GP, 33, 10)  # an array only has the beam directions MATLAB computed


# per_slot: a node keeps its errors when other slots are filled or emptied
def test_per_slot_errors_do_not_depend_on_the_other_slots():
    from backend.synthetic import draw_node_errors
    few = {3: (10.0, 0.0), 7: (20.0, 90.0)}
    many = {1: (5.0, 0.0), 3: (10.0, 0.0), 5: (15.0, 45.0), 7: (20.0, 90.0)}
    a, b = draw_node_errors(few, seed=4, per_slot=True), draw_node_errors(many, seed=4, per_slot=True)
    assert a[0][3] == b[0][3] and a[1][7] == b[1][7]
    assert a[0][3] != draw_node_errors(few, seed=5, per_slot=True)[0][3]

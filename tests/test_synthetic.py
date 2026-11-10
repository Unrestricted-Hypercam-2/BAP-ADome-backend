# Tests for the synthetic patterns, the synthetic frame format, the synthetic slot layouts and the detector model round trip.
import numpy as np
import pytest

from dome.detector import counts_to_dbm, dbm_to_counts
from dome.geom import angular_distance
from dome.synthetic import airy_db, beam_db, candidate_grid, nonuniform_subset, synthetic_frame, uniform_subset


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
                            "antenna_1_max_dev", "antenna_2_max_dev"}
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


# k slots with most of them packed around a chosen direction, the rest spread over the dome
def test_nonuniform_subset_concentrates_near_target():
    positions = candidate_grid(200)
    active = nonuniform_subset(positions, 36, theta0=30, phi0=45)
    assert len(active) == 36 and active <= set(positions)
    near = sum(angular_distance(*positions[p], 30, 45) < 25 for p in active)
    assert near >= 18  # at least half within 25 degrees of the target
    assert any(angular_distance(*positions[p], 30, 45) > 60 for p in active)  # but the far side is not empty

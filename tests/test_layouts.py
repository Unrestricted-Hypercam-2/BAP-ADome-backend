# Tests for the synthetic layouts: spread, size and that the dense part sits around the beam.
import numpy as np
import pytest

from backend.geom import angular_distance
from backend.layouts import candidate_grid, nonuniform_subset, uniform_subset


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

import numpy as np
import pytest

from backend.fake import beam_db, counts_to_dbm, dbm_to_counts, fake_measurement
from backend.geom import angular_distance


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


def test_fake_measurement_format():
    positions = {1: (0.0, 0.0), 2: (40.0, 90.0), 3: (60.0, 200.0)}
    data = fake_measurement(positions, missing=[3])
    assert set(data) == {1, 2}  # pogo 3 is missing
    assert set(data[1]) == {"pogo_ID", "node_ID", "antenna_1_avg", "antenna_2_avg",
                            "antenna_1_max_dev", "antenna_2_max_dev"}
    assert all(isinstance(v, int) for v in data[1].values())
    assert data[1]["antenna_1_avg"] > data[2]["antenna_1_avg"]  # pogo 1 is on boresight

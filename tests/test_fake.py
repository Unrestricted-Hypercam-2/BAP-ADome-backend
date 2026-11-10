# Tests for the fake beams, the detector model round trip and the fake measurement format.
import numpy as np
import pytest

from dome.detector import counts_to_dbm, dbm_to_counts
from dome.synthetic import airy_db, beam_db, synthetic_frame
from dome.geom import angular_distance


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

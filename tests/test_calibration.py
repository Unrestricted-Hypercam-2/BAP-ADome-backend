# Checks the per-node calibration: one offset per node from a frame with a known source, stored per session, applied on reconstruction.
import numpy as np
import pytest

from backend.calibration import equal_expected, offsets_from_frame
from backend.synthetic import beam_db, synthetic_frame
from backend.pipeline import process_frame, reconstruct_frame, reprocess_frame
from backend.positions import load_positions
from backend.storage import Storage

ERRORS = {3: 2.0, 17: -1.5}  # per-node gain errors injected into the fake detector, dB


@pytest.fixture(scope="module")
def positions():
    return load_positions("config/slots_old36.csv")


# A noise-free frame of a wide reference antenna at the zenith, with known gain errors and the true expected level per
# node, gives back exactly those errors
def test_offsets_from_frame(positions):
    frame = synthetic_frame(positions, 0, 0, 2, noise_db=0, node_offsets=ERRORS)
    expected = {p: beam_db(t, f, 0, 0, 2) for p, (t, f) in positions.items()}  # peak_dbm = 0
    offsets = offsets_from_frame(frame, expected)
    assert set(offsets) == set(frame)
    assert offsets[3] == pytest.approx(2.0, abs=0.05) and offsets[17] == pytest.approx(-1.5, abs=0.05)  # ADC step ~0.03 dB
    assert max(abs(v) for p, v in offsets.items() if p not in ERRORS) < 0.05


# Nodes in a weak part of the reference pattern (more than weak_db below the strongest expected level) get no offset:
# there the detector floor, not the node's gain, sets the reading
def test_weak_nodes_are_not_calibrated(positions):
    t3, f3 = positions[3]  # a 30 degree beam aimed at node 3: 27 of the 36 slots are more than 20 dB down
    frame = synthetic_frame(positions, t3, f3, 20, noise_db=0, node_offsets=ERRORS)
    expected = {p: beam_db(t, f, t3, f3, 20) for p, (t, f) in positions.items()}
    weak = {p for p, e in expected.items() if e < max(expected.values()) - 20}
    assert len(weak) == 27 and 3 not in weak and 17 not in weak
    offsets = offsets_from_frame(frame, expected)
    assert set(offsets) == set(frame) - weak
    assert offsets[3] == pytest.approx(2.0, abs=0.05)
    assert set(offsets_from_frame(frame, expected, weak_db=None)) == set(frame)  # the check can be switched off


# Offsets survive a round trip, a session without any gives an empty dict, latest_offsets finds the newest set
def test_storage_offsets(positions, tmp_path):
    store = Storage(tmp_path / "t.db")
    s1 = store.new_session(positions, set(positions))
    assert store.load_offsets(s1) == {} and store.latest_offsets() == (None, {})
    store.set_offsets(s1, {3: 2.0, 17: -1.5})
    assert store.load_offsets(s1) == {3: 2.0, 17: -1.5}
    store.set_offsets(s1, {3: 1.0})  # replaces, does not merge
    assert store.load_offsets(s1) == {3: 1.0}
    s2 = store.new_session(positions, set(positions))
    assert store.latest_offsets() == (s1, {3: 1.0})
    assert store.load_offsets(s2) == {}


# With the offsets applied, the reconstructed values at the faulty nodes match a frame without errors
def test_reconstruct_with_offsets(positions):
    clean = synthetic_frame(positions, 30, 45, 20, noise_db=0)
    faulty = synthetic_frame(positions, 30, 45, 20, noise_db=0, node_offsets=ERRORS)
    ref = reconstruct_frame(clean, positions, set(positions))
    raw = reconstruct_frame(faulty, positions, set(positions))
    fixed = reconstruct_frame(faulty, positions, set(positions), offsets=ERRORS)
    assert np.abs(raw["values_db"] - ref["values_db"]).max() > 1.4  # the errors are visible without correction
    assert fixed["values_db"] == pytest.approx(ref["values_db"], abs=0.05)


# process_frame and reprocess_frame use the offsets stored with the session
def test_pipeline_uses_session_offsets(positions, tmp_path):
    store = Storage(tmp_path / "t.db")
    session = store.new_session(positions, set(positions))
    store.set_offsets(session, ERRORS)
    faulty = synthetic_frame(positions, 30, 45, 20, noise_db=0, node_offsets=ERRORS)
    ref = reconstruct_frame(synthetic_frame(positions, 30, 45, 20, noise_db=0), positions, set(positions))
    live = process_frame(faulty, positions, set(positions), store, session, frame_id=1)
    again = reprocess_frame(store, session, 1)
    assert live["values_db"] == pytest.approx(ref["values_db"], abs=0.05)
    assert again["values_db"] == pytest.approx(ref["values_db"], abs=0.05)


# Equal illumination: offsets are deviations from the frame mean, so they sum to zero and the injected errors stand out
def test_equal_expected(positions):
    frame = synthetic_frame(positions, noise_db=0, pattern=lambda t, p: 0 * t - 10, node_offsets=ERRORS)  # flat -10 dB source
    offsets = offsets_from_frame(frame, equal_expected(frame))
    assert sum(offsets.values()) == pytest.approx(0, abs=1e-9)
    assert offsets[3] - offsets[1] == pytest.approx(2.0, abs=0.05) and offsets[17] - offsets[1] == pytest.approx(-1.5, abs=0.05)

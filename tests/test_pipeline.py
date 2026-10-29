# Tests for the frame pipeline: one fake frame through store, check, convert and reconstruct, and re-running it.
import matplotlib
import numpy as np
import pytest

from backend.fake import beam_db, fake_measurement
from backend.pipeline import process_frame, reconstruct_frame, reprocess_frame
from backend.plot import plot_dome
from backend.positions import load_positions
from backend.reconstruct import cubic_old, peak_error
from backend.storage import Storage

matplotlib.use("Agg")


@pytest.fixture(scope="module")
def positions():
    return load_positions("config/slots_old36.csv")


# A frame with two silent nodes: they are reported missing, the raw data is stored, the beam comes out where it was
def test_process_frame(positions, tmp_path):
    active = set(positions)
    data = fake_measurement(positions, 30, 45, 20, missing=[3, 17])
    store = Storage(tmp_path / "t.db")
    session = store.new_session(positions, active)
    out = process_frame(data, positions, active, store, session, frame_id=1)
    assert out["missing"] == [3, 17]
    assert out["unexpected"] == [] and out["unknown"] == []
    assert len(out["received"]) == 34
    assert store.load_frame(session, 1) == data
    assert out["pattern"].shape == out["theta"].shape
    angle, _ = peak_error(out["pattern"], beam_db(out["theta"], out["phi"], 30, 45, 20), out["theta"], out["phi"])
    assert angle < 5


# Re-running a stored frame gives the same result as the live run, and can use another method
def test_reprocess_frame(positions, tmp_path):
    store = Storage(tmp_path / "t.db")
    session = store.new_session(positions, set(positions))
    live = process_frame(fake_measurement(positions, 30, 45, 20), positions, set(positions), store, session, 7)
    again = reprocess_frame(store, session, 7)
    assert np.array_equal(again["pattern"], live["pattern"])
    other = reprocess_frame(store, session, 7, method=cubic_old)
    assert not np.array_equal(other["pattern"], live["pattern"])


# Nothing arrived: no pattern, everything missing, nothing crashes
def test_reconstruct_frame_empty(positions):
    out = reconstruct_frame({}, positions, set(positions))
    assert out["pattern"] is None
    assert out["missing"] == sorted(positions)


# Dome plot draws without error and returns the mesh for a colorbar
def test_plot_dome(positions):
    import matplotlib.pyplot as plt
    out = reconstruct_frame(fake_measurement(positions, 30, 45, 20), positions, set(positions))
    ax = plt.figure().add_subplot(projection="polar")
    mesh = plot_dome(ax, out["theta"], out["phi"], out["pattern"], points=(out["point_theta"], out["point_phi"]))
    assert mesh is not None
    plt.close("all")

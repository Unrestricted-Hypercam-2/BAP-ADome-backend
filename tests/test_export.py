# Checks the session export: CSV rows and MATLAB arrays carry the slot id, the node id and the power with the session's offsets applied.
import csv

import numpy as np
import pytest
from scipy.io import loadmat

from backend.export import export_csv, export_mat
from backend.detector import total_power_db
from backend.synthetic import synthetic_frame
from backend.positions import load_positions
from backend.storage import Storage


@pytest.fixture
def store(tmp_path):
    pos = load_positions("config/slots_old36.csv")
    s = Storage(tmp_path / "t.db")
    session = s.new_session(pos, set(pos), "export test")
    s.add_frame(session, 1, synthetic_frame(pos, 30, 45, 20, noise_db=0))
    s.add_frame(session, 2, synthetic_frame(pos, 30, 45, 20, noise_db=0, missing=[3]))
    s.set_offsets(session, {5: 2.0})
    return s, session, pos


# CSV: 36 + 35 rows, node 5's power is 2 dB below its raw conversion because of the offset
def test_export_csv(store, tmp_path):
    s, session, pos = store
    assert export_csv(s, session, tmp_path / "s.csv") == 71
    rows = list(csv.DictReader(open(tmp_path / "s.csv")))
    r5 = next(r for r in rows if r["frame"] == "1" and r["pogo_id"] == "5")
    raw = total_power_db([s.load_frame(session, 1)[5]])[0]
    assert float(r5["power_db"]) == pytest.approx(raw - 2.0, abs=1e-6)
    assert float(r5["theta_deg"]) == pos[5][0]
    t, f = np.radians(pos[5][0]), np.radians(pos[5][1])  # the same direction also as u, v and as azimuth and elevation (MATLAB's uv2azel)
    assert float(r5["u"]) == pytest.approx(np.sin(t) * np.cos(f), abs=1e-6) and float(r5["v"]) == pytest.approx(np.sin(t) * np.sin(f), abs=1e-6)
    assert np.sin(np.radians(float(r5["el_deg"]))) == pytest.approx(float(r5["v"]), abs=1e-6)
    assert np.tan(np.radians(float(r5["az_deg"]))) == pytest.approx(float(r5["u"]) / np.cos(t), abs=1e-6)
    assert r5["node_id"] == str(s.load_frame(session, 1)[5]["node_ID"])  # which board sat in the slot, next to the slot's own id


# .mat: frames x nodes arrays with NaN for the silent node, readable by scipy (and MATLAB)
def test_export_mat(store, tmp_path):
    s, session, _ = store
    export_mat(s, session, tmp_path / "s.mat")
    m = loadmat(tmp_path / "s.mat", squeeze_me=True)
    assert m["power_db"].shape == (2, 36) and list(m["frame_id"]) == [1, 2] and m["node_id"].shape == (2, 36)
    assert np.isnan(m["power_db"][1, list(m["pogo_id"]).index(3)]) and not np.isnan(m["power_db"][0]).any()
    assert m["u"].shape == m["v"].shape == m["az_deg"].shape == m["el_deg"].shape == (36,)
    assert np.allclose(m["u"], np.sin(np.radians(m["theta_deg"])) * np.cos(np.radians(m["phi_deg"])))

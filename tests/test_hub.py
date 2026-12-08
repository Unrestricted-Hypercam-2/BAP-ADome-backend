# Checks the hub command line as a real subprocess (the verbs that need no broker), the node-count study, and the advisor in its three forms.
import csv
import re
import subprocess
import sys

import matplotlib
import numpy as np
import pytest

from backend.synthetic import synthetic_frame
from backend.positions import load_positions
from backend.storage import Storage

matplotlib.use("Agg")
HUB = ["scripts/hub.py"]


# A database with one session holding two fake frames
@pytest.fixture
def db(tmp_path):
    pos = load_positions("config/slots_old36.csv")
    store = Storage(tmp_path / "t.db")
    session = store.new_session(pos, set(pos), "test", freq_ghz=28)
    store.add_frame(session, 7, synthetic_frame(pos, 30, 45, 20))
    store.add_frame(session, 8, synthetic_frame(pos, 0, 0, 20, missing=[3]))
    return tmp_path / "t.db"


def run(*argv):
    r = subprocess.run([sys.executable, *HUB, *argv], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


# sessions lists the session with its frame count; reprocess writes a PNG and reports the missing node
def test_sessions_and_reprocess(db, tmp_path):
    listing = run("sessions", "--db", str(db))
    assert "session 1" in listing and "frames 2" in listing and "frame 8  35 nodes" in listing and "28 GHz" in listing
    out = run("reprocess", "--session", "1", "--frame", "8", "--method", "sh_fit", "--cut", "--3d", "--db", str(db), "--out", str(tmp_path / "png"))
    assert "missing [3]" in out and "peak at theta" in out
    assert (tmp_path / "png" / "session1_frame8_sh_fit.png").exists()
    assert (tmp_path / "png" / "session1_frame8_sh_fit_cut.png").exists()
    assert (tmp_path / "png" / "session1_frame8_sh_fit_3d.png").exists()
    for view in ("uv", "azel"):  # the same frame on the u-v plane and in azimuth and elevation
        out = run("reprocess", "--session", "1", "--frame", "8", "--view", view, "--db", str(db), "--out", str(tmp_path / "png"))
        assert (tmp_path / "png" / f"session1_frame8_rbf_{view}.png").exists(), out


# A frame nobody answered is refused, not stored
def test_reprocess_unknown_frame(db):
    r = subprocess.run([sys.executable, *HUB, "reprocess", "--session", "1", "--frame", "99", "--db", str(db)], capture_output=True, text=True)
    assert r.returncode != 0 and "no frame 99" in r.stderr


def test_empty_frame_not_stored(tmp_path):
    sys.path.insert(0, "scripts")
    sys.argv = ["hub", "sessions", "--db", str(tmp_path / "e.db")]  # hub.py parses argv at import; 'sessions' is harmless
    import hub
    pos = load_positions("config/slots_old36.csv")
    store = Storage(tmp_path / "e.db")
    session = store.new_session(pos, set(pos))
    assert hub.handle_frame({}, 123, pos, set(pos), store, session) is None
    assert store.list_frames(session) == []


# Subgroup 1's CAD export becomes our slot table: the top of the dome is the CAD's +y axis, so its centre slot gets theta 0;
# CAD +x is our x axis (phi 0) and, for a right-handed frame, CAD -z our y axis (phi 90). The CAD's own theta and phi are not used
def test_import_slots(tmp_path):
    from backend.positions import load_positions
    src, out = "data/subgroup1/dome_points_spherical_def.csv", tmp_path / "slots.csv"
    r = subprocess.run([sys.executable, "scripts/import_slots.py", src, "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    pos, cad, table = load_positions(out), list(csv.DictReader(open(src, encoding="utf-8-sig"))), list(csv.DictReader(open(out)))
    assert len(pos) == len(cad) == 747 and "747 slots on 21 panels" in r.stdout
    assert min(t for t, _ in pos.values()) < 0.1 and max(t for t, _ in pos.values()) == pytest.approx(116.7, abs=0.1)
    assert sum(t <= 90 for t, _ in pos.values()) == 542               # the slots above the horizon
    for row, c in zip(table, cad):                                    # same order as the CAD file, traceable to panel and point
        x, y, z, rr = (float(c[k]) for k in ("dx_mm", "dy_mm", "dz_mm", "r_mm"))
        t, f = np.radians(float(row["theta_deg"])), np.radians(float(row["phi_deg"]))
        assert row["panel"] == c["occurrence"] and row["point"] == c["point"]
        assert np.allclose([np.sin(t) * np.cos(f), np.sin(t) * np.sin(f), np.cos(t)], [x / rr, -z / rr, y / rr], atol=2e-4)


# The denser export of 7 Dec 2026 (61 slots on a hexagonal panel) has other columns: the points in the CAD's own origin and
# their r, theta, phi about the centre of the sphere. The table it gives has the same frame: a sphere fitted to the points
# alone gives the same directions
def test_import_slots_of_the_denser_dome(tmp_path):
    from backend.positions import load_positions
    src, out = "data/subgroup1/dome_points_spherical_oversampled.csv", tmp_path / "slots.csv"
    r = subprocess.run([sys.executable, "scripts/import_slots.py", src, "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    pos, cad = load_positions(out), list(csv.DictReader(open(src, encoding="utf-8-sig")))
    theta = np.array([t for t, _ in pos.values()])
    assert len(pos) == len(cad) == 1107 and "1107 slots on 21 panels (15 with 61, 6 with 32)" in r.stdout
    assert theta.min() < 0.1 and theta.max() == pytest.approx(117.7, abs=0.1)
    assert (theta <= 90).sum() == 802 and (theta <= 60).sum() == 392
    p = np.array([[float(c[k]) for k in ("x_mm", "y_mm", "z_mm")] for c in cad])
    sol = np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0]   # sphere through the points
    u = (p - sol[:3]) / np.linalg.norm(p - sol[:3], axis=1)[:, None]
    t, f = np.radians(theta), np.radians([f for _, f in pos.values()])
    assert np.allclose(np.c_[np.sin(t) * np.cos(f), np.sin(t) * np.sin(f), np.cos(t)], np.c_[u[:, 0], -u[:, 2], u[:, 1]], atol=2e-3)


# The slots to fill for a number of nodes: that many of the dome's slots within the given angle from the top, written as
# an active set the hub can read, and drawn on the picture of all slots
def test_export(db, tmp_path):
    out = run("export", "--session", "1", "--db", str(db), "--out", str(tmp_path / "x"))
    assert "71 readings" in out and (tmp_path / "x" / "session1.csv").exists()
    run("export", "--session", "1", "--format", "mat", "--frame", "8", "--db", str(db), "--out", str(tmp_path / "x"))
    assert (tmp_path / "x" / "session1.mat").exists()
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "9", "--db", str(db)], capture_output=True, text=True)
    assert r.returncode != 0 and "no session 9" in r.stderr


# The advisor page: one answer for the chosen kind of antenna (an array with sidelobes unless a single beam is chosen), the
# same number as backend/advisor.py, the expected errors, a chart, and a plain message instead of a crash on bad input
def test_placeholder_warning(db, tmp_path):
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "1", "--db", str(db), "--out", str(tmp_path)], capture_output=True, text=True)
    assert "detector constants are placeholders" in r.stderr
    r = subprocess.run([sys.executable, *HUB, "sessions", "--db", str(db)], capture_output=True, text=True)
    assert "placeholders" not in r.stderr


# The self-contained advisor page carries the study's curves and the calculation, with nothing left to fill in; the
# calculation in the page is the one of backend/advisor.py, so run in a JavaScript engine it gives the same numbers
def test_plot_uv_puts_the_beam_where_it_points():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from backend.metrics import hemisphere_grid
    from backend.plot import plot_uv
    from backend.synthetic import beam_db
    gt, gp = hemisphere_grid(2)
    fig, ax = plt.subplots()
    mesh = plot_uv(ax, gt, gp, beam_db(gt, gp, 30, 90, 20))
    xy = mesh.get_coordinates().reshape(-1, 2)[np.argmax(mesh.get_array())]
    assert list(xy) == pytest.approx([0.0, 0.5], abs=0.02) and ax.get_xlabel().startswith("u") and ax.get_ylabel().startswith("v")
    plt.close(fig)


# Azimuth and elevation as the previous dome's MATLAB code plots them (uv2azel on the dome's u and v): sin(el) = v,
# tan(az) = u / sqrt(1 - u^2 - v^2), the top of the dome in the centre. MathWorks' own example: u = 0.5, v = 0 is az 30, el 0
@pytest.mark.parametrize("phi0, az_el", [(0, [30.0, 0.0]), (90, [0.0, 30.0])])
def test_plot_azel_puts_the_beam_where_it_points(phi0, az_el):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from backend.metrics import hemisphere_grid
    from backend.plot import plot_azel
    from backend.synthetic import beam_db
    gt, gp = hemisphere_grid(2)
    fig, ax = plt.subplots()
    mesh = plot_azel(ax, gt, gp, beam_db(gt, gp, 30, phi0, 20))
    xy = mesh.get_coordinates().reshape(-1, 2)[np.argmax(mesh.get_array())]
    assert list(xy) == pytest.approx(az_el, abs=1.0) and "Azimuth" in ax.get_xlabel() and "Elevation" in ax.get_ylabel()
    plt.close(fig)


# With measured points the azimuth-elevation plot stops at the outermost node, as the previous dome's plots do
def test_plot_azel_is_blank_beyond_the_nodes():
    import matplotlib.pyplot as plt
    from backend.metrics import hemisphere_grid
    from backend.plot import plot_azel
    from backend.synthetic import beam_db
    gt, gp = hemisphere_grid(2)
    full = plot_azel(plt.figure().add_subplot(), gt, gp, beam_db(gt, gp))
    cut = plot_azel(plt.figure().add_subplot(), gt, gp, beam_db(gt, gp), points=(np.array([0.0, 40.0, 60.0]), np.array([0.0, 90.0, 200.0])))
    assert full.get_coordinates()[..., 1].max() == pytest.approx(90) and cut.get_coordinates()[..., 1].max() == pytest.approx(60)  # highest elevation drawn
    plt.close("all")


def test_plot_uv_is_blank_beyond_the_nodes():
    import matplotlib.pyplot as plt
    from backend.metrics import hemisphere_grid
    from backend.plot import plot_uv
    from backend.synthetic import beam_db
    gt, gp = hemisphere_grid(2)
    full = plot_uv(plt.figure().add_subplot(), gt, gp, beam_db(gt, gp))
    cut = plot_uv(plt.figure().add_subplot(), gt, gp, beam_db(gt, gp), points=(np.array([0.0, 40.0, 60.0]), np.array([0.0, 90.0, 200.0])))
    assert full.get_coordinates()[..., 0].max() == pytest.approx(1) and cut.get_coordinates()[..., 0].max() == pytest.approx(np.sin(np.radians(60)))  # largest u drawn
    plt.close("all")


def test_samples_reach_the_nodes(tmp_path, monkeypatch):
    sys.path.insert(0, "scripts")
    sys.argv = ["hub", "sessions", "--db", str(tmp_path / "s.db")]
    import hub, mqtt_measure
    seen = []
    monkeypatch.setattr(mqtt_measure, "run", lambda active, n_samples, broker=None: (seen.append(n_samples), ({}, 1))[1])
    args = hub.p.parse_args(["measure", "--samples", "50", "--active", "config/active_example.csv", "--db", str(tmp_path / "s.db"), "--out", str(tmp_path)])
    hub.cmd_measure(args)
    assert seen == [50] and hub.p.parse_args(["measure"]).samples == 10


# measure --export writes the session to a file straight after the measurement, CSV unless .mat is asked for, the
# same file hub.py export would write; without the flag nothing is exported
def test_measure_can_export_at_once(tmp_path, monkeypatch):
    sys.path.insert(0, "scripts")
    sys.argv = ["hub", "sessions", "--db", str(tmp_path / "s.db")]
    import hub, mqtt_measure
    positions = load_positions("config/slots_old36.csv")
    monkeypatch.setattr(mqtt_measure, "run", lambda active, n_samples, broker=None: (synthetic_frame(positions, 30, 45, 20), 7))
    common = ["--db", str(tmp_path / "s.db"), "--out", str(tmp_path)]
    active = tmp_path / "active.csv"
    active.write_text("pogo_id\n" + "\n".join(str(k) for k in positions))
    hub.cmd_measure(hub.p.parse_args(["measure", "--active", str(active), *common]))
    assert not list(tmp_path.glob("session*.csv"))
    hub.cmd_measure(hub.p.parse_args(["measure", "--active", str(active), "--export", *common]))
    rows = list(csv.DictReader(open(tmp_path / "session2.csv")))
    assert len(rows) == 36 and rows[0]["frame"] == "7" and {"antenna_1_avg", "power_db"} <= set(rows[0])
    hub.cmd_measure(hub.p.parse_args(["measure", "--active", str(active), "--export", "mat", *common]))
    assert (tmp_path / "session3.mat").exists()


# The processing walkthrough draws its five figures, and in its example calibration lowers the main-lobe error

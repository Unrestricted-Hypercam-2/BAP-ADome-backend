# Checks the hub command line as a real subprocess (the verbs that need no broker), the node-count study, and the advisor in its three forms.
import csv
import subprocess
import sys

import matplotlib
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


# The node sweep runs end to end on a tiny setting and writes the CSV and the figure the advisor and the thesis use
def test_sweep_nodes(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--types", "horn", "--nodes", "15", "30", "--seeds", "1", "--step", "6", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "nodes_sweep.csv")))
    assert len(rows) == 2 * 4 * 2 and (tmp_path / "nodes_horn.png").exists()
    rbf30 = {int(x["calibrated"]): float(x["rms_mean"]) for x in rows if x["method"] == "RBF" and x["nodes"] == "30"}
    assert rbf30[1] < rbf30[0]  # calibration removes the 2 dB node errors


# The advisor reads the sweep's curves: a 30-degree beam needs a few tens of nodes with RBF, narrower than the references is flagged, an array with sidelobes is out of reach
def test_advise(tmp_path):
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "30", "--error", "1"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    n = int(out.stdout.split("about ")[1].split(" ")[0])
    assert 15 <= n <= 60 and "uncalibrated: not reached" in out.stdout
    out = subprocess.run([sys.executable, "scripts/advise.py", "--aperture", "4.6", "--error", "1"], capture_output=True, text=True)
    assert "narrower" in out.stdout and "array with sidelobes" in out.stdout and "study): not reached" in out.stdout
    out = subprocess.run([sys.executable, "scripts/advise.py", "--error", "1"], capture_output=True, text=True)
    assert out.returncode != 0 and "exactly one" in out.stderr
    out = subprocess.run([sys.executable, "scripts/advise.py", "--size-cm", "2.14", "--freq-ghz", "28", "--error", "1"], capture_output=True, text=True)
    assert "aperture 2.0 wavelengths, beamwidth 30 deg" in out.stdout and "spread evenly" in out.stdout  # 2.14 cm at 28 GHz is two wavelengths
    assert "fewest nodes: Lobe+RBF" in out.stdout  # the method that needs the fewest nodes is named when it is not the one asked for
    out = subprocess.run([sys.executable, "scripts/advise.py", "--chart", str(tmp_path / "g.png")], capture_output=True, text=True)
    assert out.returncode == 0 and (tmp_path / "g.png").exists(), out.stderr  # the guideline figure


# The variants set of the sweep runs and writes its own files next to the methods' ones
def test_sweep_variants(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "variants", "--types", "narrow_horn", "--nodes", "20", "--seeds", "1", "--step", "6",
                        "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "variants_sweep.csv")))
    assert len(rows) == 7 * 2 and (tmp_path / "variants_narrow_horn.png").exists()


# export writes the CSV and the .mat of a session into --out, and refuses an unknown session
def test_export(db, tmp_path):
    out = run("export", "--session", "1", "--db", str(db), "--out", str(tmp_path / "x"))
    assert "71 readings" in out and (tmp_path / "x" / "session1.csv").exists()
    run("export", "--session", "1", "--format", "mat", "--frame", "8", "--db", str(db), "--out", str(tmp_path / "x"))
    assert (tmp_path / "x" / "session1.mat").exists()
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "9", "--db", str(db)], capture_output=True, text=True)
    assert r.returncode != 0 and "no session 9" in r.stderr


# The advisor page: the same answer as the command line, a chart, and a plain message instead of a crash on bad input
def test_advise_page():
    sys.path.insert(0, "scripts")
    import advise_page
    from backend.advisor import Advisor
    adv = Advisor()
    page = advise_page.render({"size_cm": "2.14", "freq_ghz": "28", "error": "1"}, adv)  # two wavelengths, a 30 degree beam
    n = int(page.split("<strong>about ")[1].split(" ")[0])
    assert n == adv.advise(30.0, 1.0)["calibrated"] or abs(n - 30) <= 3
    assert "data:image/png;base64," in page and "Without calibration: not reached" in page
    assert "must be a number" in advise_page.render({"size_cm": "abc"}, adv)
    assert "must be between" in advise_page.render({"error": "-1"}, adv)
    assert "<script>" not in advise_page.render({"size_cm": "<script>", "method": "<script>"}, adv)  # input is escaped
    assert "lower bound" in advise_page.render({"size_cm": "10", "freq_ghz": "28"}, adv)  # a 6 degree beam is outside the study


# While the detector constants are placeholders, every verb that converts counts to dB says so; listing sessions does not
def test_placeholder_warning(db, tmp_path):
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "1", "--db", str(db), "--out", str(tmp_path)], capture_output=True, text=True)
    assert "detector constants are placeholders" in r.stderr
    r = subprocess.run([sys.executable, *HUB, "sessions", "--db", str(db)], capture_output=True, text=True)
    assert "placeholders" not in r.stderr


# The self-contained advisor page carries the study's curves and the calculation, with nothing left to fill in
def test_advise_static():
    sys.path.insert(0, "scripts")
    import advise_static
    from backend.advisor import Advisor
    adv = Advisor()
    page = advise_static.build(adv)
    assert "__DATA__" not in page and "__CORE__" not in page and "function advise(" in page
    d = advise_static.data(adv)
    assert d["methods"] == adv.methods and d["curves"]["RBF"]["horn"][1][0] == adv.lookup[("RBF", "horn", adv.nodes[0], "1")]


# The three additions taken from the 2021 dome paper: errors of the antenna parameters, the far-field limit, and the reverse question
def test_advisor_paper_additions():
    from backend.advisor import Advisor, far_field_cm
    adv = Advisor()
    a = adv.advise(25.0, 1.0)
    direction, width = a["beam_errors"]
    assert 0 <= direction < 6 and 0 <= width < 6                      # degrees, at the advised node count
    assert adv.advise(140.0, 1.0)["beam_errors"] is None               # a doughnut has no single beam to point
    assert far_field_cm(5.0, 28.0) == pytest.approx(46.7, abs=0.1)     # 2 D^2 / wavelength, wavelength 1.07 cm
    few, many = adv.narrowest("RBF", True, 20, 1.0), adv.narrowest("RBF", True, 100, 1.0)
    assert many < few                                                  # more nodes resolve a narrower beam
    assert adv.needed("RBF", True, few, 1.0) <= 20 and adv.narrowest("RBF", False, 41, 1.0) is None  # uncalibrated never reaches 1 dB
    out = subprocess.run([sys.executable, "scripts/advise.py", "--size-cm", "8", "--freq-ghz", "28"], capture_output=True, text=True).stdout
    assert "WARNING: far field starts at" in out
    out = subprocess.run([sys.executable, "scripts/advise.py", "--nodes", "41", "--freq-ghz", "28"], capture_output=True, text=True).stdout
    assert "single beams down to about" in out and "cm at 28 GHz" in out


# The hub hands the number of samples to the measurement call, which takes it as its second argument (default 10)
def test_samples_reach_the_nodes(tmp_path, monkeypatch):
    sys.path.insert(0, "scripts")
    sys.argv = ["hub", "sessions", "--db", str(tmp_path / "s.db")]
    import hub, mqtt_measure
    seen = []
    monkeypatch.setattr(mqtt_measure, "run", lambda active, n_samples, broker=None: (seen.append(n_samples), ({}, 1))[1])
    args = hub.p.parse_args(["measure", "--samples", "50", "--active", "config/active_example.csv", "--db", str(tmp_path / "s.db"), "--out", str(tmp_path)])
    hub.cmd_measure(args)
    assert seen == [50] and hub.p.parse_args(["measure"]).samples == 10


# The processing walkthrough draws its five figures, and in its example calibration lowers the main-lobe error
def test_explain_processing(tmp_path):
    import re
    r = subprocess.run([sys.executable, "scripts/explain_processing.py", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert len(list(tmp_path.glob("processing_*.png"))) == 6
    without, with_cal = (float(x) for x in re.findall(r"calibration: main-lobe RMS error ([0-9.]+) dB", r.stdout))
    assert with_cal < without and with_cal < 1.0


# The placement study runs end to end on a small case and writes its two figures and two tables
def test_sweep_placement(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_placement.py", "--types", "horn", "--nodes", "20", "40", "--focus", "0", "0.6",
                        "--pos-deg", "0", "3", "--seeds", "1", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert all((tmp_path / f).exists() for f in ("placement_layout.png", "placement_position.png", "placement_layout.csv", "placement_position.csv"))
    rows = list(csv.DictReader(open(tmp_path / "placement_position.csv")))
    err = {(r["position_error_deg"], r["nodes"]): float(r["lobe_mean"]) for r in rows}
    assert err[("3.0", "40")] > err[("0.0", "40")]  # nodes off their tabled position make the main beam worse

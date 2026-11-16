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


# The node sweep runs end to end on a tiny setting and writes the CSV and the figures the advisor and the thesis use.
# Every curve carries the antenna measures: pointing error, beamwidth error and, for a type with sidelobes, their level
def test_sweep_nodes(tmp_path):
    from backend.advisor import Advisor
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--types", "horn", "array_4x4", "--nodes", "15", "30", "--seeds", "1", "--step", "6", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "nodes_sweep.csv")))
    assert len(rows) == 2 * 2 * 5 * 2 and (tmp_path / "nodes_horn.png").exists() and (tmp_path / "nodes_array_4x4.png").exists()
    assert {x["method"] for x in rows} == {"Old cubic", "RBF", "RBF in dB", "Slepian", "Lobe+RBF"}
    rbf30 = {int(x["calibrated"]): float(x["rms_mean"]) for x in rows if x["type"] == "horn" and x["method"] == "RBF" and x["nodes"] == "30"}
    assert rbf30[1] < rbf30[0]  # calibration removes the 2 dB node errors
    for x in rows:
        assert 0 <= float(x["point_mean"]) < 90 and 0 <= float(x["point_rel_mean"]) and 0 <= float(x["width_mean"])   # degrees, % of the beamwidth, %
        assert np.isfinite(float(x["sll_mean"])) == (x["type"] == "array_4x4")                                         # dB; a horn has no sidelobes
    assert Advisor(tmp_path / "nodes_sweep.csv").types == ["horn"]  # a type with sidelobes is no reference for a single beam


# The advisor on the command line: a 30-degree beam needs a few tens of nodes, the targets are named in antenna terms,
# a beam as narrow as the arrays of the study also gets the count for an antenna with sidelobes, and the reverse question works
def test_advise(tmp_path):
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "30"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    n = int(out.stdout.split("about ")[1].split(" ")[0])
    assert 10 <= n <= 60 and "beamwidth within 10 %" in out.stdout and "sidelobe level within 2 dB" in out.stdout
    assert "with sidelobes" not in out.stdout.split("targets:")[1].split("\n", 1)[1]  # no array that wide in the study
    out = subprocess.run([sys.executable, "scripts/advise.py", "--aperture", "4.6"], capture_output=True, text=True)
    assert "narrower" in out.stdout and "if the antenna has sidelobes" in out.stdout  # a 13 degree beam
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "22", "--width", "25", "--pointing", "25", "--sidelobes", "4"], capture_output=True, text=True)
    loose = int(out.stdout.split("if the antenna has sidelobes: about ")[1].split(" ")[0])
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "22"], capture_output=True, text=True)
    assert loose < int(out.stdout.split("if the antenna has sidelobes: about ")[1].split(" ")[0])  # looser targets, fewer nodes
    out = subprocess.run([sys.executable, "scripts/advise.py"], capture_output=True, text=True)
    assert out.returncode != 0 and "exactly one" in out.stderr
    out = subprocess.run([sys.executable, "scripts/advise.py", "--size-cm", "2.14", "--freq-ghz", "28"], capture_output=True, text=True)
    assert "aperture 2.0 wavelengths, beamwidth 30 deg" in out.stdout and "spread evenly" in out.stdout  # 2.14 cm at 28 GHz is two wavelengths
    out = subprocess.run([sys.executable, "scripts/advise.py", "--size-cm", "8", "--freq-ghz", "28"], capture_output=True, text=True).stdout
    assert "WARNING: far field starts at" in out
    out = subprocess.run([sys.executable, "scripts/advise.py", "--nodes", "60", "--freq-ghz", "28"], capture_output=True, text=True).stdout
    assert "single beams down to about" in out and "cm at 28 GHz" in out and "arrays with sidelobes down to about" in out
    out = subprocess.run([sys.executable, "scripts/advise.py", "--chart", str(tmp_path / "g.png")], capture_output=True, text=True)
    assert out.returncode == 0 and (tmp_path / "g.png").exists(), out.stderr  # the guideline figure


# The variants set of the sweep runs and writes its own files next to the methods' ones
def test_sweep_variants(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "variants", "--types", "narrow_horn", "--nodes", "20", "--seeds", "1", "--step", "6",
                        "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "variants_sweep.csv")))
    assert len(rows) == 8 * 2 and (tmp_path / "variants_narrow_horn.png").exists()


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
    page = advise_page.render({"size_cm": "2.14", "freq_ghz": "28"}, adv)  # two wavelengths, a 30 degree beam
    assert int(page.split("<strong>about ")[1].split(" ")[0]) == adv.advise(30.0)["calibrated"]
    assert "data:image/png;base64," in page and "Without calibration: not reached" in page and "has sidelobes" not in page
    narrow = advise_page.render({"size_cm": "2.9", "freq_ghz": "28"}, adv)  # a 22 degree beam, as narrow as the arrays of the study
    assert f'If the antenna has sidelobes: about {adv.advise(60 / (2.9 * 28 / 29.9792458))["sidelobes"]["nodes"]} nodes' in narrow
    loose = advise_page.render({"size_cm": "2.9", "freq_ghz": "28", "width": "25", "point": "25", "sll": "4"}, adv)
    assert int(loose.split("<strong>about ")[1].split(" ")[0]) < int(narrow.split("<strong>about ")[1].split(" ")[0])
    assert "must be a number" in advise_page.render({"size_cm": "abc"}, adv)
    assert "must be between" in advise_page.render({"width": "-1"}, adv)
    assert "<script>" not in advise_page.render({"size_cm": "<script>", "method": "<script>"}, adv)  # input is escaped
    assert "lower bound" in advise_page.render({"size_cm": "10", "freq_ghz": "28"}, adv)  # a 6 degree beam is outside the study


# While the detector constants are placeholders, every verb that converts counts to dB says so; listing sessions does not
def test_placeholder_warning(db, tmp_path):
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "1", "--db", str(db), "--out", str(tmp_path)], capture_output=True, text=True)
    assert "detector constants are placeholders" in r.stderr
    r = subprocess.run([sys.executable, *HUB, "sessions", "--db", str(db)], capture_output=True, text=True)
    assert "placeholders" not in r.stderr


# The self-contained advisor page carries the study's curves and the calculation, with nothing left to fill in; the
# calculation in the page is the one of backend/advisor.py, so run in a JavaScript engine it gives the same numbers
def test_advise_static(tmp_path):
    sys.path.insert(0, "scripts")
    import json
    import shutil
    import advise_static
    from backend.advisor import Advisor
    adv = Advisor()
    page = advise_static.build(adv)
    assert "__DATA__" not in page and "__CORE__" not in page and "function advise(" in page
    d = advise_static.data(adv)
    assert d["methods"] == adv.methods and d["arrays"] == adv.arrays
    assert d["curves"]["width"]["RBF"]["horn"][1][0] == adv.lookup[("width", "RBF", "horn", adv.nodes[0], "1")]
    assert "horn" not in d["curves"]["sll"]["RBF"] and "array" in d["curves"]["sll"]["RBF"]  # only the arrays have a sidelobe level
    if not shutil.which("node"):
        pytest.skip("no JavaScript engine on this computer")
    script = tmp_path / "check.js"
    script.write_text(f"const D = {json.dumps(d)};{advise_static.CORE_JS}"
                      "console.log(JSON.stringify([140, 60, 30, 22, 18, 13].map(h => { const a = advise(D, h, {width: 10, point: 10, sll: 2}, 'RBF');"
                      " return [a.calibrated, a.uncalibrated, a.sidelobes ? a.sidelobes.nodes : null, a.oldDome === null ? null : Math.round(a.oldDome)]; })))")
    got = json.loads(subprocess.run(["node", str(script)], capture_output=True, text=True, check=True).stdout)
    want = []
    for h in (140, 60, 30, 22, 18, 13):
        a = adv.advise(float(h))
        want.append([a["calibrated"], a["uncalibrated"], a["sidelobes"]["nodes"] if a["sidelobes"] else None, None if a["old_dome"] is None else round(a["old_dome"])])
    assert got == want


# The advisor answers in the antenna measures: how many nodes until the beamwidth, the beam direction and, for an
# antenna with sidelobes, the sidelobe level are right to the targets. What must hold whatever the exact curves are:
# a narrower beam, sidelobes and tighter targets all cost nodes, and a 17 dB array is within reach of a few tens of nodes
def test_advisor_antenna_measures():
    from backend.advisor import TARGETS, Advisor, far_field_cm
    adv = Advisor()
    assert TARGETS == {"width": 10.0, "point": 10.0, "sll": 2.0}       # beamwidth %, beam direction % of the beamwidth, sidelobe level dB
    assert adv.arrays == ["array", "array_6x6", "array_5x5", "array_4x4"] and not set(adv.arrays) & set(adv.types)
    a = adv.advise(30.0)
    assert 10 <= a["calibrated"] <= 60 and a["sidelobes"] is None      # a 30 degree single beam; no array that wide in the study
    assert set(a["errors"]) == {"width", "point"} and a["errors"]["width"] <= 10.5 and a["errors"]["point"] <= 10.5  # at the advised count
    assert adv.advise(140.0)["calibrated"] <= 20 < a["calibrated"]     # a doughnut needs fewer nodes than a beam
    assert adv.needed("RBF", True, 22.0) <= adv.needed("RBF", True, 22.0, sidelobes=True)        # sidelobes cost nodes
    assert adv.needed("RBF", True, 26.0, sidelobes=True) < adv.needed("RBF", True, 18.0, sidelobes=True)  # so does a narrower beam
    loose = {"width": 25.0, "point": 25.0, "sll": 4.0}
    assert adv.needed("RBF", True, 22.0, loose, sidelobes=True) < adv.needed("RBF", True, 22.0, sidelobes=True)  # and tighter targets
    assert 20 <= adv.needed("RBF", True, 26.0, sidelobes=True) <= 60   # the 4 x 4 array, 17 dB: the previous dome's 36 nodes measure such sidelobes
    s = adv.advise(22.0)["sidelobes"]
    assert s["nodes"] and set(s["errors"]) == {"width", "point", "sll"} and s["errors"]["sll"] <= 2.1
    assert adv.advise(13.0)["lower_bound"] and not a["lower_bound"]    # narrower than any single beam in the study
    assert far_field_cm(5.0, 28.0) == pytest.approx(46.7, abs=0.1)     # 2 D^2 / wavelength, wavelength 1.07 cm
    few, many = adv.narrowest("RBF", True, 20), adv.narrowest("RBF", True, 100)
    assert many < few and adv.needed("RBF", True, few) <= 20           # more nodes resolve a narrower beam
    assert adv.narrowest("RBF", True, 200, sidelobes=True) < adv.narrowest("RBF", True, 60, sidelobes=True)
    assert adv.narrowest("RBF", True, 15, sidelobes=True) is None      # too few nodes for even the widest array of the study


# The test case of the previous dome: its 36 node positions measure a 17 dB array with sidelobes. The script prints the
# antenna measures of the true and the reconstructed pattern and draws them side by side with the cut through the peak
def test_show_case(tmp_path):
    r = subprocess.run([sys.executable, "scripts/show_case.py", "--save", str(tmp_path / "case.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "case.png").exists() and "array_4x4 on 36 nodes" in r.stdout
    rbf = next(line for line in r.stdout.splitlines() if line.startswith("RBF "))
    width, off, level = (float(x) for x in re.findall(r"(-?[0-9.]+) (?:deg|dB)", rbf)[:3])  # beamwidth, direction off, sidelobe level
    true_width, _, true_level = (float(x) for x in re.findall(r"(-?[0-9.]+) (?:deg|dB)", next(line for line in r.stdout.splitlines() if line.startswith("True pattern")))[:3])
    assert true_width == pytest.approx(26, abs=2) and true_level == pytest.approx(-13, abs=1.5)
    assert abs(width - true_width) < 0.25 * true_width and off < 5 and abs(level - true_level) < 3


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

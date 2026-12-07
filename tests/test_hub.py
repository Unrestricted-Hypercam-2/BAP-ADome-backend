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
def test_show_slots(tmp_path):
    from backend.positions import load_active, load_positions
    r = subprocess.run([sys.executable, "scripts/show_slots.py", "--nodes", "40", "--theta-max", "60", "--save-active", str(tmp_path / "active.csv"),
                        "--save", str(tmp_path / "slots.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    pos = load_positions("config/slots_dome.csv")
    active = load_active(tmp_path / "active.csv", pos)
    assert len(active) == 40 and max(pos[k][0] for k in active) <= 60 and (tmp_path / "slots.png").exists()
    assert "40 of the 272 slots within 60 degrees" in r.stdout


# The integrated error: an error map for one steered beam, and the RMS error over the pattern against the steering angle,
# for the old cubic and RBF, with the number of cases behind every point
# The error map also works with the nodes over the whole dome: a node too low for the reference antenna has no
# correction of its own and takes the common one, as in the node study
def test_integrated_error_on_the_whole_dome(tmp_path):
    r = subprocess.run([sys.executable, "scripts/integrated_error.py", "--type", "array_4x4", "--nodes", "60", "--theta-max", "117", "--map", "36.9", "45", "--only-map",
                        "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "error map" in r.stdout and any(tmp_path.glob("*.png"))


def test_integrated_error(tmp_path):
    r = subprocess.run([sys.executable, "scripts/integrated_error.py", "--nodes", "30", "--steer", "0", "30", "--around", "2", "--seeds", "1", "--turn", "--out", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "error_map.png").exists() and (tmp_path / "error_vs_steering.png").exists() and "RMS" in r.stdout
    rows = list(csv.DictReader(open(tmp_path / "error_vs_steering.csv")))
    assert [(float(x["steer_deg"]), x["method"], x["cases"]) for x in rows] == [(0, "Old cubic", "2"), (0, "RBF", "2"), (30, "Old cubic", "2"), (30, "RBF", "2")]
    assert all(float(x["lobe_mean"]) > 0 and float(x["rms_mean"]) > 0 and float(x["level_mean"]) < 0 for x in rows)  # dB errors, and a level below the peak


# The error map takes several scan states, one row of three panels each: true, reconstructed, difference. Without
# measurement errors and with only the map asked for, the steering study is left out
def test_error_map_of_several_scan_states(tmp_path):
    r = subprocess.run([sys.executable, "scripts/integrated_error.py", "--nodes", "30", "--map", "0", "0", "30", "45", "--no-errors", "--only-map", "--out", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "error_map.png").exists() and not (tmp_path / "error_vs_steering.csv").exists()
    assert r.stdout.count("error map,") == 2 and "theta 30, phi 45" in r.stdout and "no measurement errors" in r.stdout


# The coverage angles on the sphere: the same number of nodes spread down to 60 and to 90 degrees from the top, drawn
# on the dome in 3D; the nodes are further apart when they have to reach further down
def test_show_slots_on_the_sphere(tmp_path):
    r = subprocess.run([sys.executable, "scripts/show_slots.py", "--nodes", "40", "--sphere", "60", "90", "--save", str(tmp_path / "s.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    gap = [float(x) for x in re.findall(r"median spacing ([0-9.]+)", r.stdout)]
    assert (tmp_path / "s.png").exists() and len(gap) == 2 and gap[0] < gap[1]


# Old dome against new dome in 3D: the other table's positions on the left, as many of our slots filled on the
# right, spread as far down as the other table goes (64 degrees for the previous dome's 36 positions)
def test_show_slots_against_the_old_dome(tmp_path):
    r = subprocess.run([sys.executable, "scripts/show_slots.py", "--against", "config/slots_old36.csv", "--save", str(tmp_path / "o.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "o.png").exists() and "36 positions down to 64 degrees" in r.stdout and "36 of 302 slots" in r.stdout


# The errors per steering angle that the node study keeps are drawn and tabulated per antenna
def test_steering_errors(tmp_path):
    r = subprocess.run([sys.executable, "scripts/steering_errors.py", "--save", str(tmp_path / "s.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "s.png").exists() and "53.1" in r.stdout and "4 x 4 array" in r.stdout  # u = 0.8 is 53.1 degrees


# The comparison of how far down the nodes go reads every stored run and draws the errors against that angle
def test_compare_coverage(tmp_path):
    r = subprocess.run([sys.executable, "scripts/compare_coverage.py", "--save", str(tmp_path / "coverage.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "coverage.png").exists() and "to 60" in r.stdout and "to 70" in r.stdout and "to 90" in r.stdout
    assert "only as far down as the nodes go" in r.stdout   # and the same runs scored inside the covered part
    edge = subprocess.run([sys.executable, "scripts/compare_coverage.py", "--steer", "53.1", "--rows", "lobe", "point", "width", "--save", str(tmp_path / "edge.png")],
                          capture_output=True, text=True)   # the antenna measures for the beam at the edge of the scan range alone
    assert edge.returncode == 0, edge.stderr
    assert (tmp_path / "edge.png").exists() and "steered to 53.1" in edge.stdout and "beam direction" in edge.stdout


# The node sweep on a slot table can be limited to the slots within an angle of the top, while the errors are scored
# out to another angle: that is how the coverage of the dome is compared for the same number of nodes
def test_sweep_nodes_coverage(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "shown", "--types", "array_4x4", "--nodes", "30", "--seeds", "1", "--step", "6",
                        "--positions", "config/slots_dome.csv", "--theta-max", "60", "--score-max", "75", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "272 positions out to 60 degrees" in r.stdout and "scored out to 75 degrees" in r.stdout
    rows = list(csv.DictReader(open(tmp_path / "shown_sweep.csv")))
    assert {x["method"] for x in rows} == {"Old cubic", "RBF"} and len(rows) == 2 * 2


# The node sweep runs end to end on a tiny setting and writes the CSV and the figures the advisor and the thesis use.
# Every curve carries the antenna measures: pointing error, beamwidth error and, for a type with sidelobes, their level
def test_sweep_nodes(tmp_path):
    from backend.advisor import Advisor
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--types", "patch", "array_4x4", "--nodes", "15", "30", "--seeds", "1", "--step", "6", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "nodes_sweep.csv")))
    assert len(rows) == 2 * 2 * 6 * 2 and (tmp_path / "nodes_patch.png").exists() and (tmp_path / "nodes_array_4x4.png").exists()
    assert {x["method"] for x in rows} == {"Old cubic", "RBF", "SH fit", "RBF in dB", "Slepian", "Lobe+RBF"}
    rbf30 = {int(x["calibrated"]): float(x["rms_mean"]) for x in rows if x["type"] == "patch" and x["method"] == "RBF" and x["nodes"] == "30"}
    assert rbf30[1] < rbf30[0]  # calibration removes the 2 dB node errors
    for x in rows:
        assert 0 <= float(x["point_mean"]) < 90 and 0 <= float(x["point_rel_mean"]) and 0 <= float(x["width_mean"])   # degrees, % of the beamwidth, %
        assert np.isfinite(float(x["sll_mean"])) == (x["type"] == "array_4x4")                                         # dB; a patch has no sidelobes
        assert 0 <= float(x["weighted_mean"]) and float(x["level_w_mean"]) < 0 <= float(x["width_db_mean"]) < 20     # power-weighted errors, and the beamwidth error as a ratio in dB
    assert Advisor(tmp_path / "nodes_sweep.csv").types == ["patch"]  # a type with sidelobes is no reference for a single beam


# The study also runs on a real slot table instead of its own grid of 200 positions, so the layout of the panels can
# be tested as it is built; a node count the table cannot supply is left out
def test_sweep_nodes_on_a_slot_table(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--types", "horn", "--nodes", "15", "30", "60", "--seeds", "1", "--step", "6",
                        "--positions", "config/slots_old36.csv", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "rbf_sweep.csv")))
    assert {x["nodes"] for x in rows} == {"15", "30"} and "60" in r.stdout and "36 positions" in r.stdout  # the previous dome has 36 slots


# From which node count a curve of errors stays below a target: not the first dip below it, since the curves wobble.
# Between 40 nodes (11) and 80 nodes (5) the target of 10 is crossed a sixth of the way along the logarithm: 40 * 2^(1/6) = 45
def test_reach():
    from backend.advisor import reach
    assert reach([10, 20, 40, 80], [12, 8, 11, 5], 10) == 45
    assert reach([10, 20, 40, 80], [9, 8, 7, 5], 10) == 10          # below from the fewest nodes tested
    assert reach([10, 20, 40, 80], [12, 8, 11, 10], 10) is None     # never stays below
    assert reach([10, 20, 40], [float("nan")] * 3, 2) is None       # no curve, as the sidelobe level of a single beam


# For a beam as narrow as the arrays of the study the array answer comes first: it rests on seven references close
# together, the single-beam answer on the two types named next to it
def test_advise_puts_the_array_answer_first():
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "17"], capture_output=True, text=True).stdout
    assert out.index("if the antenna has sidelobes: about") < out.index("single beam without sidelobes, read between") < out.index("calibrated  :")
    n = int(out.split("if the antenna has sidelobes: about ")[1].split(" ")[0])
    assert f"python scripts/show_slots.py --nodes {n} --theta-max 117 --save-active config/active_{n}.csv" in out   # and where to put them
    wide = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "17", "--coverage", "90"], capture_output=True, text=True).stdout
    top = int(wide.split("if the antenna has sidelobes: about ")[1].split(" ")[0])
    assert f"python scripts/show_slots.py --nodes {round(top * 1.349)} --theta-max 90 " in wide


# Nodes down to another angle than 75 degrees: the count follows the surface they cover, 2 pi (1 - cos angle), so
# down to the horizon needs 1 / (1 - cos 75) = 1.349 times as many and the advisor says so; below 65 degrees it warns
def test_advise_coverage():
    from backend.advisor import coverage_factor
    assert coverage_factor(75) == 1 and coverage_factor(90) == pytest.approx(1.349, abs=1e-3) and coverage_factor(60) == pytest.approx(0.675, abs=1e-3)
    count = lambda *extra: subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "17", *extra], capture_output=True, text=True).stdout
    whole = int(count().split("if the antenna has sidelobes: about ")[1].split(" ")[0])
    base = int(count("--coverage", "75").split("if the antenna has sidelobes: about ")[1].split(" ")[0])   # with a coverage the study down to 75 degrees is read
    assert base < whole and "whole dome" in count() and "75 degrees" in count("--coverage", "75")
    wide = count("--coverage", "90")
    assert f"down to 90 degrees: about {round(base * 1.349)} nodes" in wide and "WARNING" not in wide
    assert "WARNING" in count("--coverage", "60")


# A given set of filled slots: the advisor simulates the measurement on exactly those positions for the array of the
# study nearest in beamwidth and says what comes out; three nodes are too few for a pattern
def test_advise_positions(tmp_path):
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "25", "--positions", "config/active_dome60.csv", "--draws", "2"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "60 nodes" in out.stdout and "4 x 4 array" in out.stdout and "beamwidth off by" in out.stdout and "sidelobe level off by" in out.stdout
    three = tmp_path / "three.csv"
    three.write_text("".join(open("config/active_dome60.csv").readlines()[:4]))
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "25", "--positions", str(three)], capture_output=True, text=True)
    assert "at least 4 nodes" in out.stdout


# Beamwidth from the size: a uniformly fed row of length L has the pattern sin(x)/x with x = pi L sin(theta) / wavelength;
# its power is half at x = 1.3916, so the half-power beamwidth is 2 x 1.3916 / pi = 0.886 wavelengths / L rad = 50.8 deg.
# The exact array factor of 4, 8 and 12 elements at half a wavelength gives 26.3, 12.8 and 8.5 degrees
def test_beamwidth_from_size():
    from backend.advisor import beamwidth_from
    assert beamwidth_from(aperture=1) == pytest.approx(np.degrees(2 * 1.3916 / np.pi), abs=0.05)
    for n, exact in ((4, 26.3), (8, 12.8), (12, 8.5)):
        assert beamwidth_from(aperture=n / 2) == pytest.approx(exact, rel=0.04)


# The advisor on the command line: a 30-degree beam needs a few tens of nodes, the targets are named in antenna terms,
# a beam as narrow as the arrays of the study also gets the count for an antenna with sidelobes, and the reverse question works
def test_advise(tmp_path):
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--beamwidth", "50"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    n = int(out.stdout.split("about ")[1].split(" ")[0])
    assert 10 <= n <= 60 and "beamwidth within 10 %" in out.stdout and "sidelobe level within 2 dB" in out.stdout
    assert "with sidelobes" not in out.stdout.split("targets:")[1].split("\n", 1)[1]  # no array that wide in the study
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--aperture", "4.6"], capture_output=True, text=True)
    assert "narrower" not in out.stdout and "if the antenna has sidelobes" in out.stdout  # a 13 degree beam, inside the study
    assert "narrower" in subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--aperture", "10"], capture_output=True, text=True).stdout  # 6 degrees is not
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--beamwidth", "22", "--width", "25", "--pointing", "25", "--sidelobes", "4"], capture_output=True, text=True)
    loose = int(out.stdout.split("if the antenna has sidelobes: about ")[1].split(" ")[0])
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--beamwidth", "22"], capture_output=True, text=True)
    assert loose < int(out.stdout.split("if the antenna has sidelobes: about ")[1].split(" ")[0])  # looser targets, fewer nodes
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal"], capture_output=True, text=True)
    assert out.returncode != 0 and "exactly one" in out.stderr
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--size-cm", "2.14", "--freq-ghz", "28"], capture_output=True, text=True)
    assert "aperture 2.0 wavelengths, beamwidth 25 deg" in out.stdout and "spread evenly" in out.stdout  # 2.14 cm at 28 GHz is two wavelengths
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--size-cm", "8", "--freq-ghz", "28"], capture_output=True, text=True).stdout
    assert "WARNING: far field starts at" in out
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--nodes", "60", "--freq-ghz", "28"], capture_output=True, text=True).stdout
    assert "single beams down to about" in out and "cm at 28 GHz" in out and "arrays with sidelobes down to about" in out
    out = subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--chart", str(tmp_path / "g.png")], capture_output=True, text=True)
    assert out.returncode == 0 and (tmp_path / "g.png").exists(), out.stderr  # the guideline figure


# The variants set of the sweep runs and writes its own files next to the methods' ones
def test_sweep_variants(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "variants", "--types", "small_horn", "--nodes", "20", "--seeds", "1", "--step", "6",
                        "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "variants_sweep.csv")))
    assert len(rows) == 8 * 2 and (tmp_path / "variants_small_horn.png").exists()


# export writes the CSV and the .mat of a session into --out, and refuses an unknown session
def test_export(db, tmp_path):
    out = run("export", "--session", "1", "--db", str(db), "--out", str(tmp_path / "x"))
    assert "71 readings" in out and (tmp_path / "x" / "session1.csv").exists()
    run("export", "--session", "1", "--format", "mat", "--frame", "8", "--db", str(db), "--out", str(tmp_path / "x"))
    assert (tmp_path / "x" / "session1.mat").exists()
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "9", "--db", str(db)], capture_output=True, text=True)
    assert r.returncode != 0 and "no session 9" in r.stderr


# The advisor page: one answer for the chosen kind of antenna (an array with sidelobes unless a single beam is chosen), the
# same number as backend/advisor.py, the expected errors, a chart, and a plain message instead of a crash on bad input
def test_advise_page():
    sys.path.insert(0, "scripts")
    import advise_page
    from backend.advisor import Advisor
    adv = Advisor("ideal")
    advs = {"dome": Advisor(), "ideal": adv}
    hpbw = 50.8 / (2.9 * 28 / 29.9792458)  # 2.9 cm at 28 GHz: a 19 degree beam
    array = advise_page.render({**{"size_cm": "2.9", "freq_ghz": "28"}, "layout": "ideal"}, advs)
    assert "For an array with sidelobes, 19 degrees wide" in array and "Sidelobe level off by" in array and 'value="array" checked' in array
    assert int(array.split("<strong>about ")[1].split(" ")[0]) == adv.answer(hpbw, sidelobes=True)["nodes"]
    single = advise_page.render({**{"size_cm": "2.9", "freq_ghz": "28", "kind": "single"}, "layout": "ideal"}, advs)
    assert "For a single beam, 19 degrees wide" in single and "Sidelobe level off by" not in single and 'value="single" checked' in single
    assert int(single.split("<strong>about ")[1].split(" ")[0]) == adv.answer(hpbw)["nodes"]
    assert "data:image/png;base64," in array and "Without calibration: not reached" in array
    loose = advise_page.render({**{"size_cm": "2.9", "freq_ghz": "28", "width": "25", "point": "25", "sll": "4"}, "layout": "ideal"}, advs)
    assert int(loose.split("<strong>about ")[1].split(" ")[0]) < int(array.split("<strong>about ")[1].split(" ")[0])
    assert "must be a number" in advise_page.render({**{"size_cm": "abc"}, "layout": "ideal"}, advs)
    assert "must be between" in advise_page.render({**{"width": "-1"}, "layout": "ideal"}, advs)
    assert "<script>" not in advise_page.render({**{"size_cm": "<script>", "method": "<script>", "kind": "<script>"}, "layout": "ideal"}, advs)  # input is escaped
    assert "lower bound" in advise_page.render({**{"size_cm": "10", "freq_ghz": "28"}, "layout": "ideal"}, advs)  # a 6 degree beam is outside the study
    assert "wider than any array" in advise_page.render({**{"size_cm": "1.285", "freq_ghz": "28"}, "layout": "ideal"}, advs)  # a 50 degree beam: no array that wide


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
    adv = Advisor("ideal")
    page = advise_static.build({"dome": Advisor(), "ideal": adv})
    assert '"dome":{' in page and '"ideal":{' in page and 'id="layout"' in page  # both studies are in the page, with the choice between them
    assert "__DATA__" not in page and "__CORE__" not in page and "function answer(" in page and 'id="kind_array"' in page
    d = advise_static.data(adv)
    assert d["methods"] == adv.methods and d["arrays"] == adv.arrays
    assert d["curves"]["width"]["RBF"]["horn"][1][0] == adv.lookup[("width", "RBF", "horn", adv.nodes[0], "1")]
    assert "horn" not in d["curves"]["sll"]["RBF"] and "array" in d["curves"]["sll"]["RBF"]  # only the arrays have a sidelobe level
    if not shutil.which("node"):
        pytest.skip("no JavaScript engine on this computer")
    script = tmp_path / "check.js"
    script.write_text(f"const D = {json.dumps(d)};{advise_static.CORE_JS}"
                      "const T = {width: 10, point: 10, sll: 2}; console.log(JSON.stringify([140, 60, 30, 22, 18, 13, 6].flatMap(h => [false, true].map(s => {"
                      " const a = answer(D, h, T, 'RBF', s), o = narrowest(D, 'RBF', D.oldDomeNodes, T, s);"
                      " return [a.nodes, a.uncalibrated, a.narrower, a.wider, a.errors ? Math.round(1000 * a.errors.width) : null, o === null ? null : Math.round(o)]; }))))")
    got = json.loads(subprocess.run(["node", str(script)], capture_output=True, text=True, check=True).stdout)
    whole = tmp_path / "page.js"   # everything the browser runs, drawing code included: it must at least parse
    whole.write_text(page[page.index("<script>") + 8:page.rindex("</script>")])
    parsed = subprocess.run(["node", "--check", str(whole)], capture_output=True, text=True)
    assert parsed.returncode == 0, parsed.stderr
    want = []
    for h in (140, 60, 30, 22, 18, 13, 6):
        for sidelobes in (False, True):
            a, o = adv.answer(float(h), sidelobes=sidelobes), adv.narrowest("RBF", True, 41, sidelobes=sidelobes)
            want.append([a["nodes"], a["uncalibrated"], bool(a["narrower"]), bool(a["wider"]), round(1000 * a["errors"]["width"]) if a["errors"] else None, None if o is None else round(o)])
    assert got == want


# The advisor answers in the antenna measures: how many nodes until the beamwidth, the beam direction and, for an
# antenna with sidelobes, the sidelobe level are right to the targets. What must hold whatever the exact curves are:
# a narrower beam, sidelobes and tighter targets all cost nodes, and a 17 dB array is within reach of a few tens of nodes
def test_advisor_antenna_measures():
    from backend.advisor import TARGETS, Advisor, far_field_cm
    adv = Advisor("ideal")
    assert TARGETS == {"width": 10.0, "point": 10.0, "sll": 2.0}       # beamwidth %, beam direction % of the beamwidth, sidelobe level dB
    assert adv.arrays == ["array_12x12", "array_10x10", "array", "array_6x6", "array_5x5", "array_4x4", "array_3x3"]  # narrowest first
    assert adv.types == ["dish", "horn", "small_horn", "corner_reflector", "patch"]  # the doughnut, the lopsided beams and the fan are no references
    a = adv.advise(50.0)
    assert 10 <= a["calibrated"] <= 60 and a["sidelobes"] is None      # a 50 degree single beam; no array that wide in the study
    assert set(a["errors"]) == {"width", "point"} and a["errors"]["width"] <= 10.5 and a["errors"]["point"] <= 10.5  # at the advised count
    assert adv.advise(140.0)["calibrated"] <= a["calibrated"] < adv.advise(26.0)["calibrated"] < adv.advise(13.0)["calibrated"]  # a narrower beam needs more nodes
    assert adv.needed("RBF", True, 26.0, sidelobes=True) < adv.needed("RBF", True, 18.0, sidelobes=True)  # so does a narrower beam
    loose = {"width": 25.0, "point": 25.0, "sll": 4.0}
    assert adv.needed("RBF", True, 22.0, loose, sidelobes=True) < adv.needed("RBF", True, 22.0, sidelobes=True)  # and tighter targets
    assert 20 <= adv.needed("RBF", True, 26.0, sidelobes=True) <= 60   # the 4 x 4 array, 17 dB: the previous dome's 36 nodes measure such sidelobes
    s = adv.advise(22.0)["sidelobes"]
    assert s["nodes"] and set(s["errors"]) == {"width", "point", "sll"} and s["errors"]["sll"] <= 2.1
    assert adv.advise(6.0)["lower_bound"] and not a["lower_bound"]     # narrower than any single beam in the study
    assert far_field_cm(5.0, 28.0) == pytest.approx(46.7, abs=0.1)     # 2 D^2 / wavelength, wavelength 1.07 cm
    few, many = adv.narrowest("RBF", True, 20), adv.narrowest("RBF", True, 100)
    assert many < few and adv.needed("RBF", True, few) <= 20           # more nodes resolve a narrower beam
    assert adv.narrowest("RBF", True, 200, sidelobes=True) < adv.narrowest("RBF", True, 60, sidelobes=True)
    assert adv.narrowest("RBF", True, 15, sidelobes=True) is None      # too few nodes for even the widest array of the study
    array, single = adv.answer(22.0, sidelobes=True), adv.answer(22.0)  # the pages' answer for one kind of antenna
    assert array["nodes"] == adv.needed("RBF", True, 22.0, sidelobes=True) and set(array["errors"]) == {"width", "point", "sll"} and set(single["errors"]) == {"width", "point"}
    assert adv.answer(6.0, sidelobes=True)["narrower"] and adv.answer(50.0, sidelobes=True)["wider"] and not (array["narrower"] or array["wider"])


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


# The same case on more nodes than the previous dome had, drawn on the u-v plane: with 100 evenly spread nodes the
# beamwidth and the sidelobe level come out closer than a quarter of what the 36 old slots are allowed above
def test_show_case_more_nodes_on_the_uv_plane(tmp_path):
    r = subprocess.run([sys.executable, "scripts/show_case.py", "--nodes", "100", "--uv", "--save", str(tmp_path / "case.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "case.png").exists() and "array_4x4 on 100 nodes" in r.stdout
    value = lambda start: [float(x) for x in re.findall(r"(-?[0-9.]+) (?:deg|dB)", next(line for line in r.stdout.splitlines() if line.startswith(start)))[:3]]
    (true_width, _, true_level), (width, off, level) = value("True pattern"), value("RBF ")
    assert abs(width - true_width) < 0.1 * true_width and off < 2 and abs(level - true_level) < 1.5


# A direction on the u-v plane: u = sin(theta) cos(phi), v = sin(theta) sin(phi); the top of the dome is the centre and
# the horizon the unit circle. A beam at theta 30, phi 90 is drawn at u = 0, v = 0.5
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


def test_show_case_saves_the_case_for_matlab(tmp_path):
    from scipy.io import loadmat
    r = subprocess.run([sys.executable, "scripts/show_case.py", "--mat", str(tmp_path / "case.mat"), "--save", str(tmp_path / "case.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    c = loadmat(tmp_path / "case.mat")
    assert c["node_theta"].size == 36 and c["rbf_db"].shape == c["theta"].shape
    assert c["cut_true"].max() == pytest.approx(0, abs=0.1) and c["cut_rbf"].shape == c["cut_cubic"].shape == c["cut_theta"].shape  # the true cut peaks at 0 dB


def test_show_case_in_azimuth_and_elevation(tmp_path):
    r = subprocess.run([sys.executable, "scripts/show_case.py", "--azel", "--save", str(tmp_path / "case.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "case.png").stat().st_size > 10000


# The null depth study: a null of 20 dB is filled in a little, a null of 50 dB a lot, and more nodes show a deeper one
def test_null_depth_study(tmp_path):
    r = subprocess.run([sys.executable, "scripts/null_depth.py", "--depths", "20", "50", "--nodes", "200", "--seeds", "3", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    found = {(int(x["nodes"]), round(float(x["true_null_db"]), -1)): float(x["found_null_db"]) for x in csv.DictReader(open(tmp_path / "null_depth.csv")) if x["errors"] == "1"}
    assert -20 < found[(36, -20)] < -12 and -20 < found[(36, -50)] < -13      # the previous dome's positions: nulls stop at about 16 dB
    assert found[(200, -50)] < found[(36, -50)] - 5 and found[(200, -50)] > -40  # 200 nodes reach about 27 dB, still far from 50
    assert (tmp_path / "null_depth.png").stat().st_size > 10000


# The two explaining figures of the MATLAB switch: the coordinate systems, and MATLAB against our formulas, where
# every array agrees to a hundredth of a dB
def test_explaining_figures(tmp_path):
    r = subprocess.run([sys.executable, "scripts/explain_coordinates.py", "--save", str(tmp_path / "c.png")], capture_output=True, text=True)
    assert r.returncode == 0 and (tmp_path / "c.png").stat().st_size > 10000, r.stderr
    r = subprocess.run([sys.executable, "scripts/compare_matlab.py", "--save", str(tmp_path / "m.png")], capture_output=True, text=True)
    assert r.returncode == 0 and (tmp_path / "m.png").stat().st_size > 10000, r.stderr
    assert len(re.findall(r" 0\.0\d dB", r.stdout)) == 8


# The overview of MATLAB's test antennas lists all fourteen with their gain and writes the figure
def test_show_reference(tmp_path):
    r = subprocess.run([sys.executable, "scripts/show_reference.py", "--save", str(tmp_path / "ref.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert len(r.stdout.splitlines()) == 18 and re.search(r"array_4x4 +25\.\d deg +25\.\d deg +17\.0 dBi", r.stdout)  # 26 degrees and 17 dBi, as the textbook says
    assert (tmp_path / "ref.png").stat().st_size > 10000


# The teaching figure for pattern multiplication (element pattern times array factor) is written where asked
def test_explain_array(tmp_path):
    r = subprocess.run([sys.executable, "scripts/explain_array.py", str(tmp_path / "array.png")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "array.png").stat().st_size > 10000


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
    err = {(r["position_error_deg"], r["nodes"]): float(r["point_mean"]) for r in rows}
    assert err[("3.0", "40")] > err[("0.0", "40")]  # nodes off their tabled position move the beam: its direction error grows, in degrees
    assert {"width_mean", "point_mean", "sll_mean"} <= set(rows[0])  # the antenna measures, not a dB error
    assert "nodes needed" in r.stdout  # per placement, the count from which the targets are met


# The advisor answers for the whole new dome unless another layout is asked for: the study on all of subgroup 1's
# slots, 20 to 747 nodes, with the same antennas as the ideal layout. The study with the nodes down to 75 degrees is
# the layout dome75, and needs fewer nodes for the same antenna. The command line and the page say which layout
def test_advisor_layouts():
    sys.path.insert(0, "scripts")
    import advise_page
    from backend.advisor import Advisor
    dome, ideal = Advisor(), Advisor("ideal")
    top = Advisor("dome75")
    assert dome.nodes[0] == 20 and dome.nodes[-1] == 747 and top.nodes[-1] == 400 and ideal.nodes[0] == 10
    assert "whole dome" in dome.place and "75 degrees" in top.place
    assert top.needed("RBF", True, 17.0, sidelobes=True) < dome.needed("RBF", True, 17.0, sidelobes=True)  # the same antenna needs more nodes over the whole dome
    assert dome.arrays == ideal.arrays and dome.types == ideal.types
    assert 36 <= dome.needed("RBF", True, 26.0, sidelobes=True) <= 60   # the 4 x 4 array over the whole dome: 36 nodes miss, 60 are enough
    assert dome.needed("RBF", True, 26.0, sidelobes=True) < dome.needed("RBF", True, 20.0, sidelobes=True)  # a narrower beam needs more
    out = subprocess.run([sys.executable, "scripts/advise.py", "--beamwidth", "26"], capture_output=True, text=True).stdout
    assert "new dome's slots" in out and "if the antenna has sidelobes: about" in out
    assert "ideal even layout" in subprocess.run([sys.executable, "scripts/advise.py", "--layout", "ideal", "--beamwidth", "26"], capture_output=True, text=True).stdout
    advs = {"dome": dome, "ideal": ideal}
    page = advise_page.render({"size_cm": "2.5", "freq_ghz": "28"}, advs)  # a 22 degree array
    assert "new dome's slots" in page and '<option value="dome" selected>' in page
    assert int(page.split("<strong>about ")[1].split(" ")[0]) == dome.answer(50.8 / (2.5 * 28 / 29.9792458), sidelobes=True)["nodes"]
    assert '<option value="ideal" selected>' in advise_page.render({"layout": "ideal"}, advs)
    assert '<option value="dome" selected>' in advise_page.render({"layout": "<script>"}, advs)  # an unknown layout falls back to the dome


# The node study with an even scheme of beam directions: steering in equal steps of u = sin(theta), the same number of
# directions around the dome at each, and the errors also kept per steering angle so a smaller range can be read later
def test_sweep_nodes_steering(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--types", "horn", "--nodes", "30", "--seeds", "1", "--step", "6",
                        "--steer-u", "0", "0.4", "--around", "4", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "5 beam directions" in r.stdout                               # the top once, and four around at u = 0.4
    rows = list(csv.DictReader(open(tmp_path / "rbf_steering.csv")))
    assert len(rows) == 2 * 2 and {x["steer_deg"] for x in rows} == {"0.0", "23.6"}   # asin(0.4) = 23.6 degrees; calibrated or not
    assert {x["steer_deg"]: x["cases"] for x in rows} == {"0.0": "1", "23.6": "4"}
    assert all(np.isfinite(float(x["width_mean"])) and np.isfinite(float(x["rms_mean"])) for x in rows)
    assert len(list(csv.DictReader(open(tmp_path / "rbf_sweep.csv")))) == 2      # the table over all directions is as before
    assert all(float(x["nmse_mean"]) < 0 and abs(float(x["peak_db_mean"])) < 6 for x in rows)  # linear error below the pattern itself; peak level off by a few dB at most
    each = list(csv.DictReader(open(tmp_path / "rbf_directions.csv")))           # and the same errors per beam direction
    assert len(each) == 5 * 2 and {x["cases"] for x in each} == {"1"}
    assert {x["around_deg"] for x in each if x["steer_deg"] == "23.6"} == {"22.5", "112.5", "202.5", "292.5"}  # the ring turned a quarter step
    again = subprocess.run([sys.executable, "scripts/direction_errors.py", "--table", str(tmp_path / "rbf_directions.csv"), "--types", "horn", "--nodes", "30",
                            "--save", str(tmp_path / "d.png")], capture_output=True, text=True)
    assert again.returncode == 0, again.stderr
    assert (tmp_path / "d.png").exists() and "292.5" in again.stdout and "horn" in again.stdout
    scan = subprocess.run([sys.executable, "scripts/scan_map.py", "--table", str(tmp_path / "rbf_directions.csv"), "--type", "horn", "--nodes", "30",
                           "--save", str(tmp_path / "m.png")], capture_output=True, text=True)   # the same table as a map over the scan states
    assert scan.returncode == 0, scan.stderr
    assert (tmp_path / "m.png").exists() and "5 scan states" in scan.stdout and "worst" in scan.stdout
    few = subprocess.run([sys.executable, "scripts/scan_map.py", "--table", str(tmp_path / "rbf_directions.csv"), "--type", "horn", "--nodes", "30",
                          "--panels", "weighted", "width", "--save", str(tmp_path / "m2.png")], capture_output=True, text=True)   # only the maps asked for
    assert few.returncode == 0, few.stderr
    assert (tmp_path / "m2.png").exists() and few.stdout.count("worst") == 2 and "weighted by power" in few.stdout and "Peak power" not in few.stdout
    lin = subprocess.run([sys.executable, "scripts/scan_map.py", "--table", str(tmp_path / "rbf_directions.csv"), "--type", "horn", "--nodes", "30",
                          "--panels", "lin", "--save", str(tmp_path / "m3.png")], capture_output=True, text=True)   # the linear RMSE, as a percentage of the peak
    assert lin.returncode == 0, lin.stderr
    value = float(lin.stdout.split("mean")[1].split()[0])
    assert "Linear RMSE (% of the peak)" in lin.stdout and 0 < value < 100
    both = subprocess.run([sys.executable, "scripts/scan_map.py", "--table", str(tmp_path / "rbf_directions.csv"), "--type", "horn", "--nodes", "30",
                           "--panels", "lin", "lin_w", "--save", str(tmp_path / "m4.png")], capture_output=True, text=True)   # and the same with the power as weight
    assert both.returncode == 0, both.stderr
    assert "Linear RMSE weighted by power (% of the peak)" in both.stdout and both.stdout.count("worst") == 2
    named = subprocess.run([sys.executable, "scripts/scan_map.py", "--table", str(tmp_path / "rbf_directions.csv"), "--type", "horn", "--nodes", "30",
                            "--panels", "lin", "--title", "Linear RMSE", "--save", str(tmp_path / "m5.png")], capture_output=True, text=True)   # a title of one's own
    assert named.returncode == 0 and (tmp_path / "m5.png").exists(), named.stderr


# Without measurement errors only the spacing of the nodes is left: calibration has nothing to remove, so the
# calibrated and the uncalibrated curve agree, and the peak level is found more closely than with 2 dB node errors
def test_sweep_nodes_without_errors(tmp_path):
    run = lambda out, *extra: subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--types", "horn", "--nodes", "40", "--seeds", "2", "--step", "6",
                                              "--out", str(tmp_path / out), *extra], capture_output=True, text=True)
    r = run("clean", "--noise", "0", "--node-db", "0", "--channel-db", "0")
    assert r.returncode == 0, r.stderr
    clean = {int(x["calibrated"]): x for x in csv.DictReader(open(tmp_path / "clean" / "rbf_sweep.csv"))}
    assert float(clean[0]["rms_mean"]) == pytest.approx(float(clean[1]["rms_mean"]), abs=0.1)
    assert run("noisy").returncode == 0
    noisy = {int(x["calibrated"]): x for x in csv.DictReader(open(tmp_path / "noisy" / "rbf_sweep.csv"))}
    assert float(clean[0]["peak_db_std"]) < float(noisy[0]["peak_db_std"])
    # the two runs side by side: the errors against the level of the measurement errors
    lv = subprocess.run([sys.executable, "scripts/error_levels.py", "--runs", f"0={tmp_path / 'clean' / 'rbf_sweep.csv'}", f"1={tmp_path / 'noisy' / 'rbf_sweep.csv'}",
                         "--types", "horn", "--save", str(tmp_path / "l.png")], capture_output=True, text=True)
    assert lv.returncode == 0, lv.stderr
    assert (tmp_path / "l.png").exists() and "2 dB" in lv.stdout   # level 1 is the 2 dB gain error per node
    # and one run as the summary table: a row per antenna and node count
    tb = subprocess.run([sys.executable, "scripts/summary_table.py", "--tables", str(tmp_path / "noisy" / "rbf_sweep.csv"), "--save", str(tmp_path / "t.md")], capture_output=True, text=True)
    assert tb.returncode == 0, tb.stderr
    lines = [x for x in open(tmp_path / "t.md").read().splitlines() if x.startswith("| horn")]
    assert len(lines) == 1 and "| 40 |" in lines[0] and lines[0].count("±") == 11   # eleven errors, each mean ± spread
    # the same run judged against targets: which measure fails, per antenna and node count
    v = subprocess.run([sys.executable, "scripts/summary_table.py", "--tables", str(tmp_path / "noisy" / "rbf_sweep.csv"), "--verdict", "--width", "0"], capture_output=True, text=True)
    assert v.returncode == 0, v.stderr
    assert "| 40 | no: beamwidth " in v.stdout   # no beamwidth error at all is a target nothing reaches


# The scan states can also lie on a square grid in u and v, evenly spread inside a circle: with a step of 0.4 out to
# 0.8 that is the top, 4 states at 0.4 along the axes, 4 on the diagonals and 4 at 0.8, so 13; the map draws them as tiles
def test_sweep_nodes_on_a_uv_grid(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--types", "horn", "--nodes", "30", "--seeds", "1", "--step", "6",
                        "--steer-grid", "0.4", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "13 beam directions" in r.stdout
    each = [x for x in csv.DictReader(open(tmp_path / "rbf_directions.csv")) if x["calibrated"] == "1"]
    assert len(each) == 13 and {x["steer_deg"] for x in each} == {"0.0", "23.6", "34.4", "53.1"}   # asin of 0, 0.4, 0.4 * sqrt(2), 0.8
    scan = subprocess.run([sys.executable, "scripts/scan_map.py", "--table", str(tmp_path / "rbf_directions.csv"), "--type", "horn", "--nodes", "30",
                           "--grid", "0.4", "--save", str(tmp_path / "g.png")], capture_output=True, text=True)
    assert scan.returncode == 0, scan.stderr
    assert (tmp_path / "g.png").exists() and "13 scan states" in scan.stdout


# With --turn every random draw fills another even selection of the slots, and the errors are also kept per draw, so
# the nodes needed come with their spread over the draws
def test_sweep_nodes_turned_layouts(tmp_path):
    r = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--types", "horn", "--nodes", "20", "40", "80", "--seeds", "2", "--step", "6",
                        "--positions", "config/slots_dome.csv", "--theta-max", "75", "--steer-u", "0", "0.4", "--around", "2", "--turn", "--out", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(tmp_path / "rbf_draws.csv")))
    assert len(rows) == 3 * 2 * 2 and {x["draw"] for x in rows} == {"0", "1"} and {x["cases"] for x in rows} == {"3"}  # node counts x calibrated or not x draws
    assert "spread over the 2 draws" in r.stdout and "±" in r.stdout
    again = subprocess.run([sys.executable, "scripts/sweep_nodes.py", "--set", "rbf", "--replot", "--out", str(tmp_path)], capture_output=True, text=True)
    assert again.returncode == 0 and "±" in again.stdout, again.stderr          # the table is also drawn from the stored draws

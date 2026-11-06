# Tests for the hub command line: the verbs that need no broker, run as a real subprocess, plus the empty-frame guard.
import subprocess
import sys

import matplotlib
import pytest

from backend.fake import fake_measurement
from backend.positions import load_positions
from backend.storage import Storage

matplotlib.use("Agg")
HUB = ["scripts/hub.py"]


# A database with one session holding two fake frames
@pytest.fixture
def db(tmp_path):
    pos = load_positions("config/slots_old36.csv")
    store = Storage(tmp_path / "t.db")
    session = store.new_session(pos, set(pos), "test")
    store.add_frame(session, 7, fake_measurement(pos, 30, 45, 20))
    store.add_frame(session, 8, fake_measurement(pos, 0, 0, 20, missing=[3]))
    return tmp_path / "t.db"


def run(*argv):
    r = subprocess.run([sys.executable, *HUB, *argv], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


# sessions lists the session with its frame count; reprocess writes a PNG and reports the missing node
def test_sessions_and_reprocess(db, tmp_path):
    listing = run("sessions", "--db", str(db))
    assert "session 1" in listing and "frames 2" in listing and "frame 8  35 nodes" in listing
    out = run("reprocess", "--session", "1", "--frame", "8", "--method", "sh_fit", "--cut", "--db", str(db), "--out", str(tmp_path / "png"))
    assert "missing [3]" in out and "peak at theta" in out
    assert (tmp_path / "png" / "session1_frame8_sh_fit.png").exists()
    assert (tmp_path / "png" / "session1_frame8_sh_fit_cut.png").exists()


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


# export writes the CSV and the .mat of a session into --out, and refuses an unknown session
def test_export(db, tmp_path):
    out = run("export", "--session", "1", "--db", str(db), "--out", str(tmp_path / "x"))
    assert "71 readings" in out and (tmp_path / "x" / "session1.csv").exists()
    run("export", "--session", "1", "--format", "mat", "--frame", "8", "--db", str(db), "--out", str(tmp_path / "x"))
    assert (tmp_path / "x" / "session1.mat").exists()
    r = subprocess.run([sys.executable, *HUB, "export", "--session", "9", "--db", str(db)], capture_output=True, text=True)
    assert r.returncode != 0 and "no session 9" in r.stderr

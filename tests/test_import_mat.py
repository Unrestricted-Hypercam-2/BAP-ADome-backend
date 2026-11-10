# Tests for the old-dome .mat import: values survive the dBm -> counts -> dBm round trip, and the script stores a session.
import subprocess
import sys

import pytest

from dome.detector import total_power_db
from dome.storage import Storage

WR28 = "measurements/old_dome/Wr28_waveguide_bended_holder_gimbal_Dome_Pin17.4dBm_angle_0.mat"


# Sensor 32 of the WR28 file reads -20.4 and -27.4 dBm on its two channels, which sum to -19.6 dBm
def test_frame_from_mat():
    sys.path.insert(0, "experiments" if "import_mat" in __file__ else "hub")
    from import_mat import frame_from_mat
    frame = frame_from_mat(WR28)
    assert sorted(frame) == list(range(1, 37))
    assert total_power_db([frame[32]])[0] == pytest.approx(-19.6, abs=0.05)


# The script makes one session per file with the file name as note and one frame of 36 nodes
def test_import_script(tmp_path):
    r = subprocess.run([sys.executable, "experiments/import_mat.py", WR28, "--db", str(tmp_path / "t.db")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    store = Storage(tmp_path / "t.db")
    (s,) = store.list_sessions()
    assert s["frames"] == 1 and s["note"].startswith("Wr28")
    assert len(store.load_frame(s["id"], 1)) == 36

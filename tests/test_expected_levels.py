# Checks the expected-level table for a reference antenna: the slot nearest the beam reads the peak, slots far away read less.
import subprocess
import sys


def test_expected_levels():
    r = subprocess.run([sys.executable, "scripts/expected_levels.py", "--theta0", "0", "--phi0", "0", "--n", "20", "--peak", "-10"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    rows = dict(line.split(",") for line in r.stdout.strip().split("\n")[1:])
    assert len(rows) == 36
    assert float(rows["26"]) == -10.0  # pogo 26 sits at theta 0, the beam axis
    assert all(float(v) <= -10.0 for v in rows.values()) and float(rows["1"]) < -20  # pogo 1 at theta 58.6
    r = subprocess.run([sys.executable, "scripts/expected_levels.py", "--theta0", "0", "--phi0", "0", "--peak", "-10"], capture_output=True, text=True)
    assert r.returncode != 0 and "exactly one" in r.stderr

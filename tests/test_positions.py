# Checks the slot table, the active set, which nodes answered, and that a position sent by the node itself is preferred.
import pytest

from backend.positions import check_frame, load_active, load_positions, locate


# Fake reading in Tytus' measurement_data format
def reading(pogo_id, node_id):
    return {"pogo_ID": pogo_id, "node_ID": node_id,
            "antenna_1_avg": 2000, "antenna_2_avg": 1900,
            "antenna_1_max_dev": 3, "antenna_2_max_dev": 4}


# The old 36-point table should load without errors
def test_old36_file_loads():
    positions = load_positions("config/slots_old36.csv")
    assert len(positions) == 36
    assert positions[26][0] == 0.0  # top of the dome


# Known pogo IDs get angles, unknown ones are reported
def test_locate_adds_angles_and_reports_unknown():
    positions = {1: (58.55, 272.87), 26: (0.0, 0.0)}
    data = {1: reading(1, 12), 26: reading(26, 7), 99: reading(99, 3)}  # 99 is not in the table
    located, unknown = locate(data, positions)
    assert unknown == [99]
    by_pogo = {r["pogo_ID"]: r for r in located}
    assert by_pogo[1]["theta_deg"] == 58.55 and by_pogo[1]["node_ID"] == 12
    assert by_pogo[26]["phi_deg"] == 0.0


# Broken position files should raise an error
@pytest.mark.parametrize("rows, msg", [
    ("1,10,0\n1,20,0\n", "twice"),  # duplicate pogo ID
    ("1,200,0\n", "out of range"),  # theta > 180
])
def test_bad_position_file(tmp_path, rows, msg):
    path = tmp_path / "pos.csv"
    path.write_text("pogo_id,theta_deg,phi_deg\n" + rows)
    with pytest.raises(ValueError, match=msg):
        load_positions(path)


# Negative or >360 phi is wrapped into 0-360
def test_phi_is_wrapped(tmp_path):
    path = tmp_path / "pos.csv"
    path.write_text("pogo_id,theta_deg,phi_deg\n1,30,-36\n2,30,400\n")
    positions = load_positions(path)
    assert positions[1][1] == pytest.approx(324)
    assert positions[2][1] == pytest.approx(40)


# Active slots that sent nothing are missing; data from a non-active slot is unexpected
def test_check_frame_splits_received_missing_unexpected():
    active = {1, 2, 3}
    data = {1: reading(1, 10), 2: reading(2, 11), 9: reading(9, 12)}  # 3 silent, 9 holds an absorber
    received, missing, unexpected = check_frame(data, active)
    assert received == [1, 2]
    assert missing == [3]
    assert unexpected == [9]


# Active set CSV: one pogo_id per row
def test_load_active(tmp_path):
    path = tmp_path / "active.csv"
    path.write_text("pogo_id\n3\n1\n26\n")
    assert load_active(path) == {1, 3, 26}


# An active slot that is not in the slot table is a configuration mistake
def test_load_active_rejects_unknown_slot(tmp_path):
    path = tmp_path / "active.csv"
    path.write_text("pogo_id\n1\n99\n")
    with pytest.raises(ValueError, match="99"):
        load_active(path, positions={1: (0.0, 0.0)})


# A reading that carries x, y, z (subgroup 1's CAD frame: y up, mm) places itself, even for an id the slot table does
# not know; the table is the fallback; a reported position more than 3 degrees from every known slot is marked
def test_locate_prefers_reported_position():
    from backend.positions import locate
    positions = {1: (45.0, 45.0)}
    up = {"pogo_ID": 99, "antenna_1_avg": 1, "antenna_2_avg": 1, "x": 0.0, "y": 770.0, "z": 0.0}
    tilted = {"pogo_ID": 1, "antenna_1_avg": 1, "antenna_2_avg": 1, "x": 385.0, "y": 544.47, "z": -385.0}
    located, unknown = locate({99: up, 1: tilted, 7: {"pogo_ID": 7, "antenna_1_avg": 1, "antenna_2_avg": 1}}, positions)
    assert unknown == [7]
    assert located[0]["theta_deg"] == 0 and located[1]["theta_deg"] == pytest.approx(45, abs=0.01) and located[1]["phi_deg"] == pytest.approx(45)
    assert located[0]["off_slot_deg"] == pytest.approx(45, abs=0.01) and "off_slot_deg" not in located[1]

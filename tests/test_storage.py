# Checks the database: a session keeps its slot table and active set, frames are saved raw and come back unchanged.
import pytest

from backend.storage import Storage

POSITIONS = {1: (58.55, 272.87), 2: (42.15, 323.5), 26: (0.0, 324.0)}
ACTIVE = {1, 26}


def reading(pogo_id, node_id, a1=2000, a2=1900):
    return {"pogo_ID": pogo_id, "node_ID": node_id, "antenna_1_avg": a1, "antenna_2_avg": a2,
            "antenna_1_std_dev": 3, "antenna_2_std_dev": 4}


@pytest.fixture
def store(tmp_path):
    return Storage(tmp_path / "dome.sqlite")


# A stored frame comes back exactly as Tytus' code handed it over
def test_frame_round_trip(store):
    session = store.new_session(POSITIONS, ACTIVE, note="test run")
    data = {1: reading(1, 10), 26: reading(26, 11, a1=4000)}
    store.add_frame(session, frame_id=7, measurement_data=data)
    assert store.load_frame(session, 7) == data


# The same frame number in two sessions stays separate
def test_sessions_do_not_mix(store):
    a = store.new_session(POSITIONS, ACTIVE)
    b = store.new_session(POSITIONS, ACTIVE)
    store.add_frame(a, 1, {1: reading(1, 10)})
    store.add_frame(b, 1, {26: reading(26, 11)})
    assert set(store.load_frame(a, 1)) == {1}
    assert set(store.load_frame(b, 1)) == {26}


# Positions and active set come back as they were, even if the live table changed afterwards
def test_session_snapshot_is_frozen(store):
    positions = dict(POSITIONS)
    active = set(ACTIVE)
    session = store.new_session(positions, active, note="before edits")
    positions[1] = (0.0, 0.0)  # someone edits the table later
    active.add(2)
    stored_positions, stored_active, note = store.load_session(session)
    assert stored_positions == POSITIONS
    assert stored_active == ACTIVE
    assert note == "before edits"


# Going through storage and back gives the same reconstruction as processing directly
def test_reprocessing_matches_direct(store):
    from backend.detector import total_power_db
    from backend.synthetic import synthetic_frame
    from backend.positions import load_positions, locate
    from backend.metrics import hemisphere_grid, rbf
    positions = load_positions("config/slots_old36.csv")
    data = synthetic_frame(positions, 30, 45, missing=[3, 17])
    session = store.new_session(positions, set(positions), note="e2e")
    store.add_frame(session, 1, data)

    def pattern(d, pos):
        located, _ = locate(d, pos)
        gt, gp = hemisphere_grid(10)
        return rbf([r["theta_deg"] for r in located], [r["phi_deg"] for r in located], total_power_db(located), gt, gp)

    stored_positions, _, _ = store.load_session(session)
    assert pattern(store.load_frame(session, 1), stored_positions) == pytest.approx(pattern(data, positions))


# Storing a frame number twice in one session is refused with a clear message, and the first copy stays
def test_duplicate_frame_refused(store):
    session = store.new_session(POSITIONS, ACTIVE)
    store.add_frame(session, 3, {1: reading(1, 10)})
    with pytest.raises(ValueError, match="frame 3"):
        store.add_frame(session, 3, {26: reading(26, 11)})
    assert set(store.load_frame(session, 3)) == {1}


# The test frequency is stored with the session; a session without one, or a database made before the column existed, gives None
def test_session_frequency(store, tmp_path):
    import sqlite3
    a = store.new_session(POSITIONS, ACTIVE, freq_ghz=28)
    b = store.new_session(POSITIONS, ACTIVE)
    assert [s["freq_ghz"] for s in store.list_sessions()] == [28, None]
    old = sqlite3.connect(tmp_path / "old.sqlite")
    old.execute("CREATE TABLE sessions (id INTEGER PRIMARY KEY, started REAL, note TEXT)")
    old.execute("INSERT INTO sessions (started, note) VALUES (0, 'before')"); old.commit(); old.close()
    assert [(s["note"], s["freq_ghz"]) for s in Storage(tmp_path / "old.sqlite").list_sessions()] == [("before", None)]


# Sessions and their frames can be listed without knowing the numbers
def test_list_sessions_and_frames(store):
    a = store.new_session(POSITIONS, ACTIVE, note="first")
    b = store.new_session(POSITIONS, ACTIVE, note="second")
    store.add_frame(b, 5, {1: reading(1, 10)})
    store.add_frame(b, 2, {1: reading(1, 10)})
    sessions = store.list_sessions()
    assert [s["id"] for s in sessions] == [a, b]
    assert [s["note"] for s in sessions] == ["first", "second"]
    assert [s["frames"] for s in sessions] == [0, 2]
    assert store.list_frames(b) == [2, 5]
    assert store.list_frames(a) == []

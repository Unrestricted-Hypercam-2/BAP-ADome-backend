# SQLite storage: one slot snapshot per session, raw readings per frame, and reload for reprocessing.
import json
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, started REAL, note TEXT, freq_ghz REAL);
CREATE TABLE IF NOT EXISTS slots (session INTEGER, pogo_id INTEGER, theta REAL, phi REAL, active INTEGER,
                                  PRIMARY KEY (session, pogo_id));
CREATE TABLE IF NOT EXISTS readings (session INTEGER, frame INTEGER, pogo_id INTEGER, received REAL, payload TEXT,
                                     PRIMARY KEY (session, frame, pogo_id));
CREATE TABLE IF NOT EXISTS offsets (session INTEGER, pogo_id INTEGER, offset_db REAL, PRIMARY KEY (session, pogo_id));
"""


# One SQLite file holding raw readings plus the slot table and active set as they were per session
class Storage:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        if "freq_ghz" not in [c[1] for c in self.db.execute("PRAGMA table_info(sessions)")]:  # database from before the test frequency was stored
            self.db.execute("ALTER TABLE sessions ADD COLUMN freq_ghz REAL")

    # Start a session; the position table and active set are copied so later edits don't change old data
    def new_session(self, positions, active, note="", freq_ghz=None):
        cur = self.db.execute("INSERT INTO sessions (started, note, freq_ghz) VALUES (?, ?, ?)", (time.time(), note, freq_ghz))
        session = cur.lastrowid
        self.db.executemany("INSERT INTO slots VALUES (?, ?, ?, ?, ?)",
                            [(session, p, t, f, p in active) for p, (t, f) in positions.items()])
        self.db.commit()
        return session

    # Store one frame's measurement_data as received; the reading dicts are kept whole as JSON
    def add_frame(self, session, frame_id, measurement_data):
        if frame_id in self.list_frames(session):  # refuse rather than overwrite measured data
            raise ValueError(f"session {session} already has frame {frame_id}")
        now = time.time()
        self.db.executemany("INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
                            [(session, frame_id, p, now, json.dumps(r)) for p, r in measurement_data.items()])
        self.db.commit()

    # All sessions, oldest first, with the test frequency (None if not recorded) and how many frames each holds
    def list_sessions(self):
        rows = self.db.execute("SELECT id, started, note, freq_ghz, (SELECT COUNT(DISTINCT frame) FROM readings WHERE session = id)"
                               " FROM sessions ORDER BY id")
        return [{"id": i, "started": t, "note": n, "freq_ghz": g, "frames": f} for i, t, n, g, f in rows]

    # Frame numbers stored in a session, in order
    def list_frames(self, session):
        rows = self.db.execute("SELECT DISTINCT frame FROM readings WHERE session = ? ORDER BY frame", (session,))
        return [f for (f,) in rows]

    # Positions, active set and note as they were when the session started
    def load_session(self, session):
        rows = self.db.execute("SELECT pogo_id, theta, phi, active FROM slots WHERE session = ?", (session,))
        positions, active = {}, set()
        for p, t, f, is_active in rows:
            positions[p] = (t, f)
            if is_active:
                active.add(p)
        (note,) = self.db.execute("SELECT note FROM sessions WHERE id = ?", (session,)).fetchone()
        return positions, active, note

    def load_frame(self, session, frame_id):
        rows = self.db.execute("SELECT pogo_id, payload FROM readings WHERE session = ? AND frame = ?",
                               (session, frame_id))
        return {p: json.loads(payload) for p, payload in rows}

    # Calibration offsets (dB per pogo_id) of a session; replaces any earlier set for that session
    def set_offsets(self, session, offsets):
        self.db.execute("DELETE FROM offsets WHERE session = ?", (session,))
        self.db.executemany("INSERT INTO offsets VALUES (?, ?, ?)", [(session, p, float(o)) for p, o in offsets.items()])
        self.db.commit()

    def load_offsets(self, session):
        return {p: o for p, o in self.db.execute("SELECT pogo_id, offset_db FROM offsets WHERE session = ?", (session,))}

    # (session, offsets) of the newest session that has offsets, (None, {}) if none has
    def latest_offsets(self):
        row = self.db.execute("SELECT MAX(session) FROM offsets").fetchone()
        return (row[0], self.load_offsets(row[0])) if row[0] is not None else (None, {})

import sqlite3
import time
from datetime import datetime, timezone

DB_PATH = "data/reddit.db"


def run_phase7():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # ---------------- Create tables (idempotent) ----------------

    cur.execute("""
        CREATE TABLE IF NOT EXISTS narrative_state_rolling (
            narrative_id INTEGER PRIMARY KEY,
            rank INTEGER,
            velocity REAL,
            acceleration REAL,
            priority REAL,
            score REAL,
            computed_at REAL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS narrative_state_daily (
            date TEXT,
            narrative_id INTEGER,
            rank INTEGER,
            velocity REAL,
            acceleration REAL,
            priority REAL,
            score REAL,
            PRIMARY KEY (date, narrative_id)
        )
    """)

    # ---------------- Fetch narratives ----------------

    rows = cur.execute("""
        SELECT id, velocity, acceleration, priority
        FROM narratives
        WHERE velocity != 0
    """).fetchall()

    if not rows:
        print(f"[{time.strftime('%H:%M:%S')}] 🧠 Phase 7 skipped (no active narratives)")
        conn.close()
        return

    # ---------------- Score & rank ----------------

    scored = []
    for nid, v, a, p in rows:
        score = (v * 0.6) + (a * 0.3) + (p * 0.1)
        scored.append((nid, v, a, p, score))

    scored.sort(key=lambda x: x[4], reverse=True)

    now_ts = time.time()

    # ---------------- Rolling state ----------------

    cur.execute("DELETE FROM narrative_state_rolling")

    for rank, (nid, v, a, p, score) in enumerate(scored, start=1):
        cur.execute("""
            INSERT INTO narrative_state_rolling
            (narrative_id, rank, velocity, acceleration, priority, score, computed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (nid, rank, v, a, p, score, now_ts))

    # ---------------- Daily snapshot ----------------

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for rank, (nid, v, a, p, score) in enumerate(scored, start=1):
        cur.execute("""
            INSERT OR REPLACE INTO narrative_state_daily
            (date, narrative_id, rank, velocity, acceleration, priority, score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (today, nid, rank, v, a, p, score))

    conn.commit()
    conn.close()

    print(
        f"[{time.strftime('%H:%M:%S')}] 🧠 Phase 7 updated | "
        f"ranked={len(scored)} narratives"
    )

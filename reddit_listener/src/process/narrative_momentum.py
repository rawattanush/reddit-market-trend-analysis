import sqlite3
import time
from pathlib import Path

DB_PATH = Path("data/reddit.db")

WINDOW = 3 * 3600  # 3-hour rolling window
EPS = 1e-6         # avoid divide-by-zero


def compute_narrative_momentum():
    now = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    narratives = cur.execute("""
        SELECT id, velocity
        FROM narratives
        WHERE state IN ('hot', 'warm')
    """).fetchall()

    for narrative_id, last_velocity in narratives:

        rows = cur.execute("""
            SELECT p.score_delta, p.last_score_check_utc
            FROM posts p
            JOIN post_narrative_map m
              ON p.id = m.post_id
            WHERE m.narrative_id = ?
              AND p.last_score_check_utc IS NOT NULL
              AND ? - p.last_score_check_utc <= ?
        """, (narrative_id, now, WINDOW)).fetchall()

        if not rows:
            velocity = 0
            acceleration = -last_velocity
            breadth = 0
        else:
            total_delta = sum(r[0] for r in rows if r[0] is not None)
            time_span = max(now - min(r[1] for r in rows), EPS)

            velocity = total_delta / (time_span / 3600)
            acceleration = velocity - last_velocity
            breadth = len(rows)

        # ---- Momentum state classification ----
        if velocity > 0 and acceleration > 0:
            state = "accelerating"
        elif velocity > 0 and acceleration < 0:
            state = "peaking"
        elif velocity <= 0 and last_velocity > 0:
            state = "cooling"
        else:
            state = "flat"

        cur.execute("""
            UPDATE narratives
            SET last_velocity = velocity,
                velocity = ?,
                acceleration = ?,
                momentum_state = ?
            WHERE id = ?
        """, (
            velocity,
            acceleration,
            state,
            narrative_id
        ))

    conn.commit()
    conn.close()

import sqlite3
import time
from pathlib import Path

DB_PATH = Path("data/reddit.db")

# ----------- TUNABLE PARAMETERS -----------
HOT_WINDOW = 6 * 3600        # 6 hours
WARM_WINDOW = 24 * 3600      # 24 hours
MIN_POSTS_HOT = 3
MIN_SCORE_HOT = 50
# -----------------------------------------

def evaluate_narratives():
    now = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT id, first_seen_at, last_seen_at, post_count, total_score
        FROM narratives
    """).fetchall()

    for (
        narrative_id,
        first_seen,
        last_seen,
        post_count,
        total_score
    ) in rows:

        age = now - first_seen
        inactivity = now - last_seen

        # ---- Priority score (continuous) ----
        priority = (
            post_count * 1.5 +
            total_score * 0.1 -
            age / 3600
        )

        # ---- State classification ----
        if (
            inactivity <= HOT_WINDOW and
            post_count >= MIN_POSTS_HOT and
            total_score >= MIN_SCORE_HOT
        ):
            state = "hot"

        elif inactivity <= WARM_WINDOW:
            state = "warm"

        else:
            state = "cold"

        cur.execute("""
            UPDATE narratives
            SET state = ?, priority = ?
            WHERE id = ?
        """, (state, priority, narrative_id))

    conn.commit()
    conn.close()

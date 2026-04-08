import sqlite3
import time
from pathlib import Path

from src.process.score_refresher import fetch_post_score
from src.storage.db import update_post_score

DB_PATH = Path("data/reddit.db")

SCORE_REFRESH_WINDOW = 12 * 3600  # 12 hours


def refresh_scores_for_hot_narratives():
    now = time.time()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT DISTINCT p.id, p.created_utc
        FROM posts p
        JOIN post_narrative_map m ON p.id = m.post_id
        JOIN narratives n ON m.narrative_id = n.id
        WHERE n.state = 'hot'
    """).fetchall()

    for post_id, created_utc in rows:
        if now - created_utc > SCORE_REFRESH_WINDOW:
            continue

        try:
            new_score = fetch_post_score(post_id)
            if new_score is not None:
                update_post_score(post_id, new_score, now)
        except Exception as e:
            print(f"⚠️ Score refresh failed for {post_id}: {e}")

    conn.close()

import sqlite3
import time
import requests
import random
from pathlib import Path

# ---------------- CONFIG ----------------

DB_PATH = Path("data/reddit.db")

REFRESH_WINDOW_HOURS = 24          # only refresh recent posts
MAX_POSTS_PER_RUN = 150            # hard safety cap
BASE_SLEEP = 2.0                   # seconds
JITTER = 0.5                       # ± jitter

HEADERS = {
    "User-Agent": "market-narrative-listener/0.1 (no-api)"
}

# ---------------- REDDIT FETCH ----------------

def fetch_post_score(post_id):
    """
    Fetch live score for a Reddit post by ID (no API).
    """
    url = f"https://www.reddit.com/by_id/t3_{post_id}.json"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return None

        data = r.json()
        children = data.get("data", {}).get("children", [])
        if not children:
            return None

        return children[0]["data"].get("score")

    except Exception:
        return None

# ---------------- SCORE REFRESH LOOP ----------------

def refresh_scores():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cutoff = time.time() - REFRESH_WINDOW_HOURS * 3600

    rows = cur.execute("""
        SELECT id, score, last_score
        FROM posts
        WHERE created_utc > ?
          AND (
                last_score_check_utc IS NULL
                OR (strftime('%s','now') - last_score_check_utc) > 1800
              )
        LIMIT ?
    """, (cutoff, MAX_POSTS_PER_RUN)).fetchall()

    if not rows:
        print("📈 Phase 4.5 score refresh skipped (no eligible posts)")
        conn.close()
        return

    updated = 0
    max_delta = 0

    print(f"🔁 Refreshing {len(rows)} posts")

    for post_id, score, last_score in rows:
        new_score = fetch_post_score(post_id)
        if new_score is None:
            continue

        # ---- CORRECT SNAPSHOT LOGIC ----
        previous_score = (
            last_score if last_score is not None
            else score if score is not None
            else 0
        )

        delta = new_score - previous_score

        if delta != 0:
            updated += 1
            max_delta = max(max_delta, abs(delta))

        cur.execute("""
            UPDATE posts
            SET
                last_score = score,
                score = ?,
                score_delta = ?,
                last_score_check_utc = strftime('%s','now')
            WHERE id = ?
        """, (new_score, delta, post_id))

        # polite pacing
        time.sleep(random.uniform(BASE_SLEEP - JITTER, BASE_SLEEP + JITTER))

    conn.commit()
    conn.close()

    print(
        f"📈 Phase 4.5 score refresh completed | "
        f"updated={updated}/{len(rows)} | maxΔ={max_delta}"
    )

# ---------------- ENTRY ----------------

if __name__ == "__main__":
    refresh_scores()

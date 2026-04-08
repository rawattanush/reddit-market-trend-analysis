import sqlite3
import time

from src.fetch.comment_fetcher import fetch_top_comments

DB_PATH = "data/reddit.db"

NOW = lambda: time.time()

# Time windows
ROUND_0_MIN = 2 * 3600
ROUND_0_MAX = 6 * 3600
ROUND_1_MIN = 18 * 3600
ROUND_1_MAX = 36 * 3600

MAX_POSTS_PER_RUN = 10  # safety cap


def snapshot_comments_for_eligible_posts():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    now = NOW()
    processed = 0

    print(f"[{time.strftime('%H:%M:%S')}] 🔍 Phase 3 check running")

    rows = cur.execute(
        """
        SELECT id, created_utc, comment_fetch_round
        FROM posts
        WHERE
            (
                comment_fetch_round = 0
                AND created_utc BETWEEN ? AND ?
            )
            OR
            (
                comment_fetch_round = 1
                AND created_utc BETWEEN ? AND ?
            )
        ORDER BY created_utc ASC
        LIMIT ?
        """,
        (
            now - ROUND_0_MAX, now - ROUND_0_MIN,
            now - ROUND_1_MAX, now - ROUND_1_MIN,
            MAX_POSTS_PER_RUN
        )
    ).fetchall()

    if not rows:
        print("💬 Phase 3: no eligible posts")
        conn.close()
        return

    for post_id, created_utc, round_no in rows:
        comments = fetch_top_comments(post_id)

        for c in comments:
            cur.execute(
                """
                INSERT OR IGNORE INTO comments
                (comment_id, post_id, body, score, created_utc)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    c["comment_id"],
                    c["post_id"],
                    c["body"],
                    c["score"],
                    c["created_utc"]
                )
            )

        # Advance round
        cur.execute(
            """
            UPDATE posts
            SET
                comment_fetch_round = comment_fetch_round + 1,
                last_comment_fetch_utc = ?
            WHERE id = ?
            """,
            (now, post_id)
        )

        processed += 1
        time.sleep(2)  # HARD rate-limit safety

    conn.commit()
    conn.close()

    print(f"💬 Phase 3 comment snapshots processed: {processed}")

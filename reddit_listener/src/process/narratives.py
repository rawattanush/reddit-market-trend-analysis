import re
import sqlite3
from pathlib import Path

DB_PATH = Path("data/reddit.db")

STOPWORDS = {
    "the", "is", "are", "to", "of", "and", "in", "on", "for",
    "we", "will", "this", "that", "it"
}

def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    tokens = [t for t in text.split() if t not in STOPWORDS]
    return " ".join(tokens)


def cluster_posts_into_narratives():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # get posts not yet mapped
    rows = cur.execute("""
        SELECT p.id, p.title, p.created_utc, p.score
        FROM posts p
        LEFT JOIN post_narrative_map m ON p.id = m.post_id
        WHERE m.post_id IS NULL
    """).fetchall()

    for post_id, title, created_utc, score in rows:
        canon = normalize(title)

        existing = cur.execute("""
            SELECT id, post_count, total_score
            FROM narratives
            WHERE canonical_text = ?
        """, (canon,)).fetchone()

        if existing:
            narrative_id, post_count, total_score = existing
            cur.execute("""
                UPDATE narratives
                SET last_seen_at = ?,
                    post_count = ?,
                    total_score = ?
                WHERE id = ?
            """, (
                created_utc,
                post_count + 1,
                total_score + score,
                narrative_id
            ))
        else:
            cur.execute("""
                INSERT INTO narratives (
                    canonical_text, first_seen_at,
                    last_seen_at, post_count, total_score
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                canon, created_utc, created_utc, 1, score
            ))
            narrative_id = cur.lastrowid

        cur.execute("""
            INSERT OR IGNORE INTO post_narrative_map
            (post_id, narrative_id)
            VALUES (?, ?)
        """, (post_id, narrative_id))

    conn.commit()
    conn.close()

import sqlite3
from pathlib import Path

DB_PATH = Path("data/reddit.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # ================= POSTS =================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS posts (
        id TEXT PRIMARY KEY,
        subreddit TEXT,
        title TEXT,
        selftext TEXT,

        score INTEGER,
        last_score INTEGER,
        score_delta INTEGER,
        last_score_check_utc REAL,

        created_utc REAL,
        url TEXT,
        post_hint TEXT,
        is_self INTEGER,
        root_post_id TEXT
    )
    """)

    # ================= NARRATIVES =================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS narratives (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        canonical_text TEXT UNIQUE,

        first_seen_at REAL,
        last_seen_at REAL,

        post_count INTEGER,
        total_score INTEGER,

        state TEXT DEFAULT 'cold',
        priority REAL DEFAULT 0,

        velocity REAL DEFAULT 0,
        last_velocity REAL DEFAULT 0,
        acceleration REAL DEFAULT 0,
        momentum_state TEXT DEFAULT 'flat'
    )
    """)

    # ================= POST ↔ NARRATIVE MAP =================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS post_narrative_map (
        post_id TEXT,
        narrative_id INTEGER,
        PRIMARY KEY (post_id, narrative_id)
    )
    """)

    # ================= COMMENTS =================
    cur.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        id TEXT PRIMARY KEY,
        post_id TEXT,
        narrative_id INTEGER,
        body TEXT,
        score INTEGER,
        created_utc REAL
    )
    """)

    conn.commit()
    conn.close()


# ================= INSERT POSTS (PHASE 1) =================
def insert_posts(posts):
    conn = get_connection()
    cur = conn.cursor()

    for p in posts:
        try:
            cur.execute("""
            INSERT INTO posts (
                id, subreddit, title, selftext,
                score, last_score, score_delta, last_score_check_utc,
                created_utc, url, post_hint, is_self, root_post_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["id"],
                p["subreddit"],
                p["title"],
                p["selftext"],
                p["score"],
                p["score"],        # last_score init
                0,                  # score_delta init
                p["created_utc"],   # last_score_check init
                p["created_utc"],
                p["url"],
                p["post_hint"],
                int(p["is_self"]),
                p["root_post_id"]
            ))
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    conn.close()


# ================= UPDATE SCORE (PHASE 4.5) =================
def update_post_score(post_id, new_score, now):
    conn = get_connection()
    cur = conn.cursor()

    row = cur.execute("""
        SELECT last_score FROM posts WHERE id = ?
    """, (post_id,)).fetchone()

    if not row:
        conn.close()
        return

    last_score = row[0]
    delta = new_score - last_score

    cur.execute("""
        UPDATE posts
        SET score = ?,
            last_score = ?,
            score_delta = ?,
            last_score_check_utc = ?
        WHERE id = ?
    """, (
        new_score,
        new_score,
        delta,
        now,
        post_id
    ))

    conn.commit()
    conn.close()


# ================= INSERT COMMENTS (PHASE 3) =================
def insert_comments(comments, post_id, narrative_id):
    conn = get_connection()
    cur = conn.cursor()

    for c in comments:
        try:
            cur.execute("""
            INSERT INTO comments (
                id, post_id, narrative_id,
                body, score, created_utc
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """, (
                c["id"],
                post_id,
                narrative_id,
                c["body"],
                c["score"],
                c["created_utc"]
            ))
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    conn.close()

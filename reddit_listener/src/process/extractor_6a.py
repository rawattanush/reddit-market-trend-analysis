import sqlite3
import json
import os
import re
import time

DB_PATH = "data/reddit.db"
OUTPUT_DIR = "outputs/extracted_facts"

os.makedirs(OUTPUT_DIR, exist_ok=True)

NUMBER_PATTERN = re.compile(
    r"""
    (?:
        ₹\s?\d+(?:,\d+)*(?:\.\d+)? |
        \$\s?\d+(?:,\d+)*(?:\.\d+)? |
        \d+(?:\.\d+)?\s?% |
        \d+\s?(?:years?|months?|weeks?)
    )
    """,
    re.VERBOSE | re.IGNORECASE
)

SPECULATIVE_WORDS = [
    "might", "could", "may", "possibly", "likely",
    "rumor", "rumour", "speculation", "expected"
]


def extract_numbers(text):
    return list(set(m.group(0) for m in NUMBER_PATTERN.finditer(text)))


def extract_speculation(text):
    lower = text.lower()
    return [w for w in SPECULATIVE_WORDS if w in lower]


def fetch_comments_for_post(cur, post_id):
    rows = cur.execute(
        """
        SELECT body
        FROM comments
        WHERE post_id = ?
        ORDER BY score DESC
        LIMIT 50
        """,
        (post_id,)
    ).fetchall()

    return [r[0] for r in rows]


def extract():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    posts = cur.execute(
        """
        SELECT id, title, selftext
        FROM posts
        WHERE score >= 5
        """
    ).fetchall()

    print(f"Extracting facts from {len(posts)} posts")

    for post_id, title, selftext in posts:
        comments = fetch_comments_for_post(cur, post_id)

        combined_text = (
            (title or "") + "\n" +
            (selftext or "") + "\n" +
            "\n".join(comments)
        )

        extracted = {
            "post_id": post_id,
            "numbers": extract_numbers(combined_text),
            "speculative_terms": extract_speculation(combined_text),
            "has_comments": bool(comments),
            "comment_count": len(comments),
            "raw_excerpt": combined_text[:2000],
            "extracted_at": time.time()
        }

        out_path = os.path.join(
            OUTPUT_DIR,
            f"post_{post_id}_facts.json"
        )

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(extracted, f, indent=2)

        print(f"✓ Saved {out_path}")

    conn.close()


if __name__ == "__main__":
    extract()

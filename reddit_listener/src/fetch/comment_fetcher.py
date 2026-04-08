import requests
import time

HEADERS = {
    "User-Agent": "market-narrative-listener/0.1 (no-api)"
}

def fetch_top_comments(post_id, limit=20, min_score=5):
    """
    Fetch top-level comments for a post.
    """
    url = f"https://www.reddit.com/comments/{post_id}.json"
    resp = requests.get(url, headers=HEADERS, timeout=10)

    # Handle rate-limit / HTML responses safely
    if resp.status_code != 200:
        return []

    data = resp.json()
    comments = []

    for item in data[1]["data"]["children"]:
        if item["kind"] != "t1":
            continue

        d = item["data"]
        if d.get("score", 0) < min_score:
            continue

        comments.append({
            "comment_id": d["id"],
            "post_id": post_id,
            "body": d.get("body", ""),
            "score": d.get("score", 0),
            "created_utc": d.get("created_utc", 0),
        })

        if len(comments) >= limit:
            break

    return comments

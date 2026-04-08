import requests

HEADERS = {
    "User-Agent": "market-narrative-listener/0.1 (no-api)"
}

def fetch_new_posts(subreddit, limit=50):
    url = f"https://www.reddit.com/r/{subreddit}/new.json"
    params = {"limit": limit}

    resp = requests.get(url, headers=HEADERS, params=params, timeout=10)

    # ---- HARD GUARDS ----
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}")

    content_type = resp.headers.get("Content-Type", "")
    if not content_type.startswith("application/json"):
        raise RuntimeError("Non-JSON response (likely rate-limited)")

    data = resp.json()

    if "data" not in data or "children" not in data["data"]:
        raise RuntimeError("Malformed Reddit response")

    posts = []

    for child in data["data"]["children"]:
        d = child.get("data", {})

        # root post handling (crossposts)
        if "crosspost_parent" in d:
            root_id = d["crosspost_parent"].replace("t3_", "")
        else:
            root_id = d.get("id")

        posts.append({
            "id": d.get("id"),
            "subreddit": subreddit,
            "title": d.get("title", ""),
            "selftext": d.get("selftext", ""),
            "score": d.get("score", 0),
            "created_utc": d.get("created_utc"),
            "url": d.get("url"),
            "post_hint": d.get("post_hint"),
            "is_self": d.get("is_self", False),
            "root_post_id": root_id
        })

    return posts

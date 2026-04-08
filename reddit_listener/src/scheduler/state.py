from src.scheduler.config import now, next_interval

def init_schedule(subreddits):
    schedule = {}
    current = now()

    for sub in subreddits:
        schedule[sub["name"]] = {
            "next_fetch": current,
            "base": sub["base"],
            "jitter": sub["jitter"]
        }

    return schedule


def update_next_fetch(schedule, subreddit):
    entry = schedule[subreddit]
    entry["next_fetch"] = now() + next_interval(
        entry["base"], entry["jitter"]
    )

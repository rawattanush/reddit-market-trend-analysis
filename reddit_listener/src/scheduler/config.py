import random
import time

SUBREDDITS = [
    # Tier 1 — Indian markets
    {"name": "IndianStockMarket", "base": 11 * 60, "jitter": 90},
    {"name": "IndianStreetBets", "base": 11 * 60, "jitter": 90},
    {"name": "IndiaInvestments", "base": 12 * 60, "jitter": 90},

    # Tier 2 — Global retail
    {"name": "wallstreetbets", "base": 20 * 60, "jitter": 120},

    # Tier 3 — Commodities
    {"name": "Commodities", "base": 35 * 60, "jitter": 300},
]

def next_interval(base, jitter):
    return base + random.randint(-jitter, jitter)

def now():
    return time.time()

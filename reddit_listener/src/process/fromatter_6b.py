import sqlite3
import json
import subprocess
import time
from pathlib import Path

# ---------------- CONFIG ----------------

DB_PATH = Path("data/reddit.db")
OUTPUT_DIR = Path("outputs/summaries")
MODEL = "qwen2.5vl:7b"
NARRATIVE_LIMIT = 5  # intentional cap per run

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------- DB FETCHING ----------------

def fetch_narratives(limit=NARRATIVE_LIMIT):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT
            id,
            canonical_text,
            state,
            velocity,
            acceleration,
            last_seen_at
        FROM narratives
        WHERE state IN ('hot', 'warm')
        ORDER BY velocity DESC
        LIMIT ?
    """, (limit,)).fetchall()

    conn.close()
    return rows


def fetch_top_comments(narrative_id, limit=3):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT body
        FROM comments
        WHERE narrative_id = ?
        ORDER BY score DESC
        LIMIT ?
    """, (narrative_id, limit)).fetchall()

    conn.close()
    return [r[0] for r in rows]

# ---------------- CONFIDENCE LOGIC ----------------

def compute_confidence(comment_count, velocity):
    """
    Conservative, evidence-weighted confidence score.
    """
    base = 0.2
    comment_boost = min(0.4, 0.15 * comment_count)
    velocity_boost = min(0.3, velocity / 50)
    return round(min(1.0, base + comment_boost + velocity_boost), 2)

# ---------------- JSON EXTRACTION (CRITICAL FIX) ----------------

def extract_json(text):
    """
    Safely extract first JSON object from LLM output.
    Handles extra text, markdown, explanations, etc.
    """
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        return None

    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None

# ---------------- PROMPT ----------------

def build_prompt(payload):
    return f"""
You are a Market Intelligence Analyst.

Your task is to convert raw discussion fragments into a
STRICT, EVIDENCE-BASED market summary.

ENTITY & NUMERIC PRESERVATION RULE:
- Any company name, institution, person, country, stock, or index mentioned MUST appear verbatim in the summary.
- Any number, percentage, price, or ratio mentioned MUST be preserved exactly.
- Do NOT round, estimate, or generalize numbers.
- If no names or numbers are present, state that explicitly.

NEGATIVE CONSTRAINTS (MANDATORY):
- Do NOT use external knowledge
- Do NOT speculate or infer causality
- Do NOT connect ideas unless explicitly stated
- Do NOT guess missing information
- If evidence is weak, say "insufficient information"

OUTPUT RULES:
- Output JSON ONLY
- Follow the schema EXACTLY
- Confidence MUST be a NUMBER between 0 and 1
- Do NOT include reasoning steps

SCHEMA:
{{
  "headline": string,
  "summary": string,
  "sentiment": "positive" | "negative" | "neutral",
  "entities": [string],
  "market_implication": string,
  "confidence": number,
  "self_score": number
}}

SELF-EVALUATION RULE:
- After generating the summary, rate its quality from 1–10
- Put this rating in "self_score"

GOOD EXAMPLE:
{{
  "headline": "Discussion on rising bond yields",
  "summary": "Posts discuss rising bond yields with concerns about equity valuation pressure. Comments reference macroeconomic uncertainty but lack specific data.",
  "sentiment": "neutral",
  "entities": ["bond yields", "equities"],
  "market_implication": "insufficient information",
  "confidence": 0.45,
  "self_score": 8
}}

INPUT:
{json.dumps(payload, indent=2)}
""".strip()

# ---------------- OLLAMA CALL ----------------

def run_ollama(prompt):
    result = subprocess.run(
        ["ollama", "run", MODEL],
        input=prompt,
        text=True,
        capture_output=True
    )
    return result.stdout.strip()

# ---------------- MAIN PHASE 6 ----------------

def summarize():
    narratives = fetch_narratives()

    if not narratives:
        print("ℹ️ No HOT/WARM narratives to summarize.")
        return

    for nid, text, state, vel, acc, last_seen in narratives:
        comments = fetch_top_comments(nid)
        comment_count = len(comments)

        if comment_count == 0:
            comments = ["No high-signal comments available"]

        confidence = compute_confidence(comment_count, vel)

        payload = {
            "narrative": text,
            "state": state,
            "velocity": round(vel or 0, 2),
            "acceleration": round(acc or 0, 2),
            "last_seen_hours_ago": round((time.time() - last_seen) / 3600, 2),
            "evidence_level": "low" if comment_count < 2 else "moderate",
            "top_comments": comments,
            "precomputed_confidence": confidence
        }

        prompt = build_prompt(payload)

        print(f"🧠 Summarizing narrative {nid}...")
        raw_output = run_ollama(prompt)

        parsed = extract_json(raw_output)

        if not parsed:
            print("⚠️ Invalid JSON output. Skipping.")
            continue

        if parsed.get("self_score", 0) < 7:
            print("⚠️ Low self-score. Flagged for review.")
            continue

        ts = int(time.time())
        out_file = OUTPUT_DIR / f"narrative_{nid}_{ts}.json"

        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(parsed, f, indent=2)

        print(f"✅ Saved → {out_file}")

# ---------------- ENTRY ----------------

if __name__ == "__main__":
    summarize()

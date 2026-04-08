import os
import json
import sqlite3
from datetime import datetime, timezone

import ollama


# ---------------- CONFIG ----------------

DB_PATH = "data/reddit.db"

MODEL = "qwen2.5:7b"
MAX_PROMPT_CHARS = 6000   # critical for stability on Windows
TOP_NARRATIVES = 5

OUT_JSON_DIR = "outputs/briefs/json"
OUT_TEXT_DIR = "outputs/briefs/text"

os.makedirs(OUT_JSON_DIR, exist_ok=True)
os.makedirs(OUT_TEXT_DIR, exist_ok=True)


# ---------------- DB LOAD ----------------

def load_top_narratives():
    """
    Pull top accelerating / peaking narratives from Phase 7 output.
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    rows = cur.execute("""
        SELECT
            id,
            canonical_text,
            velocity,
            acceleration,
            momentum_state,
            priority
        FROM narratives
        WHERE velocity != 0
        ORDER BY priority DESC
        LIMIT ?
    """, (TOP_NARRATIVES,)).fetchall()

    con.close()

    return rows


# ---------------- PROMPT ----------------

def build_prompt(narratives):
    """
    News-anchor style briefing prompt.
    """
    lines = []
    for i, (nid, text, vel, acc, state, prio) in enumerate(narratives, 1):
        lines.append(
            f"{i}. Topic: {text}\n"
            f"   Momentum: {state}\n"
            f"   Velocity: {vel:.2f}\n"
            f"   Acceleration: {acc:.2f}\n"
        )

    body = "\n".join(lines)

    prompt = f"""
You are a calm, analytical global market news anchor.

Create a concise spoken-style market briefing based ONLY on the topics below.
No emojis. No markdown. No bullet points in the final output.

Structure:
- Opening (1 short paragraph)
- Key Developments (one paragraph per topic)
- Closing Outlook (1 short paragraph)

Topics:
{body}
"""

    # 🔴 HARD SAFETY CAP
    if len(prompt) > MAX_PROMPT_CHARS:
        prompt = prompt[:MAX_PROMPT_CHARS]

    return prompt.strip()


# ---------------- QWEN CALL ----------------

def generate_brief(prompt):
    """
    Single-attempt Qwen call. No infinite retries.
    """
    print("🧠 Calling Qwen...")

    try:
        res = ollama.generate(
            model=MODEL,
            prompt=prompt,
            options={
                "temperature": 0.4,
                "top_p": 0.9,
                "num_ctx": 8192
            }
        )
        text = res.get("response", "").strip()
        if not text:
            raise RuntimeError("Empty response")
        print("✅ Qwen generation succeeded")
        return text

    except Exception as e:
        print("❌ Qwen call failed:", str(e))
        return None


# ---------------- SAVE ----------------

def save_outputs(text, narratives):
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")

    json_path = os.path.join(OUT_JSON_DIR, f"{ts}_brief.json")
    txt_path = os.path.join(OUT_TEXT_DIR, f"{ts}_brief.txt")

    payload = {
        "generated_at": ts,
        "model": MODEL,
        "narratives_used": [
            {
                "id": n[0],
                "text": n[1],
                "velocity": n[2],
                "acceleration": n[3],
                "state": n[4],
                "priority": n[5],
            }
            for n in narratives
        ],
        "brief": text
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(text)

    print("📄 Saved brief:")
    print("  JSON →", json_path)
    print("  TEXT →", txt_path)


# ---------------- RUN ----------------

def run():
    print("📰 Generating market podcast brief...")

    narratives = load_top_narratives()
    if not narratives:
        print("⚠️ No active narratives found")
        return

    prompt = build_prompt(narratives)
    text = generate_brief(prompt)

    if text:
        save_outputs(text, narratives)
    else:
        print("❌ Brief generation failed completely")


if __name__ == "__main__":
    run()
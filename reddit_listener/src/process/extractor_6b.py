import os
import json
import time
import subprocess

FACTS_DIR = "outputs/extracted_facts"
OUT_DIR = "outputs/intelligence"
MODEL = "qwen2.5:7b-instruct"

os.makedirs(OUT_DIR, exist_ok=True)

PROMPT = """
You are a financial market intelligence analyst.

Rules:
- Use ONLY the provided facts
- Preserve names and numbers EXACTLY
- Be conservative
- Return JSON only (no explanation)

JSON format:
{
  "headline": "",
  "claim": "",
  "sentiment": "bullish | bearish | neutral",
  "market_relevance": "ignore | watch | important",
  "time_horizon": "short_term | medium_term | long_term | unknown",
  "reasoning_notes": ""
}
"""

def call_llm(text):
    p = subprocess.run(
        ["ollama", "run", MODEL],
        input=text,
        text=True,
        capture_output=True
    )
    return p.stdout.strip()

def extract_json(text):
    s = text.find("{")
    e = text.rfind("}")
    if s == -1 or e == -1:
        return None
    try:
        return json.loads(text[s:e+1])
    except:
        return None

# 🔒 Deterministic fallback (THIS IS THE FIX)
def fallback_intelligence(facts):
    excerpt = facts.get("raw_excerpt", "")[:120]

    claim = "no_clear_claim"
    if facts.get("numbers"):
        claim = f"Numerical update mentioned: {', '.join(facts['numbers'])}"

    relevance = "ignore"
    if facts.get("numbers"):
        relevance = "watch"

    return {
        "headline": excerpt.split(".")[0],
        "claim": claim,
        "sentiment": "neutral",
        "market_relevance": relevance,
        "time_horizon": "medium_term",
        "reasoning_notes": "Generated via deterministic fallback due to weak or unstructured evidence"
    }

def compute_confidence(facts):
    c = 0.1
    if facts.get("numbers"):
        c += 0.3
    if facts.get("comment_count", 0) > 10:
        c += 0.2
    if not facts.get("speculative_terms"):
        c += 0.2
    return round(min(c, 0.9), 2)

def run():
    files = [f for f in os.listdir(FACTS_DIR) if f.endswith("_facts.json")]
    print(f"Phase 6B running on {len(files)} fact files")

    for f in files:
        with open(os.path.join(FACTS_DIR, f), "r") as fh:
            facts = json.load(fh)

        prompt = PROMPT + "\n\nFACTS:\n" + json.dumps(facts, indent=2)
        raw = call_llm(prompt)
        parsed = extract_json(raw)

        if not parsed:
            parsed = fallback_intelligence(facts)

        parsed["post_id"] = facts.get("post_id")
        parsed["confidence"] = compute_confidence(facts)
        parsed["generated_at"] = time.time()

        out_path = os.path.join(
            OUT_DIR,
            f.replace("_facts.json", "_intel.json")
        )

        with open(out_path, "w") as out:
            json.dump(parsed, out, indent=2)

        print(f"✓ Saved {out_path}")

if __name__ == "__main__":
    run()

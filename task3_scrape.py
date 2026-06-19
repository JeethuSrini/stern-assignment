#!/usr/bin/env python3
"""
Task 3 — AI shopping-response scraping.

Submits the SAME 10 shopping prompts to the OpenAI API and saves each response
as a JSON file. Designed to be run ONCE PER OCCASION (e.g. once a day via cron),
so every file carries a genuine, distinct wall-clock timestamp.

    source secrets.env && python task3_scrape.py          # run today's occasion
    python task3_scrape.py --force                         # re-run even if today done

Output: task3_responses/occasion_NN_YYYY-MM-DD/prompt_NN.json  (10 files/occasion)

HONESTY: timestamps are the real time of each call. Occasions are spread out by a
real schedule — nothing is backdated or fabricated.
"""
import os
import sys
import json
import time
import datetime

import requests
import shopping_metrics as sm

MODEL = "gpt-4o-mini"
MAX_OCCASIONS = 10
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "task3_responses")

PROMPTS = [
    "What's the best budget laptop for college students in 2026?",
    "Compare iPhone 17 vs Samsung Galaxy S26 for camera quality.",
    "Find me a gift under $50 for my mom who loves gardening.",
    "What's the best robot vacuum for pet hair?",
    "Is the Ninja air fryer worth buying, or should I get a cheaper alternative?",
    "What running shoes do podiatrists recommend for flat feet?",
    "Help me find the best deal on a 65-inch TV right now.",
    "What's the most sustainable, eco-friendly laundry detergent?",
    "Olipop vs Poppi — which is healthier?",
    "What should I look for when buying a mattress online?",
]


def call_openai(api_key: str, prompt: str) -> str:
    """One call with a single retry. Returns response text or 'ERROR'."""
    for attempt in range(2):
        try:
            r = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}",
                         "Content-Type": "application/json"},
                json={"model": MODEL, "max_tokens": 1024,
                      "messages": [{"role": "user", "content": prompt}]},
                timeout=60,
            )
            if r.status_code >= 400:
                raise RuntimeError(f"{r.status_code}: {r.text[:200]}")
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:  # noqa: BLE001 - log, retry once
            sys.stderr.write(f"  call failed (attempt {attempt + 1}): {e}\n")
            if attempt == 0:
                time.sleep(3)
    return "ERROR"


def existing_occasions():
    if not os.path.isdir(OUT):
        return []
    return sorted(d for d in os.listdir(OUT) if d.startswith("occasion_"))


def main():
    force = "--force" in sys.argv
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        sys.exit("ERROR: set OPENAI_API_KEY (source secrets.env) first.")

    os.makedirs(OUT, exist_ok=True)
    occ = existing_occasions()
    today = datetime.date.today().isoformat()

    if len(occ) >= MAX_OCCASIONS:   # hard cap, even with --force
        sys.exit(f"All {MAX_OCCASIONS} occasions already collected. Done.")
    if any(today in d for d in occ) and not force:
        sys.exit(f"An occasion was already collected today ({today}). "
                 f"Use --force for an extra one. ({len(occ)}/{MAX_OCCASIONS} done.)")

    occ_num = len(occ) + 1
    folder = os.path.join(OUT, f"occasion_{occ_num:02d}_{today}")
    os.makedirs(folder, exist_ok=True)
    sys.stderr.write(f"=== Occasion {occ_num}/{MAX_OCCASIONS}  ({today}) ===\n")

    for pid, prompt in enumerate(PROMPTS, start=1):
        sys.stderr.write(f"  prompt {pid}/10 ...\n")
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        text = call_openai(api_key, prompt)
        brands = sm.find_brands(text) if text != "ERROR" else []
        feats = sm.find_features(text) if text != "ERROR" else []
        record = {
            "occasion": occ_num,
            "date": today,
            "timestamp": ts,
            "prompt_id": pid,
            "prompt": prompt,
            "ai_model": MODEL,
            "response_text": text,
            "stats": {
                "word_count": sm.count_words(text) if text != "ERROR" else 0,
                "num_brands_mentioned": len(brands),
                "brands_mentioned": brands,
                "num_features_mentioned": len(feats),
                "features_mentioned": feats,
            },
        }
        with open(os.path.join(folder, f"prompt_{pid:02d}.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(record, fh, indent=2, ensure_ascii=False)

    print(f"Occasion {occ_num} saved -> {folder}  (10 JSON files)")
    print(f"Progress: {occ_num}/{MAX_OCCASIONS} occasions collected.")
    print("Run task3_stats.py for the summary statistics.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Task 3 — summary statistics over the retrieved JSON files.

Reports: total number of files, and per file the word count, number of brands,
and number of product features mentioned. Also writes task3_stats.csv and prints
per-occasion / per-prompt aggregates.

    python task3_stats.py
"""
import os
import csv
import glob
import json
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "task3_responses")
CSV_PATH = os.path.join(HERE, "task3_stats.csv")


def main():
    files = sorted(glob.glob(os.path.join(OUT, "occasion_*", "prompt_*.json")))
    if not files:
        print("No JSON files yet. Run task3_scrape.py first.")
        return

    rows = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        s = d["stats"]
        rows.append({
            "file": os.path.relpath(path, HERE),
            "occasion": d["occasion"],
            "date": d["date"],
            "prompt_id": d["prompt_id"],
            "word_count": s["word_count"],
            "num_brands": s["num_brands_mentioned"],
            "num_features": s["num_features_mentioned"],
            "brands": "; ".join(s["brands_mentioned"]),
            "features": "; ".join(s["features_mentioned"]),
        })

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    occasions = sorted({r["occasion"] for r in rows})
    print("=" * 70)
    print("TASK 3 — SUMMARY STATISTICS")
    print("=" * 70)
    print(f"Number of JSON files: {len(rows)}")
    print(f"Occasions collected:  {len(occasions)}  (occasion #s: {occasions})")
    print(f"Prompts per occasion: {len(rows) // max(len(occasions), 1)}")
    print(f"Per-file detail written to: {os.path.basename(CSV_PATH)}")

    print("\nPer-file stats:")
    print(f"  {'file':<42}{'words':>7}{'brands':>8}{'feats':>7}")
    for r in rows:
        print(f"  {r['file']:<42}{r['word_count']:>7}{r['num_brands']:>8}{r['num_features']:>7}")

    # Aggregates
    tot_w = sum(r["word_count"] for r in rows)
    tot_b = sum(r["num_brands"] for r in rows)
    tot_f = sum(r["num_features"] for r in rows)
    n = len(rows)
    print("\nAverages per file:"
          f"  words {tot_w / n:.1f} | brands {tot_b / n:.1f} | features {tot_f / n:.1f}")

    by_prompt = defaultdict(list)
    for r in rows:
        by_prompt[r["prompt_id"]].append(r["word_count"])
    print("\nAvg words by prompt (across occasions):")
    for pid in sorted(by_prompt):
        vals = by_prompt[pid]
        print(f"  prompt {pid:>2}: {sum(vals) / len(vals):>6.1f}  (n={len(vals)})")
    print("=" * 70)


if __name__ == "__main__":
    main()

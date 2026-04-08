"""
multi_source_validator.py
--------------------------
Cross-validates wiper-data.csv against multiple external sources using
weighted consensus voting. Runs requests in parallel and caches results
to avoid redundant fetches.

Sources (in order of reliability):
  - wipersized.com  (weight 3) — has full year-by-year tables per model
  - wiper.fit       (weight 1) — per-year pages

Usage:
    python multi_source_validator.py --sample 50   # validate 50 random rows
    python multi_source_validator.py --all          # validate everything
"""

import csv
import json
import re
import argparse
import random
import time
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

BASE_DIR      = Path(__file__).resolve().parent.parent
INPUT_CSV     = BASE_DIR / "src/main/resources/data/wiper-data.csv"
CACHE_FILE    = BASE_DIR / "pipeline/.cache.json"
REPORT_CSV    = BASE_DIR / "pipeline/validation_report.csv"
CORRECTIONS_CSV = BASE_DIR / "pipeline/validation_corrections.csv"

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
HEADERS    = {"User-Agent": USER_AGENT}


# ── Cache helpers ────────────────────────────────────────────────────────────

def load_cache() -> dict:
    return json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}

def save_cache(cache: dict):
    CACHE_FILE.write_text(json.dumps(cache, indent=2))


# ── Source fetchers ──────────────────────────────────────────────────────────

def fetch_wipersized(year: str, make: str, model: str, cache: dict) -> dict | None:
    """Fetches the full model table from wipersized.com (cached per make/model)."""
    key = f"wipersized_{make}_{model}".lower()
    if key not in cache:
        try:
            url = f"https://www.wipersized.com/{make.lower().replace(' ', '-')}/{model.lower().replace(' ', '-')}"
            resp = requests.get(url, headers=HEADERS, timeout=8)
            if resp.status_code != 200:
                cache[key] = []
            else:
                soup  = BeautifulSoup(resp.text, "html.parser")
                table = soup.find("table")
                rows  = []
                if table:
                    for tr in table.find_all("tr")[1:]:
                        cols = tr.find_all("td")
                        if len(cols) >= 3:
                            d = re.search(r"(\d+)", cols[1].get_text())
                            p = re.search(r"(\d+)", cols[2].get_text())
                            if d and p:
                                rows.append({
                                    "year":   cols[0].get_text().strip(),
                                    "driver": d.group(1),
                                    "passenger": p.group(1),
                                })
                cache[key] = rows
        except Exception:
            cache[key] = []

    return next((r for r in cache[key] if r["year"] == year), None)


def fetch_wiper_fit(year: str, make: str, model: str, cache: dict) -> dict | None:
    """Fetches a single year page from wiper.fit."""
    key = f"wiperfit_{year}_{make}_{model}".lower()
    if key not in cache:
        try:
            url = (f"https://wiper.fit/{make.lower().replace(' ', '-')}"
                   f"/{model.lower().replace(' ', '-')}/{year}")
            resp = requests.get(url, headers=HEADERS, timeout=8)
            if resp.status_code == 200:
                text = BeautifulSoup(resp.text, "html.parser").get_text()
                d = re.search(r'Driver Side\s+(\d+)"', text)
                p = re.search(r'Passenger Side\s+(\d+)"', text)
                cache[key] = {"driver": d.group(1), "passenger": p.group(1)} if d and p else None
            else:
                cache[key] = None
        except Exception:
            cache[key] = None

    return cache[key]


# ── Validation logic ─────────────────────────────────────────────────────────

def validate_row(row: dict, cache: dict) -> dict:
    year, make, model = row["year"], row["make"], row["model"]

    sources = []
    ws = fetch_wipersized(year, make, model, cache)
    if ws: sources.append({**ws, "weight": 3})

    wf = fetch_wiper_fit(year, make, model, cache)
    if wf: sources.append({**wf, "weight": 1})

    if not sources:
        return {"status": "not_found", "consensus_driver": "", "consensus_passenger": "",
                "sources_found": 0, "confidence": "none", "sources": ""}

    driver_votes    = defaultdict(int)
    passenger_votes = defaultdict(int)
    for s in sources:
        driver_votes[s["driver"]]       += s["weight"]
        passenger_votes[s["passenger"]] += s["weight"]

    con_d = max(driver_votes,    key=driver_votes.__getitem__)
    con_p = max(passenger_votes, key=passenger_votes.__getitem__)

    total      = sum(s["weight"] for s in sources)
    confidence_score = (driver_votes[con_d] + passenger_votes[con_p]) / (2 * total)
    confidence = "high" if confidence_score >= 0.8 else "medium" if confidence_score >= 0.5 else "low"

    status = "correct" if (con_d == row["driver_size"] and con_p == row["passenger_size"]) else "incorrect"

    return {
        "status":             status,
        "consensus_driver":   con_d,
        "consensus_passenger": con_p,
        "sources_found":      len(sources),
        "confidence":         confidence,
        "sources":            ", ".join(s.get("source", "") for s in sources),
    }


def validate_batch(rows: list, cache: dict) -> list:
    results = []
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(validate_row, row, cache): row for row in rows}
        for future in as_completed(futures):
            row = futures[future]
            try:
                v = future.result()
            except Exception:
                v = {"status": "error", "consensus_driver": "", "consensus_passenger": "",
                     "sources_found": 0, "confidence": "none", "sources": ""}
            results.append({**row,
                            "validation_status":   v["status"],
                            "consensus_driver":    v["consensus_driver"],
                            "consensus_passenger": v["consensus_passenger"],
                            "sources_found":       v["sources_found"],
                            "confidence":          v["confidence"],
                            "sources":             v["sources"]})
    return results


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, help="Validate N random rows")
    parser.add_argument("--all",    action="store_true", help="Validate all rows")
    args = parser.parse_args()

    cache = load_cache()
    print(f"Cache loaded ({len(cache)} entries)")

    with open(INPUT_CSV, encoding="utf-8") as f:
        all_rows = list(csv.DictReader(f))

    if args.sample:
        rows = random.sample(all_rows, min(args.sample, len(all_rows)))
    else:
        rows = all_rows if args.all else random.sample(all_rows, min(50, len(all_rows)))

    print(f"Validating {len(rows)} rows...\n")

    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["make"], row["model"])].append(row)

    all_results  = []
    corrections  = []
    stats        = {"correct": 0, "incorrect": 0, "not_found": 0, "error": 0}
    processed    = 0
    start        = time.time()

    for (make, model), batch in grouped.items():
        print(f"[{processed}/{len(rows)}] {make} {model} ({len(batch)} years)...", end=" ", flush=True)
        results = validate_batch(batch, cache)
        all_results.extend(results)

        for r in results:
            stats[r["validation_status"]] += 1
            if r["validation_status"] == "incorrect":
                corrections.append(r)
                print(f"\n  ✗ {r['year']}: {r['driver_size']}/{r['passenger_size']}"
                      f" → {r['consensus_driver']}/{r['consensus_passenger']} ({r['confidence']})")
            else:
                print(".", end="", flush=True)

        print()
        processed += len(batch)
        if processed % 100 == 0:
            save_cache(cache)

    save_cache(cache)

    # Write reports
    def write_csv(path, rows):
        if not rows: return
        keys = sorted({k for r in rows for k in r})
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader(); w.writerows(rows)

    write_csv(REPORT_CSV, all_results)
    write_csv(CORRECTIONS_CSV, corrections)

    elapsed = time.time() - start
    total   = len(rows)
    print(f"\n{'='*60}")
    print(f"Validated {total} rows in {elapsed:.1f}s ({elapsed/total:.2f}s/row)")
    print(f"Correct:    {stats['correct']}  ({stats['correct']*100//total}%)")
    print(f"Incorrect:  {stats['incorrect']}  ({stats['incorrect']*100//total}%)")
    print(f"Not found:  {stats['not_found']}")
    print(f"Errors:     {stats['error']}")
    print(f"\nReports: {REPORT_CSV}")
    if corrections:
        print(f"         {CORRECTIONS_CSV}")


if __name__ == "__main__":
    main()

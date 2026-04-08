"""
detect_anomalies.py
-------------------
Scans wiper-data.csv and flags entries that look statistically wrong
based on generational patterns within each make/model group.

Two rules:
  1. Short isolated runs — 1-2 years with different sizes, surrounded by
     consistent data on both sides (sandwiched), or trailing/leading a
     long consistent run.
  2. Major deviation — sizes that differ by 2+ inches from the model's
     dominant historical pair (the most common pair across all years,
     if it accounts for ≥40% of the model's history).

Usage:
    python detect_anomalies.py --input path/to/wiper-data.csv
"""

import csv
import argparse
from collections import defaultdict, Counter
from pathlib import Path


def detect(input_path: Path, output_path: Path):
    with open(input_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # Group rows by (make, model)
    groups = defaultdict(list)
    for r in rows:
        key = (r["make"].strip().title(), r["model"].strip().title())
        groups[key].append({
            "year":      int(r["year"]),
            "driver":    r["driver_size"].strip(),
            "passenger": r["passenger_size"].strip(),
            "row":       r,
        })

    anomalies = []

    for (make, model), history in groups.items():
        if len(history) < 3:
            continue  # not enough data to judge

        history.sort(key=lambda x: x["year"])

        # Determine dominant size pair (must be ≥40% of history)
        pairs = [(x["driver"], x["passenger"]) for x in history if x["driver"] and x["passenger"]]
        counter = Counter(pairs)
        top_pair, top_count = counter.most_common(1)[0]
        dominant = top_pair if top_count / len(history) >= 0.4 else None

        # Split history into continuous runs of the same size pair
        runs = []
        current = [history[0]]
        for entry in history[1:]:
            prev = current[-1]
            if entry["driver"] == prev["driver"] and entry["passenger"] == prev["passenger"]:
                current.append(entry)
            else:
                runs.append(current)
                current = [entry]
        runs.append(current)

        for i, run in enumerate(runs):
            d, p = run[0]["driver"], run[0]["passenger"]
            is_anomaly = False
            reason = ""

            prev_run = runs[i - 1] if i > 0 else None
            next_run = runs[i + 1] if i < len(runs) - 1 else None

            # Rule 1: short isolated run
            if len(run) <= 2:
                if prev_run and next_run:
                    if prev_run[0]["driver"] == next_run[0]["driver"] and \
                       prev_run[0]["passenger"] == next_run[0]["passenger"]:
                        is_anomaly = True
                        reason = f"Sandwiched by {prev_run[0]['driver']}/{prev_run[0]['passenger']}"
                    elif len(prev_run) >= 3 or len(next_run) >= 3:
                        is_anomaly = True
                        reason = (f"Short run between "
                                  f"{prev_run[-1]['driver']}/{prev_run[-1]['passenger']} "
                                  f"and {next_run[0]['driver']}/{next_run[0]['passenger']}")
                elif prev_run and not next_run and len(prev_run) >= 3:
                    is_anomaly = True
                    reason = f"Trailing short run after {prev_run[0]['driver']}/{prev_run[0]['passenger']}"
                elif not prev_run and next_run and len(next_run) >= 3:
                    is_anomaly = True
                    reason = f"Leading short run before {next_run[0]['driver']}/{next_run[0]['passenger']}"

            # Rule 2: major deviation from dominant pair
            if not is_anomaly and dominant and (d, p) != dominant:
                dom_d, dom_p = dominant
                try:
                    if abs(int(d) - int(dom_d)) >= 2 or abs(int(p) - int(dom_p)) >= 2:
                        is_anomaly = True
                        reason = f"Major deviation from dominant pair {dom_d}/{dom_p}"
                except ValueError:
                    pass

            if is_anomaly:
                for entry in run:
                    anomalies.append({
                        "Make":      make,
                        "Model":     model,
                        "Year":      entry["year"],
                        "Driver":    entry["driver"],
                        "Passenger": entry["passenger"],
                        "Reason":    reason,
                    })

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Make", "Model", "Year", "Driver", "Passenger", "Reason"])
        writer.writeheader()
        writer.writerows(anomalies)

    print(f"Found {len(anomalies)} suspicious entries → {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",  default="src/main/resources/data/wiper-data.csv")
    parser.add_argument("--output", default="anomalies_found.csv")
    args = parser.parse_args()
    detect(Path(args.input), Path(args.output))

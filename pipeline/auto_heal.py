"""
auto_heal.py
------------
Reads wiper-data.csv, detects anomalous entries using generational modeling,
corrects them in place, and writes a corrections log.

Same detection logic as detect_anomalies.py, but also applies the fix:
  - Sandwiched runs → corrected to match the surrounding sizes
  - Dominant pair deviations → corrected to the dominant pair

Usage:
    python auto_heal.py --input path/to/wiper-data.csv [--dry-run]
"""

import csv
import argparse
from collections import defaultdict, Counter
from pathlib import Path


def heal(input_path: Path, log_path: Path, dry_run: bool = False):
    with open(input_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    # Group by (make, model) with mutable dicts so we can patch in place
    groups = defaultdict(list)
    for r in rows:
        make  = r["make"].strip().title()
        model = r["model"].strip().title()
        groups[(make, model)].append({
            "year":      int(r["year"]),
            "driver":    r["driver_size"].strip(),
            "passenger": r["passenger_size"].strip(),
            "is_anomaly":   False,
            "fixed_driver": r["driver_size"].strip(),
            "fixed_passenger": r["passenger_size"].strip(),
            "reason":    "",
            "_row":      r,  # reference to original row dict
        })

    corrections = []

    for (make, model), history in groups.items():
        if len(history) < 3:
            continue

        history.sort(key=lambda x: x["year"])

        pairs = [(x["driver"], x["passenger"]) for x in history if x["driver"] and x["passenger"]]
        counter = Counter(pairs)
        top_pair, top_count = counter.most_common(1)[0]
        dominant = top_pair if top_count / len(history) >= 0.4 else None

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
            target_d = target_p = None

            prev_run = runs[i - 1] if i > 0 else None
            next_run = runs[i + 1] if i < len(runs) - 1 else None

            if len(run) <= 2:
                if prev_run and next_run:
                    if prev_run[0]["driver"] == next_run[0]["driver"] and \
                       prev_run[0]["passenger"] == next_run[0]["passenger"]:
                        is_anomaly = True
                        reason = f"Sandwiched by {prev_run[0]['driver']}/{prev_run[0]['passenger']}"
                        target_d, target_p = prev_run[0]["driver"], prev_run[0]["passenger"]
                    elif len(prev_run) >= 3 or len(next_run) >= 3:
                        is_anomaly = True
                        reason = "Short run between longer consistent runs"
                        target_d, target_p = (dominant if dominant else (d, p))
                elif prev_run and not next_run and len(prev_run) >= 3:
                    is_anomaly = True
                    reason = "Trailing short run"
                    target_d, target_p = prev_run[0]["driver"], prev_run[0]["passenger"]
                elif not prev_run and next_run and len(next_run) >= 3:
                    is_anomaly = True
                    reason = "Leading short run"
                    target_d, target_p = next_run[0]["driver"], next_run[0]["passenger"]

            if not is_anomaly and dominant and (d, p) != dominant:
                dom_d, dom_p = dominant
                try:
                    if abs(int(d) - int(dom_d)) >= 2 or abs(int(p) - int(dom_p)) >= 2:
                        is_anomaly = True
                        reason = f"Major deviation from dominant pair {dom_d}/{dom_p}"
                        target_d, target_p = dom_d, dom_p
                except ValueError:
                    pass

            if is_anomaly and target_d and target_p:
                for entry in run:
                    entry["is_anomaly"]      = True
                    entry["fixed_driver"]    = target_d
                    entry["fixed_passenger"] = target_p
                    entry["reason"]          = reason
                    corrections.append({
                        "Make":          make,
                        "Model":         model,
                        "Year":          entry["year"],
                        "Old_Driver":    entry["driver"],
                        "Old_Passenger": entry["passenger"],
                        "New_Driver":    target_d,
                        "New_Passenger": target_p,
                        "Reason":        reason,
                    })

    print(f"{'[DRY RUN] ' if dry_run else ''}Healing {len(corrections)} entries...")

    if not dry_run:
        # Patch original row dicts
        for (make, model), history in groups.items():
            for entry in history:
                if entry["is_anomaly"]:
                    entry["_row"]["driver_size"]    = entry["fixed_driver"]
                    entry["_row"]["passenger_size"] = entry["fixed_passenger"]

        with open(input_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote corrected data → {input_path}")

    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "Make", "Model", "Year", "Old_Driver", "Old_Passenger",
            "New_Driver", "New_Passenger", "Reason"
        ])
        writer.writeheader()
        writer.writerows(corrections)
    print(f"Corrections log → {log_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",   default="src/main/resources/data/wiper-data.csv")
    parser.add_argument("--log",     default="corrections_log.csv")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing changes")
    args = parser.parse_args()
    heal(Path(args.input), Path(args.log), dry_run=args.dry_run)

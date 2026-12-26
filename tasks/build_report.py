"""Demo step 3: total the cases for each branch."""
import csv
import time
from collections import Counter
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "samples" / "output"

totals = Counter()
with open(OUTPUT / "merged.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        totals[row["branch"]] += int(row["cases"])

with open(OUTPUT / "report.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["branch", "total_cases"])
    for branch, total in sorted(totals.items()):
        writer.writerow([branch, total])
        print(f"Branch {branch}: {total} cases")
        time.sleep(0.4)
print("Report saved to samples/output/report.csv")

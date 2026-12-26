"""Demo step 2: join the branch files into one list."""
import csv
import time
from pathlib import Path

SAMPLES = Path(__file__).resolve().parents[1] / "samples"
output = SAMPLES / "output"
output.mkdir(exist_ok=True)

rows = []
for path in sorted((SAMPLES / "input").glob("*.csv")):
    with open(path, encoding="utf-8", newline="") as f:
        branch_rows = list(csv.DictReader(f))
    rows += branch_rows
    print(f"Read {len(branch_rows)} rows from {path.name}")
    time.sleep(0.4)

with open(output / "merged.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["branch", "month", "cases"])
    writer.writeheader()
    writer.writerows(rows)
print(f"Merged {len(rows)} rows.")

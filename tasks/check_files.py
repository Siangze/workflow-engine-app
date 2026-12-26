"""Demo step 1: stop early if an input file is missing."""
import sys
import time
from pathlib import Path

INPUT = Path(__file__).resolve().parents[1] / "samples" / "input"
EXPECTED = ["branch_a.csv", "branch_b.csv", "branch_c.csv"]

missing = []
for name in EXPECTED:
    time.sleep(0.4)  # only here so that the demo is easy to follow
    found = (INPUT / name).exists()
    print(f"{name}: {'found' if found else 'MISSING'}")
    if not found:
        missing.append(name)

if missing:
    # Any exit code other than 0 marks the step as failed.
    sys.exit(f"Add {', '.join(missing)} to samples/input, then start again from this step.")
print("All files are ready.")

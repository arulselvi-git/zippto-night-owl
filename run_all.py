"""Run the whole project in order. Stops at the first failing step."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [["src/download_data.py"], ["src/inspect_data.py"], ["src/clean_data.py"],
         ["src/analysis.py"], ["src/validation.py"], ["src/report.py"],
         ["-m", "pytest", "-q"]]

for step in STEPS:
    print(f"\n===== {' '.join(step)} =====", flush=True)
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)

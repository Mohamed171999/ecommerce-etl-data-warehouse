"""Run every step in order and stop at the first one that fails.

python pipeline.py
"""

import subprocess
import sys

STEPS = [
    ("extract.run", "shop"),
    ("extract.run", "shipping"),
    ("webhook.worker",),
    ("warehouse.build",),
    ("report.build_report",),
]

for step in STEPS:
    print(f"\n=== {' '.join(step)}", flush=True)
    if subprocess.run([sys.executable, "-m", *step]).returncode != 0:
        raise SystemExit(f"Stopped at: {' '.join(step)}")

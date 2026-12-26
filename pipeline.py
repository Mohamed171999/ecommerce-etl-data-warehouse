"""Run every step in order and stop at the first one that fails.

python pipeline.py
"""

import subprocess
import sys

STEPS = [
    ("extract.run", "shop"),
    ("extract.run", "shipping"),
    ("extract.run", "web"),
    ("extract.run", "funnel"),
    ("extract.run", "items"),
    ("extract.run", "ads"),
    ("extract.erp",),
    ("webhook.worker",),
    ("warehouse.build",),
    ("warehouse.export",),
    ("report.build_report",),
]

for step in STEPS:
    print(f"\n=== {' '.join(step)}", flush=True)
    if subprocess.run([sys.executable, "-m", *step]).returncode != 0:
        raise SystemExit(f"Stopped at: {' '.join(step)}")

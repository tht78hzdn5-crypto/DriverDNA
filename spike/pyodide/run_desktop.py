"""Desktop reference run for the Pyodide spike (issue #107).

Usage from repo root: .venv/bin/python spike/pyodide/run_desktop.py
Prints laps/corners/checksum and wall time; the checksum must match
EXPECTED in index.html and expected.json.
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

import payload  # noqa: E402

start = time.perf_counter()
result = payload.run(str(ROOT / "tests" / "fixtures"))
result["run_s"] = round(time.perf_counter() - start, 3)
print(json.dumps(result, indent=1))

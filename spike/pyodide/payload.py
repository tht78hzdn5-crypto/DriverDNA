"""Shared spike payload: identical code on desktop CPython and Pyodide.

Runs one real analysis path over the committed fixture laps:
parse -> segment -> corner metrics -> detectors, for every fixture.
Returns a canonical summary plus a SHA-256 checksum over rounded
numbers, so phone results compare byte-for-byte against desktop.

Spike code (issue #107). Not shipped in the package.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path


def _canon(value):
    if is_dataclass(value):
        return _canon(asdict(value))
    if isinstance(value, dict):
        return {str(k): _canon(value[k]) for k in sorted(value, key=str)}
    if isinstance(value, (list, tuple)):
        return [_canon(v) for v in value]
    if isinstance(value, float):
        return round(value, 9)
    if hasattr(value, "item"):  # numpy scalar
        return _canon(value.item())
    return value


def run(fixtures_dir: str) -> dict:
    from driverdna.config import DriverDNAConfig
    from driverdna.corners.segmenter import segment_lap
    from driverdna.ingest.parser import parse_lap
    from driverdna.metrics.detectors import run_detectors
    from driverdna.metrics.technique import compute_corner_metrics

    config = DriverDNAConfig()
    laps = []
    for path in sorted(Path(fixtures_dir).glob("Garage_61_*.csv")):
        lap = parse_lap(path)
        spans = segment_lap(lap, config)
        corners = []
        for span in spans:
            metrics = compute_corner_metrics(lap, span, config)
            detectors = run_detectors(lap, span, metrics, config)
            corners.append(
                {"span": _canon(span), "metrics": _canon(metrics),
                 "detectors": _canon(detectors)}
            )
        laps.append({"file": path.name, "corners": corners})
    blob = json.dumps(_canon(laps), sort_keys=True).encode()
    return {
        "laps": len(laps),
        "corners": sum(len(lap["corners"]) for lap in laps),
        "checksum": hashlib.sha256(blob).hexdigest(),
    }

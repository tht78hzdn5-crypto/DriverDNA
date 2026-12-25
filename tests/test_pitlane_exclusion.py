"""Issue #103 / BUG-061: trace-proven pit laps are excluded from analysis.

Owner-supplied evidence 2026-12-24 (Okayama, Mercedes-AMG GT4): an in-lap
with a stop carries PositionType 1 (pit lane) from LapDistPct 0.881, 2
(pit stop) from 0.977, and 0 stationary in the box; an out-lap carries
type 1 from 0.00003 to 0.0515. PositionType 1/2 (and stationary 0) in the
trace reliably mark pit involvement. The API boolean `pitlane` remains
undefined, so skip-before-fetch behavior is unchanged (A66).
"""

from pathlib import Path

import numpy as np
import pytest

from driverdna.config import DriverDNAConfig
from driverdna.db import Database
from driverdna.ingest.contract import EXPECTED_HEADER
from driverdna.ingest.parser import FlagCode, QualityFlag, parse_lap
from driverdna.report.payload import build_cohort_payload
from synth import run_synthetic_lap, track_lap

COHORT = {"driver": "owner", "car": "TestCar", "track": "SynthRing"}


@pytest.fixture()
def db():
    with Database.open(":memory:") as database:
        yield database


def pit_lap(src: str, *, pitlane=0, pitstop=0, stationary=0):
    lap = track_lap(src=src)
    lap.quality_flags.append(
        QualityFlag(
            FlagCode.PIT_LANE_SAMPLES,
            {
                "pitlane_samples": pitlane,
                "pitstop_samples": pitstop,
                "stationary_samples": stationary,
                "first_lap_dist_pct": 0.88,
                "last_lap_dist_pct": 0.99,
            },
        )
    )
    return lap


def n_observations(db) -> int:
    return db.conn.execute(
        "SELECT COUNT(*) n FROM corner_observations"
    ).fetchone()["n"]


def n_laps(db) -> int:
    return db.conn.execute("SELECT COUNT(*) n FROM laps").fetchone()["n"]


# --- Parser: stationary type 0 -------------------------------------------


def write_csv(path: Path, mutate=None, n: int = 120) -> Path:
    ldp = [f"{v:.6f}" for v in np.linspace(0.001, 0.999, n - 1)] + ["0.0005"]
    cols: dict[str, list[str]] = {
        "Speed": ["30.0"] * n,
        "LapDistPct": ldp,
        "Lat": ["36.58"] * n,
        "Lon": ["-121.75"] * n,
        "Brake": ["0"] * n,
        "Throttle": ["0.5"] * n,
        "RPM": ["4000"] * n,
        "SteeringWheelAngle": ["0.1"] * n,
        "Gear": ["3"] * n,
        "Clutch": ["1"] * n,
        "ABSActive": ["false"] * n,
        "DRSActive": ["false"] * n,
        "LatAccel": ["0"] * n,
        "LongAccel": ["0"] * n,
        "VertAccel": ["9.8"] * n,
        "Yaw": ["0"] * n,
        "YawRate": ["0"] * n,
        "PositionType": ["3"] * n,
    }
    if mutate:
        mutate(cols)
    header = [c for c in EXPECTED_HEADER if c in cols]
    lines = [",".join(header)]
    for i in range(n):
        lines.append(",".join(cols[c][i] for c in header))
    path.write_text("\n".join(lines) + "\n")
    return path


def test_stationary_type0_flagged_as_pit_evidence(tmp_path):
    # The stop lap's box time: PositionType 0 at speed 0. That is pit
    # involvement even if the 1/2 samples were somehow absent.
    def mutate(cols):
        cols["PositionType"] = ["3"] * 100 + ["0"] * 20
        cols["Speed"] = ["30.0"] * 100 + ["0.0"] * 20

    lap = parse_lap(write_csv(tmp_path / "Garage_61_BOX.csv", mutate=mutate))
    flag = lap.flag(FlagCode.PIT_LANE_SAMPLES)
    assert flag is not None
    assert flag.detail["stationary_samples"] == 20
    assert flag.detail["pitlane_samples"] == 0


def test_moving_type0_is_not_pit_evidence(tmp_path):
    # Malformed/missing PositionType parses to 0; a moving car with type 0
    # must not be read as sitting in the box.
    def mutate(cols):
        cols["PositionType"] = ["0"] * 120

    lap = parse_lap(write_csv(tmp_path / "Garage_61_NOTYPE.csv", mutate=mutate))
    assert lap.flag(FlagCode.PIT_LANE_SAMPLES) is None


# --- Pipeline exclusion ----------------------------------------------------


@pytest.mark.parametrize(
    "kwargs",
    [
        {"pitlane": 410},  # out-lap
        {"pitlane": 1616, "pitstop": 17061, "stationary": 5791},  # in-lap + stop
        {"stationary": 5791},  # box time only
    ],
)
def test_pit_lap_stored_but_never_measured(db, kwargs):
    result = run_synthetic_lap(db, pit_lap("pit.csv", **kwargs))
    assert result.status == "imported"
    assert result.excluded_pitlane is True
    assert n_laps(db) == 1  # stored and countable, never vanished
    assert n_observations(db) == 0  # no cohort/map/tendency/scoring input
    assert db.load_corner_map(car=COHORT["car"], track=COHORT["track"]) is None


def test_clean_lap_measured_normally(db):
    result = run_synthetic_lap(db, track_lap(src="clean.csv"))
    assert result.excluded_pitlane is False
    assert n_observations(db) > 0
    assert db.load_corner_map(car=COHORT["car"], track=COHORT["track"]) is not None


def test_pit_lap_does_not_found_or_pollute_existing_map(db):
    run_synthetic_lap(db, track_lap(src="clean1.csv"))
    before = n_observations(db)
    result = run_synthetic_lap(db, pit_lap("pit.csv", pitlane=410))
    assert result.excluded_pitlane is True
    assert n_observations(db) == before
    assert n_laps(db) == 2


def test_exclusion_can_be_turned_off_in_config(db):
    config = DriverDNAConfig()
    config.sync.exclude_pitlane_trace_laps = False
    result = run_synthetic_lap(
        db, pit_lap("pit.csv", pitlane=410), config=config
    )
    assert result.excluded_pitlane is False
    assert n_observations(db) > 0


def test_config_defaults(db):
    config = DriverDNAConfig()
    # Trace-proven exclusion defaults on; the undefined API boolean's
    # skip-before-fetch stays off until a sync settles its semantics.
    assert config.sync.exclude_pitlane_trace_laps is True
    assert config.sync.skip_pitlane_laps is False


# --- Report counts ---------------------------------------------------------


def test_cohort_payload_counts_and_excludes_pit_laps(db):
    run_synthetic_lap(db, track_lap(src="clean1.csv"))
    run_synthetic_lap(db, pit_lap("pit.csv", pitlane=1616, pitstop=17061))
    payload = build_cohort_payload(db, config=DriverDNAConfig(), **COHORT)
    cohort = payload["cohort"]
    assert cohort["n_laps"] == 2
    assert cohort["n_pitlane_laps"] == 1
    assert cohort["lap_pitlane"] == [False, True]
    # The pit lap's duration never sets the best lap or carries a delta.
    assert cohort["lap_delta_s"][1] is None
    assert cohort["lap_delta_s"][0] == 0.0

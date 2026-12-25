"""BUG-013b / issue #98: detect a corner map founded by a reference lap.

A34 prevents new reference-founded maps and `rebuild-map` recovers from one,
but nothing detected a cohort founded before A34. `check_cohort_map` is the
detection: a read-only dry-run rebuild. It recomputes each corner's centroid
and canonical windows from SELF observations only — the exact inputs
`rebuild-map` would use — and diffs them against the frozen map. A stored
map that self laps cannot reproduce is `suspect`; too few self observations
to judge is `insufficient`, never a guess.
"""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from driverdna.cli import app
from driverdna.config import DriverDNAConfig
from driverdna.db import Database
from driverdna.pipeline import check_all_cohort_maps, check_cohort_map
from synth import CORNER_WINDOWS, TRACK_LON, track_lap
from synth import run_synthetic_lap as _run

CONFIG = DriverDNAConfig()
# ~27 m east: inside the 75 m match radius, so self laps still match corners
# founded on this line — the pre-A34 shape.
OFFSET_LON = TRACK_LON + 0.0003
OFFSET_WINDOWS = [(s + 30, e + 30) for s, e in CORNER_WINDOWS]


@pytest.fixture()
def db():
    with Database.open(":memory:") as database:
        yield database


def _reference_founded(db, *, n_self: int = 3) -> None:
    """Simulate a pre-A34 cohort: the map was founded on the reference line,
    those founding laps are role='reference' today, and the driver's own
    laps (normal line) matched the stranger-built geometry."""
    for i in range(2):
        _run(
            db,
            track_lap(windows=OFFSET_WINDOWS, lon=OFFSET_LON, src=f"found{i}.csv"),
            config=CONFIG,
        )
    with db.conn:
        db.conn.execute("UPDATE laps SET role='reference', driver='faster-driver'")
    for i in range(n_self):
        _run(db, track_lap(src=f"self{i}.csv"), config=CONFIG)


def _dump(db) -> dict[str, list[tuple]]:
    tables = [
        r["name"]
        for r in db.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
    ]
    return {
        t: [tuple(r) for r in db.conn.execute(f"SELECT * FROM {t} ORDER BY rowid")]
        for t in tables
    }


def test_reference_founded_map_is_flagged_suspect(db):
    _reference_founded(db)
    result = check_cohort_map(db, car="TestCar", track="SynthRing", config=CONFIG)
    assert result is not None
    assert result.verdict == "suspect"
    assert result.corners
    for corner in result.corners:
        assert corner.verdict == "suspect"
        assert corner.n_self_observations == 3
        assert corner.n_reference_observations == 2
        assert corner.centroid_shift_m is not None
        assert corner.centroid_shift_m > CONFIG.identity.map_check_centroid_tolerance_m
        assert corner.reasons


def test_self_founded_map_passes_ok(db):
    for i in range(3):
        _run(db, track_lap(src=f"self{i}.csv"), config=CONFIG)
    _run(
        db,
        track_lap(windows=OFFSET_WINDOWS, lon=OFFSET_LON, src="ref.csv"),
        driver="faster-driver",
        role="reference",
        config=CONFIG,
    )
    result = check_cohort_map(db, car="TestCar", track="SynthRing", config=CONFIG)
    assert result is not None
    assert result.verdict == "ok"
    assert all(c.verdict == "ok" for c in result.corners)


def test_too_few_self_laps_is_insufficient_not_a_guess(db):
    _reference_founded(db, n_self=1)
    result = check_cohort_map(db, car="TestCar", track="SynthRing", config=CONFIG)
    assert result is not None
    assert result.verdict == "insufficient"
    assert all(c.verdict == "insufficient" for c in result.corners)


def test_corner_seen_only_by_reference_laps_is_suspect(db):
    # A corner admitted pre-A34 on reference evidence alone: self laps never
    # produced an observation there, reference laps did. No tolerance debate —
    # self geometry cannot reproduce a corner the driver has never driven.
    _run(db, track_lap(src="base.csv"), config=CONFIG)
    extra = CORNER_WINDOWS + [(2200, 2350)]
    for i in range(3):
        _run(
            db,
            track_lap(windows=extra, src=f"extra{i}.csv"),
            config=CONFIG,
        )
    with db.conn:
        db.conn.execute(
            "UPDATE laps SET role='reference', driver='faster-driver' "
            "WHERE source_file LIKE 'extra%'"
        )
    result = check_cohort_map(db, car="TestCar", track="SynthRing", config=CONFIG)
    assert result is not None
    assert result.verdict == "suspect"
    by_id = {c.corner_id: c for c in result.corners}
    assert by_id["C04"].verdict == "suspect"
    assert by_id["C04"].n_self_observations == 0
    assert by_id["C04"].n_reference_observations == 3


def test_check_writes_nothing(db):
    _reference_founded(db)
    before = _dump(db)
    check_cohort_map(db, car="TestCar", track="SynthRing", config=CONFIG)
    check_all_cohort_maps(db, config=CONFIG)
    assert _dump(db) == before


def test_check_all_scans_every_cohort_of_the_owner(db):
    _reference_founded(db)
    for i in range(3):
        _run(db, track_lap(src=f"other{i}.csv"), track="OtherRing", config=CONFIG)
    results = check_all_cohort_maps(db, config=CONFIG)
    assert [(r.car, r.track, r.verdict) for r in results] == [
        ("TestCar", "OtherRing", "ok"),
        ("TestCar", "SynthRing", "suspect"),
    ]


def test_no_map_returns_none(db):
    assert check_cohort_map(db, car="Nope", track="Nowhere", config=CONFIG) is None


def test_rebuild_map_dry_run_cli_reports_suspect_and_writes_nothing(tmp_path):
    db_path = tmp_path / "store.db"
    with Database.open(str(db_path)) as database:
        _reference_founded(database)
        before = _dump(database)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "rebuild-map", "--dry-run",
            "--car", "TestCar", "--track", "SynthRing",
            "--db", str(db_path),
        ],
    )
    assert result.exit_code == 1, result.output
    assert "SUSPECT" in result.output
    assert "TestCar @ SynthRing" in result.output
    with Database.open(str(db_path)) as database:
        assert _dump(database) == before


def test_rebuild_map_dry_run_cli_scans_all_cohorts(tmp_path):
    db_path = tmp_path / "store.db"
    with Database.open(str(db_path)) as database:
        for i in range(3):
            _run(database, track_lap(src=f"self{i}.csv"), config=CONFIG)
    runner = CliRunner()
    result = runner.invoke(
        app, ["rebuild-map", "--dry-run", "--db", str(db_path)]
    )
    assert result.exit_code == 0, result.output
    assert "OK" in result.output

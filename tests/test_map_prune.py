"""Issue #135: prune/consolidation for inflated corner maps (BUG-057 residue).

A71 stops new duplicate identities; existing maps keep theirs. Prune is the
audited recovery: a read-only plan (duplicates within admission separation
merge into a survivor, no-evidence flat-out kinks drop), then an explicit
apply that re-links observations, refreezes survivor geometry, re-measures
phase times, and invalidates beliefs/tendencies. Dry-run writes nothing;
apply is idempotent; a suspect (A67) map refuses without an explicit force.
"""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from driverdna.cli import app
from driverdna.config import DriverDNAConfig
from driverdna.db import Database
from driverdna.pipeline import (
    SuspectMapRefused,
    plan_map_prune,
    prune_cohort_map,
)
from synth import track_lap
from synth import run_synthetic_lap as _run

CONFIG = DriverDNAConfig()
CAR, TRACK = "TestCar", "SynthRing"


@pytest.fixture()
def db():
    with Database.open(":memory:") as database:
        yield database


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


def _corner_ids(db) -> list[str]:
    loaded = db.load_corner_map(car=CAR, track=TRACK)
    assert loaded is not None
    return [c.corner_id for c in loaded[1].corners]


def _inflate(db) -> dict[str, int]:
    """Three clean corners, then pre-A71 damage by hand: a duplicate identity
    ~100 m from C01 holding one of its observations, and a flat-out kink
    identity whose observations sit on a straight (no brake, no speed range).
    Returns corner_pk by corner_id."""
    for i in range(3):
        _run(db, track_lap(src=f"self{i}.csv"), config=CONFIG)
    loaded = db.load_corner_map(car=CAR, track=TRACK)
    assert loaded is not None
    map_pk, corner_map = loaded
    assert [c.corner_id for c in corner_map.corners] == ["C01", "C02", "C03"]
    c01 = corner_map.corners[0]
    pks = {c.corner_id: db.corner_pk(map_pk, c.corner_id) for c in corner_map.corners}
    with db.conn:
        # Duplicate of C01, ~100 m north: inside 150 m separation, outside
        # the 75 m match radius — the alternate-segmentation shape.
        dup_pk = db.conn.execute(
            "INSERT INTO corners (map_pk, corner_id, lat, lon, lap_dist,"
            " n_build_observations) VALUES (?, 'C04', ?, ?, ?, 1)"
            " RETURNING corner_pk",
            (map_pk, c01.lat + 0.0009, c01.lon, c01.lap_dist + 0.01),
        ).fetchone()[0]
        obs = db.conn.execute(
            "SELECT obs_pk FROM corner_observations WHERE corner_pk=?"
            " ORDER BY obs_pk LIMIT 1",
            (pks["C01"],),
        ).fetchone()[0]
        db.conn.execute(
            "UPDATE corner_observations SET corner_pk=? WHERE obs_pk=?",
            (dup_pk, obs),
        )
        # Flat-out kink between C02 and C03: observations copied onto a
        # straight span of each lap (samples 2200-2350: speed 50, brake 0).
        kink_lat = 36.5 + 0.01 * (2275 / 3600)
        kink_pk = db.conn.execute(
            "INSERT INTO corners (map_pk, corner_id, lat, lon, lap_dist,"
            " n_build_observations) VALUES (?, 'C05', ?, ?, ?, 3)"
            " RETURNING corner_pk",
            (map_pk, kink_lat, c01.lon, 2275 / 3600),
        ).fetchone()[0]
        template = db.conn.execute(
            "SELECT landmarks, landmark_positions, config_fingerprint"
            " FROM corner_observations WHERE corner_pk=? ORDER BY obs_pk LIMIT 1",
            (pks["C02"],),
        ).fetchone()
        for lap_pk, in db.conn.execute(
            "SELECT lap_pk FROM laps WHERE role='self' ORDER BY lap_pk"
        ):
            db.conn.execute(
                "INSERT INTO corner_observations (lap_pk, corner_pk,"
                " span_start, span_end, landmarks, landmark_positions,"
                " apex_lat, apex_lon, apex_lap_dist, min_speed_ms,"
                " config_fingerprint) VALUES (?, ?, 2200, 2350, ?, ?, ?, ?,"
                " ?, 50.0, ?)",
                (
                    lap_pk, kink_pk, template[0], template[1], kink_lat,
                    c01.lon, 2275 / 3600, template[2],
                ),
            )
    pks["C04"], pks["C05"] = int(dup_pk), int(kink_pk)
    return pks


def test_plan_reports_merge_and_drop_and_writes_nothing(db):
    _inflate(db)
    before = _dump(db)
    plan = plan_map_prune(db, car=CAR, track=TRACK, config=CONFIG)
    assert plan is not None
    assert plan.corners_before == 5
    assert plan.corners_after == 3
    merges = {(m.survivor_id, m.merged_id) for m in plan.merges}
    assert merges == {("C01", "C04")}
    assert plan.merges[0].observations_reassigned == 1
    assert [d.corner_id for d in plan.drops] == ["C05"]
    assert plan.drops[0].observations_deleted == 3
    assert _dump(db) == before


def test_apply_prunes_relinks_and_is_idempotent(db):
    pks = _inflate(db)
    n_obs_before = db.conn.execute(
        "SELECT COUNT(*) FROM corner_observations"
    ).fetchone()[0]
    result = prune_cohort_map(
        db, driver="owner", car=CAR, track=TRACK, config=CONFIG,
        force_suspect=True,
    )
    assert result.applied
    assert _corner_ids(db) == ["C01", "C02", "C03"]
    # Duplicate's observation re-linked to survivor; kink's three deleted.
    assert db.corner_observation_role_counts(pks["C01"]) == (3, 0)
    n_obs_after = db.conn.execute(
        "SELECT COUNT(*) FROM corner_observations"
    ).fetchone()[0]
    assert n_obs_after == n_obs_before - 3
    # Second run: nothing left to prune.
    again = prune_cohort_map(
        db, driver="owner", car=CAR, track=TRACK, config=CONFIG,
        force_suspect=True,
    )
    assert again.plan.merges == [] and again.plan.drops == []
    assert _corner_ids(db) == ["C01", "C02", "C03"]


def test_apply_invalidates_beliefs_and_tendencies(db):
    _inflate(db)
    with db.conn:
        db.conn.execute(
            "INSERT INTO driver_beliefs (owner_user_pk, driver, fundamental,"
            " signal_status, score, confidence, evidence_count, trend,"
            " scoring_model_version, taxonomy_version)"
            " VALUES (?, 'owner', 'braking', 'measured', 50.0, 1.0, 3,"
            " 'stable', 'dm-v3', 'v1')",
            (db.user_pk,),
        )
    result = prune_cohort_map(
        db, driver="owner", car=CAR, track=TRACK, config=CONFIG,
        force_suspect=True,
    )
    assert result.beliefs_invalidated == 1
    assert db.conn.execute(
        "SELECT COUNT(*) FROM driver_beliefs WHERE owner_user_pk=?",
        (db.user_pk,),
    ).fetchone()[0] == 0


def test_reference_observations_stay_reference(db):
    _inflate(db)
    _run(
        db, track_lap(src="ref.csv"), driver="faster-driver",
        role="reference", config=CONFIG,
    )
    prune_cohort_map(
        db, driver="owner", car=CAR, track=TRACK, config=CONFIG,
        force_suspect=True,
    )
    loaded = db.load_corner_map(car=CAR, track=TRACK)
    assert loaded is not None
    map_pk, corner_map = loaded
    for corner in corner_map.corners:
        n_self, n_ref = db.corner_observation_role_counts(
            db.corner_pk(map_pk, corner.corner_id)
        )
        assert n_self == 3
        assert n_ref == 1


def test_suspect_map_refuses_without_force(db):
    _inflate(db)
    # Move C02's frozen centroid far from its self apexes: A67 suspect.
    loaded = db.load_corner_map(car=CAR, track=TRACK)
    assert loaded is not None
    map_pk, _ = loaded
    with db.conn:
        db.conn.execute(
            "UPDATE corners SET lat = lat + 0.01 WHERE corner_pk=?",
            (db.corner_pk(map_pk, "C02"),),
        )
    before = _dump(db)
    with pytest.raises(SuspectMapRefused):
        prune_cohort_map(
            db, driver="owner", car=CAR, track=TRACK, config=CONFIG,
        )
    assert _dump(db) == before


def test_clean_map_plan_is_empty(db):
    for i in range(3):
        _run(db, track_lap(src=f"self{i}.csv"), config=CONFIG)
    plan = plan_map_prune(db, car=CAR, track=TRACK, config=CONFIG)
    assert plan is not None
    assert plan.merges == [] and plan.drops == []
    assert plan.corners_before == plan.corners_after == 3


def test_no_map_returns_none(db):
    assert plan_map_prune(db, car=CAR, track=TRACK, config=CONFIG) is None


def test_tenancy_isolation(tmp_path):
    path = tmp_path / "shared.db"
    with Database.open(path) as db:
        _inflate(db)
    with Database.open(path, user_pk=2) as other:
        assert plan_map_prune(
            other, car=CAR, track=TRACK, config=CONFIG
        ) is None
    with Database.open(path) as db:
        assert _corner_ids(db) == ["C01", "C02", "C03", "C04", "C05"]


def test_cli_dry_run_and_apply(tmp_path):
    path = tmp_path / "cli.db"
    with Database.open(path) as db:
        _inflate(db)
    runner = CliRunner()
    dry = runner.invoke(
        app,
        ["prune-map", "--car", CAR, "--track", TRACK, "--db", str(path),
         "--dry-run"],
    )
    assert dry.exit_code == 0, dry.output
    assert "C04" in dry.output and "C05" in dry.output
    assert "backup" in dry.output.lower()
    with Database.open(path) as db:
        assert _corner_ids(db) == ["C01", "C02", "C03", "C04", "C05"]
    applied = runner.invoke(
        app,
        ["prune-map", "--car", CAR, "--track", TRACK, "--db", str(path),
         "--apply", "--force-suspect"],
    )
    assert applied.exit_code == 0, applied.output
    with Database.open(path) as db:
        assert _corner_ids(db) == ["C01", "C02", "C03"]

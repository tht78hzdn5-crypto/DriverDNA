"""Ingest pipeline: file -> parse -> segment -> identify -> measure -> store (M2).

One lap in, everything derived from it persisted, every map/class change
surfaced in the result — the single orchestration path used by
`driverdna import` and the tests. First data for a (car, track) cohort
builds and freezes the corner map; every later lap is matched against it.
Corner classes are re-derived after each import from self-lap medians with
hysteresis; changes are returned as events, never applied silently.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from driverdna.attribution.engine import PhaseWindows, derive_windows
from driverdna.attribution.engine import phase_times as compute_phase_times
from driverdna.config import DriverDNAConfig, config_fingerprint
from driverdna.corners.classify import (
    CornerClass,
    classify_with_hysteresis,
)
from driverdna.corners.identity import _gps_ok, _meters, build_corner_map
from driverdna.corners.segmenter import segment_lap
from driverdna.db import Database, _content_hash, _lap_blob, landmark_positions
from driverdna.incidents import scan_incidents
from driverdna.ingest.parser import FlagCode, ParseError, TelemetryLap, parse_lap
from driverdna.metrics.detectors import run_detectors
from driverdna.metrics.technique import compute_corner_metrics


def phase_windows_from_stored(stored: dict) -> PhaseWindows:
    return PhaseWindows(
        entry_start=stored["entry_start"],
        turn_in=stored["turn_in"],
        apex=stored["apex"],
        exit_end=stored["exit_end"],
    )


@dataclass
class ImportResult:
    lap_pk: int
    status: str  # "imported" | "exists" | "duplicate"
    assigned: list[str | None] = field(default_factory=list)
    admitted: list[str] = field(default_factory=list)  # corners added to the map
    class_changes: list[tuple[str, str, str]] = field(default_factory=list)
    # ^ (corner_id, old_class, new_class) — surfaced, never silent
    excluded_pitlane: bool = False
    # ^ trace proved pit involvement (A66): lap stored and countable, but
    # never segmented/measured, so it cannot found or pollute a corner
    # map, cohort statistic, tendency, or score.

    @property
    def was_new(self) -> bool:
        return self.status == "imported"


def import_lap_file(
    db: Database,
    path: Path,
    *,
    driver: str,
    car: str,
    track: str,
    role: str = "self",
    session_key: str | None = None,
    imported_at: str | None = None,
    lap_date: str | None = None,
    config: DriverDNAConfig,
    canonical_config: DriverDNAConfig | None = None,
) -> ImportResult:
    """`lap_date` (optional) mirrors what `sync` writes from the API's
    startTime — set it (via `driverdna import --date`, or a manifest
    entry's `date`) to make manually-imported laps eligible for M6 trend,
    the same as synced ones."""
    lap = parse_lap(path)
    return import_parsed_lap(
        db, lap, driver=driver, car=car, track=track, role=role,
        session_key=session_key, imported_at=imported_at, lap_date=lap_date,
        config=config, canonical_config=canonical_config,
    )


def import_parsed_lap(
    db: Database,
    lap: TelemetryLap,
    *,
    driver: str,
    car: str,
    track: str,
    role: str = "self",
    session_key: str | None = None,
    run_index: int | None = None,
    imported_at: str | None = None,
    lap_date: str | None = None,
    config: DriverDNAConfig,
    canonical_config: DriverDNAConfig | None = None,
) -> ImportResult:
    """Store + measure an already-parsed lap.

    `import_lap_file` (file path -> `parse_lap` -> here) is the manual-import
    entry point; `sync` (M0b+) calls this directly with a lap parsed from an
    in-memory API CSV fetch (`parse_lap_text`), plus real session/run/date
    metadata the API supplies that a bare CSV file cannot.

    Raises `ReferenceCannotFoundMap`, before writing anything, when a reference
    lap would be the first lap in its cohort (SPEC.md A34): the first lap
    *builds* the corner map, and a map built from someone else's line becomes
    the coordinate system every one of the driver's own measurements is then
    taken in.

    A lap whose trace proves pit involvement (`pit_lane_samples`, A66) is
    stored and countable but excluded from every analysis input when
    `config.sync.exclude_pitlane_trace_laps` is on (the default): no
    segmentation, no corner-map founding or admission, no observations,
    no incident scan. It is the one lap shape that is not the single
    full lap the engine assumes, in-lap and out-lap alike.
    """
    # A53/A68: reference laps are measured under the canonical
    # (instance) config, never the importing user's overrides, so the
    # same reference lap means the same thing in every cockpit. Self
    # laps use the caller's effective config. CLI callers pass one
    # config for both, which is the pre-A68 behaviour exactly.
    if role != "self" and canonical_config is not None:
        config = canonical_config
    pit_excluded = (
        config.sync.exclude_pitlane_trace_laps
        and lap.has_flag(FlagCode.PIT_LANE_SAMPLES)
    )
    if (
        role != "self"
        and not pit_excluded
        and db.load_corner_map(car=car, track=track) is None
    ):
        raise ReferenceCannotFoundMap(car, track)

    lap_pk, status = db.import_lap(
        lap, driver=driver, car=car, track=track, role=role,
        session_key=session_key, run_index=run_index, imported_at=imported_at,
        lap_date=lap_date,
    )
    if status != "imported":
        return ImportResult(lap_pk=lap_pk, status=status)
    if pit_excluded:
        return ImportResult(
            lap_pk=lap_pk, status="imported", excluded_pitlane=True
        )

    spans = segment_lap(lap, config)
    loaded = db.load_corner_map(car=car, track=track)
    if loaded is None:
        corner_map = build_corner_map([(lap, spans)], config.identity)
        import json
        step = max(1, len(lap.lat) // 800)
        outline = {
            "lap_id": lap.lap_id,
            "lat": [round(float(v), 6) for v in lap.lat[::step]],
            "lon": [round(float(v), 6) for v in lap.lon[::step]],
            "lap_dist": [round(float(v), 5) for v in lap.lap_dist[::step]],
        }
        map_pk = db.store_corner_map(
            corner_map, car=car, track=track, built_from_n_laps=1, track_outline_json=json.dumps(outline)
        )
        # Freeze canonical phase windows alongside the map (F1): every later
        # lap is measured over these identical spans, never its own landmarks.
        for span, corner_id in zip(
            spans, corner_map.match_lap(lap, spans, config.identity), strict=True
        ):
            if corner_id is None:
                continue
            windows = derive_windows([landmark_positions(lap, span.landmarks)])
            if windows is not None:
                db.store_corner_windows(
                    db.corner_pk(map_pk, corner_id),
                    entry_start=windows.entry_start, turn_in=windows.turn_in,
                    apex=windows.apex, exit_end=windows.exit_end,
                )
    else:
        map_pk, corner_map = loaded

    stored_windows = db.load_corner_windows(map_pk)
    assigned = corner_map.match_lap(lap, spans, config.identity)
    for span, corner_id in zip(spans, assigned, strict=True):
        metrics = compute_corner_metrics(lap, span, config)
        results = run_detectors(lap, span, metrics, config)
        obs_pk = db.store_observation(
            lap=lap,
            lap_pk=lap_pk,
            span=span,
            corner_pk=db.corner_pk(map_pk, corner_id) if corner_id else None,
            metrics=metrics,
            detector_results=results,
            config_fingerprint=config_fingerprint(config),
        )
        if corner_id and corner_id in stored_windows:
            times = compute_phase_times(
                lap.lap_dist, lap.elapsed_s,
                phase_windows_from_stored(stored_windows[corner_id]),
            )
            if times:
                db.store_phase_times(obs_pk, times)

    admitted = db.admit_pending_candidates(car=car, track=track, cfg=config.identity)
    for corner_id in admitted:
        _freeze_windows_for_admitted(db, map_pk, corner_id)
    class_changes = _reclassify(db, driver=driver, car=car, track=track, config=config)

    # Incident scan (deterministic): self laps only — reference laps are never
    # scanned into self incident records. Corner positions (post-admission)
    # label an incident's location; detection itself needs only the trace.
    if role == "self":
        incidents = scan_incidents(
            lap,
            corner_positions=db.corner_positions(car=car, track=track),
            config=config.incidents,
        )
        if incidents:
            db.store_incidents(lap_pk, incidents)
    return ImportResult(
        lap_pk=lap_pk,
        status="imported",
        assigned=assigned,
        admitted=admitted,
        class_changes=class_changes,
    )


def _freeze_windows_for_admitted(db: Database, map_pk: int, corner_id: str) -> None:
    """An admitted corner gets its windows from its candidate observations'
    median landmark positions, then backfilled phase times from whatever raw
    blobs are still within retention (missing blobs are skipped — landmark
    positions are compact, but time interpolation needs the raw arrays)."""
    corner_pk = db.corner_pk(map_pk, corner_id)
    windows = derive_windows(db.observation_positions(corner_pk))
    if windows is None:
        return
    db.store_corner_windows(
        corner_pk, entry_start=windows.entry_start, turn_in=windows.turn_in,
        apex=windows.apex, exit_end=windows.exit_end,
    )
    rows = db.conn.execute(
        "SELECT obs_pk, lap_pk FROM corner_observations WHERE corner_pk=?",
        (corner_pk,),
    ).fetchall()
    for row in rows:
        arrays = db.load_lap_arrays(int(row["lap_pk"]))
        if arrays is None:
            continue
        times = compute_phase_times(arrays["lap_dist"], arrays["elapsed_s"], windows)
        if times:
            db.store_phase_times(int(row["obs_pk"]), times)


def _reclassify(
    db: Database, *, driver: str, car: str, track: str, config: DriverDNAConfig
) -> list[tuple[str, str, str]]:
    """Re-derive classes from self-lap medians, hysteresis-sticky.

    Classification is a self statistic: reference laps never move a class.
    """
    loaded = db.load_corner_map(car=car, track=track)
    if loaded is None:
        return []
    map_pk, corner_map = loaded
    changes: list[tuple[str, str, str]] = []
    for identity in corner_map.corners:
        history = db.self_metric_history(
            driver=driver, car=car, track=track,
            corner_id=identity.corner_id, metric="min_speed_kmh",
        )
        if not history:
            continue
        row = db.conn.execute(
            "SELECT corner_pk, class FROM corners WHERE map_pk=? AND corner_id=?",
            (map_pk, identity.corner_id),
        ).fetchone()
        previous = CornerClass(row["class"]) if row["class"] else None
        new_class, changed = classify_with_hysteresis(
            float(np.median(history)), previous, config.classification
        )
        if previous is None or changed:
            db.set_corner_class(int(row["corner_pk"]), new_class.value)
        if changed:
            changes.append((identity.corner_id, previous.value, new_class.value))
    return changes


# --- rebuild-map: in-place refreeze of a frozen cohort map (SPEC.md A22) ----


@dataclass
class CornerRebuild:
    corner_id: str
    centroid_shift_m: float | None  # meters the centroid moved; None if GPS-degraded
    window_changed: bool
    laps_remeasured: int
    laps_cleared: list[int] = field(default_factory=list)  # blob-evicted lap_pks


@dataclass
class RebuildResult:
    car: str
    track: str
    existed: bool  # False when there was no map for this cohort to rebuild
    corners: list[CornerRebuild] = field(default_factory=list)
    admitted: list[str] = field(default_factory=list)
    class_changes: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def total_cleared(self) -> int:
        return sum(len(c.laps_cleared) for c in self.corners)


class ReferenceCannotFoundMap(Exception):
    """Refusing to import: a reference lap would be the first lap in this
    cohort, so the corner map — every corner's centroid and every canonical
    phase window — would be built from someone else's racing line (SPEC.md
    A34).

    Raised BEFORE the lap row is written, so a rejected import leaves nothing
    behind. Import one of the driver's own laps in this car/track first; the
    reference lap then matches that map, which is what a gap is measured
    against.
    """

    def __init__(self, car: str, track: str) -> None:
        self.car = car
        self.track = track
        super().__init__(
            f"no self lap yet for {car} @ {track}: a reference lap cannot found "
            "the corner map. Import one of your own laps in this car/track first."
        )


class RawTracesUnavailable(Exception):
    """Refusing to rebuild: some laps' raw traces are missing here but were
    never evicted here, so they are still intact on the machine that imported
    them (SPEC.md A26).

    Raised BEFORE anything is modified. Rebuilding anyway would clear those
    laps' phase times — measurements another machine can still reproduce —
    and report the reason as retention eviction, which would be false.
    """

    def __init__(self, lap_pks: list[int]) -> None:
        self.lap_pks = lap_pks
        super().__init__(
            f"{len(lap_pks)} lap(s) have no raw trace on this machine and were "
            f"not evicted here: {lap_pks[:10]}"
            f"{', ...' if len(lap_pks) > 10 else ''}"
        )


def _windows_differ(old: dict, new: PhaseWindows) -> bool:
    def diff(a: float | None, b: float | None) -> bool:
        if a is None or b is None:
            return (a is None) != (b is None)  # None <-> value is a change
        return abs(a - b) > 1e-9

    return (
        diff(old.get("entry_start"), new.entry_start)
        or diff(old.get("turn_in"), new.turn_in)
        or diff(old.get("apex"), new.apex)
        or diff(old.get("exit_end"), new.exit_end)
    )


def rebuild_cohort_map(
    db: Database, *, driver: str, car: str, track: str, config: DriverDNAConfig,
    allow_missing_traces: bool = False,
) -> RebuildResult:
    """In-place refreeze of a cohort's frozen corner map (SPEC.md A22).

    Recomputes every existing corner's centroid + canonical windows from the
    cohort's FULL current observation set (not just the laps that originally
    froze the map), re-measures phase times for every observation whose raw
    blob still survives retention, and DELETEs + reports phase times for any
    whose blob was evicted (a lap that can't be honestly re-interpolated
    against the new windows is never left silently stale — philosophy #7).

    Raises `RawTracesUnavailable`, before modifying anything, when a lap's raw
    trace is missing here but was never evicted here — meaning it is intact on
    the machine that imported it (SPEC.md A26). Clearing such a lap's phase
    times would destroy a measurement that is still reproducible elsewhere,
    and blame retention for it. `allow_missing_traces=True` proceeds anyway,
    clearing them; the driver has then said explicitly that this machine is
    the one that matters.

    In-place, not versioned: `corner_pk` / `corner_id` never change, so every
    evidence ID that resolves through a corner stays valid; existing
    observations keep their corner assignment (the centroid is recomputed FROM
    those assignments, so the two stay consistent by construction — no
    re-matching). New geometry still enters through the existing admission
    path; classes are re-derived after, hysteresis-sticky, self-only.
    """
    loaded = db.load_corner_map(car=car, track=track)
    if loaded is None:
        return RebuildResult(car=car, track=track, existed=False)
    map_pk, corner_map = loaded
    old_windows = db.load_corner_windows(map_pk)

    # Pre-flight, before a single centroid or window moves: a partial rebuild
    # is worse than none, because the cohort would end up with some phase
    # times measured against new windows and some against retired ones.
    if not allow_missing_traces:
        observed = {
            lap_pk
            for identity in corner_map.corners
            for _obs_pk, lap_pk in db.observations_of_corner(
                db.corner_pk(map_pk, identity.corner_id)
            )
        }
        unavailable = db.unavailable_raw_laps(observed)
        if unavailable:
            raise RawTracesUnavailable(unavailable)

    corner_results: list[CornerRebuild] = []
    for identity in corner_map.corners:
        corner_pk = db.corner_pk(map_pk, identity.corner_id)

        # (a) centroid — median apex position of the corner's own observations.
        apexes = db.corner_apex_positions(corner_pk)
        shift_m: float | None = None
        if apexes:
            new_lat = float(np.nanmedian([a[0] for a in apexes]))
            new_lon = float(np.nanmedian([a[1] for a in apexes]))
            new_dist = float(np.median([a[2] for a in apexes]))
            if _gps_ok(identity.lat, identity.lon) and _gps_ok(new_lat, new_lon):
                shift_m = _meters(identity.lat, identity.lon, new_lat, new_lon)
            db.update_corner_centroid(
                corner_pk, lat=new_lat, lon=new_lon, lap_dist=new_dist
            )

        # (b) canonical windows — from every observation's landmark positions.
        window_changed = False
        new_windows = derive_windows(db.observation_positions(corner_pk))
        if new_windows is not None:
            window_changed = _windows_differ(
                old_windows.get(identity.corner_id, {}), new_windows
            )
            db.store_corner_windows(
                corner_pk, entry_start=new_windows.entry_start,
                turn_in=new_windows.turn_in, apex=new_windows.apex,
                exit_end=new_windows.exit_end,
            )

        # (c) re-measure phase times against the new window; a lap with no
        #     readable raw trace can't be honestly re-interpolated — clear it
        #     and report, never leave a number measured against a retired
        #     window. By here that means either an eviction (gone for good) or
        #     an explicit --allow-missing-traces; the pre-flight above has
        #     already refused the silently-destructive case.
        remeasured = 0
        cleared: list[int] = []
        if new_windows is not None:
            for obs_pk, lap_pk in db.observations_of_corner(corner_pk):
                arrays = db.load_lap_arrays(lap_pk)
                if arrays is None:
                    db.delete_phase_times(obs_pk)
                    cleared.append(lap_pk)
                    continue
                times = compute_phase_times(
                    arrays["lap_dist"], arrays["elapsed_s"], new_windows
                )
                if times:
                    db.store_phase_times(obs_pk, times)
                    remeasured += 1

        corner_results.append(CornerRebuild(
            corner_id=identity.corner_id, centroid_shift_m=shift_m,
            window_changed=window_changed, laps_remeasured=remeasured,
            laps_cleared=cleared,
        ))

    # Genuinely new geometry (unmatched candidates) enters through the same
    # audited admission path a normal import uses — never silently.
    admitted = db.admit_pending_candidates(car=car, track=track, cfg=config.identity)
    for corner_id in admitted:
        _freeze_windows_for_admitted(db, map_pk, corner_id)
    class_changes = _reclassify(db, driver=driver, car=car, track=track, config=config)

    return RebuildResult(
        car=car, track=track, existed=True, corners=corner_results,
        admitted=admitted, class_changes=class_changes,
    )


# --- map check: detect a reference-founded map (BUG-013b, issue #98) ------


@dataclass
class CornerMapCheck:
    corner_id: str
    verdict: str  # "ok" | "suspect" | "insufficient"
    n_self_observations: int
    n_reference_observations: int
    centroid_shift_m: float | None  # stored vs self-only median apex
    window_shift: float | None  # max circular window-position difference
    reasons: list[str] = field(default_factory=list)


@dataclass
class CohortMapCheck:
    car: str
    track: str
    verdict: str  # worst corner verdict: suspect > insufficient > ok
    corners: list[CornerMapCheck] = field(default_factory=list)


def _circular_diff(a: float, b: float) -> float:
    d = abs(a - b) % 1.0
    return min(d, 1.0 - d)


def check_cohort_map(
    db: Database, *, car: str, track: str, config: DriverDNAConfig
) -> CohortMapCheck | None:
    """Read-only detection of a reference-founded corner map (BUG-013b).

    Provenance was never recorded, so detection is a dry-run rebuild: each
    corner's centroid and canonical windows are recomputed from SELF
    observations only — the exact inputs `rebuild_cohort_map` would use —
    and diffed against the frozen map. A corner self laps cannot reproduce
    beyond the configured tolerances is `suspect` (founded or shifted by a
    reference lap before A34, or founded on an unrepresentative self lap;
    either way `rebuild-map` is the recovery). A corner with reference
    observations and no self observations is suspect outright. Too few self
    observations to judge is `insufficient`, never a guess.

    Writes nothing. Returns None when the cohort has no map.
    """
    loaded = db.load_corner_map(car=car, track=track)
    if loaded is None:
        return None
    map_pk, corner_map = loaded
    stored_windows = db.load_corner_windows(map_pk)
    cfg = config.identity
    corners: list[CornerMapCheck] = []
    for identity in corner_map.corners:
        corner_pk = db.corner_pk(map_pk, identity.corner_id)
        n_self, n_ref = db.corner_observation_role_counts(corner_pk)
        reasons: list[str] = []
        centroid_shift: float | None = None
        window_shift: float | None = None

        if n_self == 0 and n_ref > 0:
            verdict = "suspect"
            reasons.append(
                f"{n_ref} reference observation(s), no self observation: "
                "geometry the driver never produced"
            )
        elif n_self < cfg.map_check_min_self_observations:
            verdict = "insufficient"
            reasons.append(
                f"{n_self} self observation(s), below the "
                f"{cfg.map_check_min_self_observations} needed to judge"
            )
        else:
            verdict = "ok"
            apexes = db.corner_apex_positions(corner_pk)
            if apexes:
                new_lat = float(np.nanmedian([a[0] for a in apexes]))
                new_lon = float(np.nanmedian([a[1] for a in apexes]))
                if _gps_ok(identity.lat, identity.lon) and _gps_ok(
                    new_lat, new_lon
                ):
                    centroid_shift = _meters(
                        identity.lat, identity.lon, new_lat, new_lon
                    )
                    if centroid_shift > cfg.map_check_centroid_tolerance_m:
                        verdict = "suspect"
                        reasons.append(
                            f"centroid {centroid_shift:.1f} m from the median "
                            f"self apex (tolerance "
                            f"{cfg.map_check_centroid_tolerance_m:.1f} m)"
                        )
            new_windows = derive_windows(db.observation_positions(corner_pk))
            old = stored_windows.get(identity.corner_id, {})
            if new_windows is not None and old:
                diffs = []
                for key in ("entry_start", "turn_in", "apex", "exit_end"):
                    old_pos = old.get(key)
                    new_pos = getattr(new_windows, key)
                    if old_pos is not None and new_pos is not None:
                        diffs.append(_circular_diff(old_pos, new_pos))
                if diffs:
                    window_shift = max(diffs)
                    if window_shift > cfg.map_check_window_tolerance:
                        verdict = "suspect"
                        reasons.append(
                            f"phase window {window_shift:.4f} of a lap from "
                            f"the self-only recomputation (tolerance "
                            f"{cfg.map_check_window_tolerance:.4f})"
                        )
        corners.append(
            CornerMapCheck(
                corner_id=identity.corner_id,
                verdict=verdict,
                n_self_observations=n_self,
                n_reference_observations=n_ref,
                centroid_shift_m=centroid_shift,
                window_shift=window_shift,
                reasons=reasons,
            )
        )
    verdicts = {c.verdict for c in corners}
    cohort_verdict = (
        "suspect"
        if "suspect" in verdicts
        else "insufficient"
        if "insufficient" in verdicts or not corners
        else "ok"
    )
    return CohortMapCheck(
        car=car, track=track, verdict=cohort_verdict, corners=corners
    )


def check_all_cohort_maps(
    db: Database, *, config: DriverDNAConfig
) -> list[CohortMapCheck]:
    """`check_cohort_map` over every cohort the owner has a map for,
    sorted by (car, track). Read-only."""
    results = []
    for car, track in db.corner_map_cohorts():
        result = check_cohort_map(db, car=car, track=track, config=config)
        if result is not None:
            results.append(result)
    return results


@dataclass
class BackfillResult:
    """Outcome of `backfill_blobs`, all lap-pk / path lists deterministic."""
    restored: list[int] = field(default_factory=list)       # blobs written now
    unmatched_laps: list[int] = field(default_factory=list)  # still no blob, no CSV matched
    unmatched_csvs: list[str] = field(default_factory=list)  # CSV matched no needy lap
    unparseable: list[str] = field(default_factory=list)     # CSV that would not parse


def backfill_blobs(db: Database, csv_dir: Path | str) -> BackfillResult:
    """Restore missing raw lap blobs from their source CSVs, in place.

    The recovery path after a store move (`store-copy` carries lap rows but not
    blobs) or any local blob loss. Each `*.csv` under `csv_dir` is parsed and
    matched to a lap by that lap's own content fingerprint — the exact key the
    import dedup uses — so a CSV can only ever restore the lap it actually came
    from; a mismatched or foreign CSV matches nothing and is reported, never
    written to an unrelated lap.

    Never creates, deletes, or renumbers a lap row: it only writes
    `<lap_pk>.npz` for a lap that already exists and lacks its blob, so every
    evidence ID that cites a `lap_pk` stays valid. Idempotent — a lap that
    already has a readable trace is not in the worklist, so a re-run restores
    nothing and reports the now-satisfied CSVs as unmatched.
    """
    csv_dir = Path(csv_dir)
    by_hash: dict[str, int] = {}
    null_hash: list[int] = []
    for lap_pk, content_hash in db.laps_needing_raw():
        if content_hash is None:
            null_hash.append(lap_pk)
        else:
            by_hash[content_hash] = lap_pk

    result = BackfillResult(unmatched_laps=sorted(null_hash))
    for path in sorted(csv_dir.rglob("*.csv")):
        try:
            lap = parse_lap(path)
        except ParseError:
            result.unparseable.append(str(path))
            continue
        lap_pk = by_hash.pop(_content_hash(lap), None)
        if lap_pk is None:
            result.unmatched_csvs.append(str(path))
            continue
        db.blobs.put(lap_pk, _lap_blob(lap))
        result.restored.append(lap_pk)

    result.restored.sort()
    # Any needy lap whose CSV never turned up remains missing — surface it.
    result.unmatched_laps = sorted(result.unmatched_laps + list(by_hash.values()))
    return result

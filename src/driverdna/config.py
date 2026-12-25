"""Typed configuration with a documented default for every threshold.

Growing incrementally: each milestone adds the section its thresholds live
in. Loading merges a user TOML file over the typed defaults; unknown keys
fail loudly (a misspelled threshold must not silently fall back to default).

The full ConfigStore write path — versioned, reversible parameter changes
recorded in the DB, shared by the CLI and confirmed chat proposals — lands
with persistence in M2. Nothing outside this module may define a tunable
threshold; docs/SPEC.md, "CLI and configuration".
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SmoothingConfig(_Section):
    """Light smoothing applied before any derivative-based detection.

    Savitzky-Golay: preserves peak shapes and timing far better than a plain
    moving average at these window sizes.
    """

    window_samples: int = Field(
        default=7,
        description="Savitzky-Golay window in samples (~0.12 s at 60 Hz); odd.",
    )
    polyorder: int = Field(
        default=2, description="Savitzky-Golay polynomial order."
    )


class SegmentationConfig(_Section):
    """Corner detection and phase-landmark thresholds (M1)."""

    brake_on: float = Field(
        default=0.05,
        description="Pedal fraction above which the driver counts as braking.",
    )
    brake_off: float = Field(
        default=0.03,
        description="Pedal fraction below which the brake counts as released "
        "(hysteresis below brake_on).",
    )
    steering_active_deg: float = Field(
        default=10.0,
        description="Absolute steering-wheel angle (degrees) above which "
        "steering counts as corner activity; also the turn-in and "
        "steering-release threshold.",
    )
    merge_gap_s: float = Field(
        default=0.6,
        description="Activity gaps shorter than this merge into one corner "
        "(joins chicane elements and S-curve sign changes).",
    )
    min_corner_duration_s: float = Field(
        default=0.7,
        description="Activity spans shorter than this are discarded as noise.",
    )
    corner_min_brake_peak: float = Field(
        default=0.10,
        description="Evidence gate (BUG-057): a span counts as a corner only "
        "if its brake peak reaches this fraction OR its speed range reaches "
        "corner_min_speed_range_ms. A flat-out kink (Parabolika: no brake, "
        "~1 m/s range) is steering activity, not a corner; a lift-only kink "
        "with a real speed drop still counts.",
    )
    corner_min_speed_range_ms: float = Field(
        default=2.5,
        description="Evidence gate (BUG-057): minimum in-span speed range "
        "(max-min, m/s) for a span with no braking evidence to count as a "
        "corner. Measured: Parabolika ~1 m/s, lift-only T7 kink ~4.7 m/s.",
    )
    split_speed_recovery_ms: float = Field(
        default=8.0,
        description="A merged activity span splits between two apexes when "
        "the speed recovery between them (intervening maximum minus the "
        "higher apex minimum) reaches this many m/s: the car left one "
        "corner and arrived at another (Sachs -> Südkurve recovers "
        "~20 m/s; a chicane recovers a few). Below it, the multi-apex "
        "complex policy stands.",
    )
    split_min_apex_separation_s: float = Field(
        default=3.0,
        description="Minimum apex-to-apex time for the speed-recovery split "
        "to apply, so a brief straightening inside one complex never "
        "splits it.",
    )
    debounce_s: float = Field(
        default=0.10,
        description="A threshold crossing must persist this long to count "
        "(suppresses single-sample noise).",
    )
    throttle_pickup_level: float = Field(
        default=0.10,
        description="Throttle fraction whose upward crossing after the "
        "in-corner minimum marks throttle pickup.",
    )
    full_throttle_level: float = Field(
        default=0.95,
        description="Throttle fraction counted as full throttle.",
    )
    full_throttle_sustain_s: float = Field(
        default=0.3,
        description="Full throttle must be held this long to mark the "
        "full-throttle landmark.",
    )
    apex_min_separation_s: float = Field(
        default=1.0,
        description="Minimum spacing between distinct speed minima for a "
        "multi-apex complex.",
    )
    apex_prominence_ms: float = Field(
        default=1.0,
        description="Minimum speed-dip prominence (m/s) for an additional "
        "apex to count in a multi-apex complex.",
    )
    pickup_search_margin_s: float = Field(
        default=2.0,
        description="Throttle-pickup search may extend this far past the "
        "activity span (never into the next corner) — pickup belongs to "
        "this corner, not to the next corner's entry lift.",
    )
    pickup_lift_candidacy_margin_s: float = Field(
        default=0.5,
        description="A throttle lift qualifies as the corner's final lift "
        "(whose end is the pickup) only if it starts no later than this "
        "after the last apex; later dips are exit-phase stabs for the "
        "detectors, not a new pickup.",
    )


class IdentityConfig(_Section):
    """Corner-identity matching against the frozen per-cohort corner map (M1)."""

    match_radius_m: float = Field(
        default=75.0,
        description="An observed corner matches a frozen identity when any "
        "of its apexes lies within this many meters of the identity's GPS "
        "center (GPS is the primary key).",
    )
    dist_pct_fallback_radius: float = Field(
        default=0.01,
        description="When GPS is degraded, fall back to matching on lap "
        "distance: apex within this fraction of a lap (circular) of the "
        "identity's center.",
    )
    min_laps_for_admission: int = Field(
        default=3,
        description="A consistently unmatched corner must appear on at least "
        "this many laps before it is admitted to the frozen map (admission "
        "is explicit and surfaced, never silent).",
    )
    admission_min_separation_m: float = Field(
        default=150.0,
        description="A candidate cluster whose centroid sits closer than "
        "this to an existing corner is never admitted (BUG-057): it is an "
        "alternate segmentation of that corner's complex whose apex "
        "wandered outside the match radius, not new geometry. Genuinely "
        "new corners clear it (Südkurve sits ~250 m from Sachs). Tradeoff: "
        "a real corner closer than this to a mapped one can only enter by "
        "founding or rebuild, never by admission.",
    )
    map_check_min_self_observations: int = Field(
        default=2,
        description="Reference-founded-map detection (BUG-013b): a corner "
        "needs at least this many self observations before its frozen "
        "geometry can be judged against self-only recomputation; below it "
        "the verdict is insufficient data, never a guess.",
    )
    map_check_centroid_tolerance_m: float = Field(
        default=20.0,
        description="Reference-founded-map detection (BUG-013b): a corner is "
        "suspect when the median self apex sits more than this many meters "
        "from the frozen centroid — geometry self laps cannot reproduce.",
    )
    map_check_window_tolerance: float = Field(
        default=0.005,
        description="Reference-founded-map detection (BUG-013b): a corner is "
        "suspect when any canonical phase-window position differs from the "
        "self-only recomputation by more than this fraction of a lap "
        "(circular).",
    )


class ClassificationConfig(_Section):
    """Speed-band corner classes per corner identity (M1)."""

    slow_max_kmh: float = Field(
        default=90.0,
        description="Corners with median minimum speed below this are slow.",
    )
    fast_min_kmh: float = Field(
        default=150.0,
        description="Corners with median minimum speed at or above this are "
        "fast; between the bands is medium.",
    )
    hysteresis_margin_kmh: float = Field(
        default=5.0,
        description="An already-classified corner changes class only when "
        "its median moves this far past the band edge; every change is a "
        "reported event, never silent.",
    )


class MetricsConfig(_Section):
    """Deterministic technique-metric parameters (M2)."""

    correction_floor_dps: float = Field(
        default=15.0,
        description="Steering-rate magnitude (deg/s) below which a derivative "
        "sign reversal is jitter, not a correction.",
    )
    modulation_min_drop: float = Field(
        default=0.05,
        description="A throttle drop between pickup and full throttle must "
        "exceed this fraction to count as a lift/stab.",
    )
    overlap_floor: float = Field(
        default=0.05,
        description="Throttle and brake must each exceed this fraction for a "
        "sample to count as throttle-brake overlap.",
    )
    release_from_peak_fraction: float = Field(
        default=0.95,
        description="Brake-release duration is measured from the last sample "
        "at or above this fraction of peak brake (so a held plateau doesn't "
        "count as 'releasing') to fully released.",
    )


class DetectorsConfig(_Section):
    """Principle-detector thresholds (M2); every finding is vs-principle."""

    release_gap_max_s: float = Field(
        default=0.3,
        description="Brake release completed more than this long before "
        "turn-in flags the no-taper detector.",
    )
    overlap_max_s: float = Field(
        default=0.75,
        description="Total throttle-brake overlap in a corner beyond this "
        "flags the overlap detector. Heel-toe downshift blips are legitimate "
        "overlap (~0.1-0.2 s per downshift; observed 0.2-0.9 s per corner in "
        "the manual-gearbox fixture), and v1 cannot separate blips from "
        "dragging without RPM correlation — the default accommodates typical "
        "heel-toe; retune per car.",
    )
    max_corrections: int = Field(
        default=1,
        description="Steering corrections entry->apex beyond this flag the "
        "one-input detector.",
    )
    max_modulations: int = Field(
        default=0,
        description="Throttle lifts/stabs between pickup and full throttle "
        "beyond this flag the monotonic-throttle detector.",
    )
    coast_max_s: float = Field(
        default=0.5,
        description="Coasting (no brake, no throttle) between brake release "
        "and throttle pickup beyond this flags the coast detector.",
    )
    min_trigger_rate: float = Field(
        default=0.5,
        description="A principle detector becomes a finding only when it "
        "triggers on at least this share of a corner's laps — one bad lap is "
        "an event, not a pattern.",
    )


class AttributionConfig(_Section):
    """Time-at-distance attribution (M3)."""

    outlier_mad_k: float = Field(
        default=3.5,
        description="Phase times beyond median ± k·MAD are screened as "
        "outliers before baseline selection (no lap-validity channel exists; "
        "one invalid lap must never become the yardstick). Screened values "
        "are counted and caveated, never silently dropped from history.",
    )
    baseline_top_k: int = Field(
        default=3,
        description="The robust baseline is the median of the k fastest "
        "screened executions of a corner phase; the single fastest is still "
        "shown, labeled. ",
    )
    min_effect_s: float = Field(
        default=0.05,
        description="vs-self opportunities smaller than this are noise, not "
        "findings.",
    )


class GatesConfig(_Section):
    """Confidence gates (M3): a finding below its gate is suppressed, and
    the suppression is stated — never silent."""

    min_phase_samples: int = Field(
        default=10,
        description="Minimum corner-phase samples before a finding is shown.",
    )
    min_sessions: int = Field(
        default=2,
        description="Minimum distinct sessions before a finding is shown.",
    )
    min_tracks_for_rollup: int = Field(
        default=2,
        description="Cross-track rollups (within car, within class) require "
        "at least this many tracks.",
    )


class CoachConfig(_Section):
    """AI coaching layer (M4 coach, M5 chat). On-demand only; env-only key."""

    provider: Literal["claude", "gemini"] = Field(
        default="gemini",
        description="Which AI provider backs coach/chat (DEPLOY-SPEC Track P). "
        "Both are provider-abstracted behind the same grounding validator — "
        "a different model gets the same rejection machinery, never looser "
        "rules. Switching providers, or back to claude, is a one-key config "
        "change through the audited ConfigStore path.",
    )
    model: str = Field(
        default="claude-sonnet-5",
        description="Claude model used for coach and chat runs when "
        "coach.provider is 'claude'.",
    )
    gemini_model: str = Field(
        default="gemini-3.6-flash",
        description="Gemini model used for coach and chat runs when "
        "coach.provider is 'gemini'. Pinned to a free-tier Flash-class model "
        "(read from ai.google.dev/gemini-api/docs/pricing, re-verified "
        "2026-11-06, per DEPLOY-SPEC's standing rule against pinning a "
        "model name from memory) — never Pro, which is paid-only. "
        "Re-pinned 2026-11-06 from gemini-3.5-flash: that model ID no "
        "longer appears on the live pricing page, and 3.6/3.8 Flash are "
        "the current free-tier Flash models there, both free of charge "
        "for input and output.",
    )
    max_tokens: int = Field(
        default=16000,
        description="Response token budget per provider call. Raised from "
        "4000 (SPEC.md A35's live acceptance run, 2026-08-02): "
        "gemini-3.6-flash is a thinking model whose internal reasoning "
        "tokens count against this same budget, so 4000 was silently "
        "exhausted by thinking with zero output text on a real coach/chat "
        "payload (finish_reason MAX_TOKENS, empty response). 16000 covers "
        "the observed thinking overhead with room for a full structured "
        "reply; harmless for Claude, which simply uses less of the budget.",
    )
    include_raw_traces: bool = Field(
        default=False,
        description="Include raw channel arrays in AI payloads. Default off; "
        "the deterministic findings are the ground truth the AI works from.",
    )


class IncidentConfig(_Section):
    """Incident detection + characterization thresholds (deterministic, like
    the principle detectors). Every value is a documented default, tunable
    through ConfigStore. Detection finds an incident window; characterization
    names the mechanism from the telemetry at onset, confidence-qualified,
    and returns 'unclassified' whenever the signature is ambiguous — a spin
    the engine cannot confidently explain is never given a guessed cause."""

    # --- Detection (Layer 1) ---
    offtrack_position_value: int = Field(
        default=4,
        description="PositionType value meaning off-track surface (iRacing "
        "TrackSurface; 3=on-track, 4=off). Stored-not-depended-on per A13 — "
        "used only as a corroborating signal, never as the sole trigger.",
    )
    offtrack_min_s: float = Field(
        default=0.20,
        description="Off-track surface sustained at least this long is an "
        "incident signal (a single stray sample is not).",
    )
    near_stop_speed_kmh: float = Field(
        default=25.0,
        description="Speed below this, sustained, mid-lap and out of the pits "
        "is a near-stop: below any road-course racing corner (Spa's slowest, "
        "La Source, apexes ~45-50 km/h). Retune for tracks with genuine "
        "sub-25 km/h corners.",
    )
    near_stop_min_s: float = Field(
        default=0.50,
        description="Near-stop speed sustained at least this long before it "
        "counts — brief dips at a hairpin exit do not.",
    )
    spin_window_s: float = Field(
        default=0.35,
        description="Window over which a steering reversal (full sign flip, "
        "large magnitude both sides) is looked for — the opposite-lock catch "
        "of a slide happens within this long.",
    )
    spin_steering_reversal_deg: float = Field(
        default=60.0,
        description="A steering reversal counts as a spin/snap signal only if "
        "the wheel swings past +/- this magnitude on both sides of zero "
        "within spin_window_s (catching a slide), not the gentle "
        "unwind of a normal corner.",
    )
    spin_yaw_rate_min: float = Field(
        default=0.30,
        description="Peak |yaw rate| (rad/s) that must accompany a steering "
        "reversal for it to read as a genuine snap rather than a tidy "
        "hand-over-hand on a slow hairpin.",
    )
    merge_gap_s: float = Field(
        default=0.60,
        description="Incident signals (off-track, near-stop, spin) closer "
        "than this merge into one incident event — a spin, its excursion, and "
        "its recovery stop are one incident, not three.",
    )
    # --- Characterization (Layer 2) ---
    classify_brake_floor: float = Field(
        default=0.20,
        description="Brake application at onset above this reads the snap as "
        "trail-brake / entry oversteer (still braking into rotation).",
    )
    classify_throttle_floor: float = Field(
        default=0.20,
        description="Throttle at onset above this, with the car past the apex "
        "and not braking, reads as power-on oversteer.",
    )
    classify_throttle_drop: float = Field(
        default=0.30,
        description="A throttle drop of at least this in the moment before "
        "onset reads as lift-off oversteer.",
    )
    classify_vert_accel_spike: float = Field(
        default=4.0,
        description="Vertical acceleration deviation (m/s^2) from ~1 g at "
        "onset above this reads the disturbance as external (kerb/bump) — "
        "possibly-not-driver, flagged so, never blamed on technique.",
    )


class RetentionConfig(_Section):
    """Raw-sample retention (M2). Compact summaries are permanent."""

    raw_laps_per_cohort: int = Field(
        default=100,
        description="Newest N raw lap blobs kept per driver/car/track cohort; "
        "eviction deletes blobs only and can never touch summaries, trends, "
        "or findings.",
    )


class ModelConfig(_Section):
    """Driver Model deterministic scoring (M6, model `dm-v3`).

    A fundamental's score is a weighted aggregation of principle-adherence
    rate, normalized vs-self opportunity, and consistency
    (ARCHITECTURE_VISION.md's Scoring Contract; SPEC.md Milestone 6). When a
    fundamental has no evidence for one of the three components (e.g.
    vehicle_management has no detector, so it has no adherence component),
    that component's weight redistributes across the components that do have
    evidence — never a fabricated neutral value.
    """

    weight_adherence: float = Field(
        default=0.40,
        description="Score weight for principle-adherence rate (1 - detector "
        "trigger rate) among the fundamental's mapped detectors.",
    )
    weight_opportunity: float = Field(
        default=0.35,
        description="Score weight for normalized vs-self opportunity (seconds "
        "lost, from cumulative_loss, in the fundamental's mapped phases).",
    )
    weight_consistency: float = Field(
        default=0.25,
        description="Score weight for consistency (robust lap-to-lap "
        "dispersion of the fundamental's metrics; dm-v3's scaled-MAD "
        "statistic, SPEC.md A56).",
    )
    opportunity_ceiling_s: float = Field(
        default=1.0,
        description="Cumulative per-lap loss (seconds) in a fundamental's "
        "mapped phases considered maximal (scores 0); scaled linearly from 0 "
        "loss (scores 100) to this ceiling.",
    )
    reading_min_scored: int = Field(
        default=3,
        description="Minimum MEASURED fundamentals carrying a score before "
        "the strongest/weakest reading (A51, read-v1) states a verdict. "
        "Below this a ranking is noise, and the reading says so instead.",
    )
    reading_min_separation: float = Field(
        default=10.0,
        description="Minimum score points between the highest and lowest "
        "measured fundamental before the reading names a strongest and a "
        "weakest. Closer than this and they are not meaningfully different.",
    )
    consistency_unit_reference_cv: dict[str, float] = Field(
        default={
            "% lap": 0.007,
            "km/h": 0.064,
            "rad/s": 0.11,
            "deg/s^2": 0.33,
            "m/s^2": 0.33,
            "fraction": 0.53,
            "fraction/s": 0.60,
            "s": 0.58,
            "count": 0.99,
        },
        description="Per-unit typical coefficient of variation, keyed by the "
        "same unit strings as metrics/technique.py's METRIC_DEFS (dm-v2). "
        "Raw CV is not comparable across metrics of different natural scale: "
        "a '% lap' landmark position typically varies ~1% lap-to-lap, while a "
        "small-integer 'count' metric (e.g. steering corrections) typically "
        "varies ~100%, for equally repeatable driving — dividing each raw CV "
        "by its own unit's entry here before pooling removes that scale bias "
        "so no unit dominates the pooled signal purely by being counted in "
        "small numbers. Values are the observed median raw CV per unit across "
        "the project's real committed multi-car/multi-track telemetry "
        "(2026-07-21), not guessed; see SPEC.md's Milestone 6 amendment. "
        "Scoring superseded this table in dm-v3 (A56: per-metric dispersion "
        "anchors below); the coaching layer's normalized-CV gates (M7, "
        "same_lap_twice) were its last consumer, and A58 migrated them to "
        "the dispersion anchors too, so nothing reads this table now. It "
        "is retained for stored-config compatibility only.",
    )
    consistency_cv_ceiling: float = Field(
        default=2.0,
        description="Ceiling for the pooled consistency signal, expressed in "
        "multiples of a metric's own unit-typical CV (after dividing by "
        "consistency_unit_reference_cv; dm-v2) — considered maximally "
        "inconsistent (scores 0); scaled linearly from 0 (scores 100) to this "
        "ceiling. 1.0 (exactly unit-typical) scores 50. Retained for "
        "stored-config compatibility; dm-v3 scoring uses "
        "consistency_dispersion_ceiling instead (A56), and the coaching "
        "layer's band anchor is now dispersion_band_major (A58). The old "
        "cv_band_major calibration to this ceiling no longer governs any "
        "gate.",
    )
    consistency_metric_reference_dispersion: dict[str, float] = Field(
        default={
            "abs_active_ratio": 0.18121,
            "apex_dist_pct": 0.44219,
            "brake_application_rate": 0.40338,
            "brake_peak": 0.1339,
            "brake_point_dist_pct": 0.41386,
            "brake_release_duration_s": 0.23474,
            "coast_s": 0.7413,
            "exit_accel_ms2": 0.57825,
            "full_throttle_dist_pct": 0.43762,
            "min_speed_kmh": 9.28766,
            "steering_corrections": 2.2239,
            "steering_smoothness_dps2": 97.71206,
            "throttle_brake_overlap_s": 0.19768,
            "throttle_modulation_count": 1.4826,
            "throttle_pickup_dist_pct": 0.56852,
            "trail_brake_overlap_s": 0.48184,
            "turn_in_dist_pct": 0.3019,
            "yaw_peak_rate": 0.04593,
        },
        description="Per-metric typical lap-to-lap dispersion for dm-v3's "
        "consistency statistic (SPEC.md A56): the scaled MAD (1.4826 * "
        "median absolute deviation from the sample median, in the metric's "
        "native units) a repeatable driver shows on that metric. Measured "
        "2026-10-08 from the owner's synced Garage61 corpus — 282 laps, 5 "
        "cohorts, 3 cars, the project's largest real corpus: for each "
        "metric, the median of its nonzero per-(cohort, corner) scaled-MAD "
        "values (nonzero because zero-inflated metrics — counts, activity "
        "ratios — have a median sample that never varies at all, which "
        "would anchor the unit to 'any variation is infinitely abnormal'; "
        "a sample that never varies still normalizes to exactly 0 against "
        "this anchor). Keyed by metric name (metrics/technique.py), not "
        "unit: metrics sharing a unit differ in natural magnitude (coast_s "
        "vs brake_release_duration_s), and dm-v2's per-unit CV anchors "
        "could not express that. A metric with no entry falls back to "
        "consistency_unit_reference_dispersion for its unit.",
    )
    consistency_unit_reference_dispersion: dict[str, float] = Field(
        default={
            "% lap": 0.42892,
            "km/h": 9.28766,
            "rad/s": 0.04593,
            "deg/s^2": 97.71206,
            "m/s^2": 0.57825,
            "fraction": 0.15198,
            "fraction/s": 0.40338,
            "s": 0.27181,
            "count": 1.4826,
        },
        description="Per-unit fallback for "
        "consistency_metric_reference_dispersion (dm-v3, A56): the same "
        "measured statistic — median of nonzero per-(cohort, corner) "
        "scaled-MAD values from the same 2026-10-08 corpus — pooled per "
        "unit instead of per metric. Used only for a metric with no "
        "per-metric entry; a sample whose metric and unit both lack an "
        "anchor is skipped rather than normalized against a guess.",
    )
    consistency_dispersion_ceiling: float = Field(
        default=3.0,
        description="Ceiling for dm-v3's pooled consistency signal, "
        "expressed in multiples of each metric's own reference dispersion "
        "(after dividing by consistency_metric_reference_dispersion) — "
        "considered maximally inconsistent (component 0); scaled linearly "
        "from 0 dispersion (component 1) to this ceiling, so exactly "
        "reference-typical dispersion (pooled 1.0) scores 0.667. Set at "
        "3.0 in dm-v3 (A56): the floor is reserved for a driver three "
        "times as dispersed as typical in every unit at once. dm-v2's 2.0 "
        "ceiling, applied to the CV statistic, put the owner's real "
        "282-lap corpus at pooled 2.39 and clamped both consistency-only "
        "beliefs to exactly 0.0 (BUG-042).",
    )
    min_evidence_for_score: int = Field(
        default=5,
        description="A measured/proxy fundamental needs at least this many "
        "distinct contributing laps before it emits a numeric score; below "
        "it, insufficient data — never a noisy score from a handful of laps.",
    )
    proxy_confidence_cap: float = Field(
        default=0.5,
        description="A proxy fundamental's confidence is capped here even "
        "with abundant evidence — a weak, indirect signal stays labeled "
        "low-confidence by construction, not just by data volume "
        "(ARCHITECTURE_VISION.md: 'a weak proxy gets a low-confidence score "
        "that says so').",
    )
    confidence_evidence_floor: int = Field(
        default=50,
        description="Distinct contributing laps at which the volume half of "
        "confidence saturates (reaches 1.0).",
    )
    confidence_session_floor: int = Field(
        default=6,
        description="Distinct sessions at which the session-breadth third of "
        "confidence's breadth half saturates.",
    )
    confidence_track_floor: int = Field(
        default=3,
        description="Distinct tracks at which the track-breadth third of "
        "confidence's breadth half saturates.",
    )
    confidence_car_floor: int = Field(
        default=2,
        description="Distinct cars at which the car-breadth third of "
        "confidence's breadth half saturates.",
    )
    trend_min_laps_per_bucket: int = Field(
        default=4,
        description="Trend needs at least this many dated laps (lap_date set, "
        "e.g. from sync) in EACH of the earlier/recent halves before a "
        "direction is computed; below 2x this in dated laps total, trend is "
        "'unavailable' — never a direction inferred from one or two laps.",
    )
    trend_delta_points: float = Field(
        default=5.0,
        description="A fundamental's recent-minus-earlier score (on the 0-100 "
        "scale) must move more than this many points to read as "
        "improving/declining; within +/- this band it is 'stable'. Guards "
        "against calling ordinary noise a trend.",
    )
    history_buckets: int = Field(
        default=6,
        description="Number of contiguous, date-ordered, equal-count buckets "
        "the score-history chart (SPEC.md A36) splits a driver's dated laps "
        "into. The whole series reads 'unavailable' unless there are at "
        "least history_buckets x trend_min_laps_per_bucket dated laps in "
        "total — the same per-bucket floor M6 trend already uses for its own "
        "two buckets, generalized rather than duplicated with a new number.",
    )

    @model_validator(mode="after")
    def _weights_sum_to_one(self) -> "ModelConfig":
        total = self.weight_adherence + self.weight_opportunity + self.weight_consistency
        if abs(total - 1.0) > 1e-9:
            raise ValueError(
                f"model weights must sum to 1.0, got {total} "
                f"(adherence={self.weight_adherence}, "
                f"opportunity={self.weight_opportunity}, "
                f"consistency={self.weight_consistency})"
            )
        return self


class CoachingConfig(_Section):
    """Coaching Intelligence eligibility/ranking/gap-band thresholds (M7,
    ontology `coach-onto-v1`; docs/COACHING.md).

    Detector-gated principles reuse `detectors.min_trigger_rate` — one floor
    for "is this a pattern," not duplicated here. `commitment_dispersion_floor`
    and `consistency_dispersion_floor` gate the two principles with no
    detector (trust_the_proxy, same_lap_twice): a normalized scaled-MAD
    dispersion (dm-v3's statistic, SPEC.md A56, migrated to coaching by
    A58) crossing the floor is their trigger. The old CV fields
    (`commitment_cv_floor`, `consistency_cv_floor`, `cv_band_*`) are
    retained for stored-config compatibility only; no gate reads them.

    Gap bands are absolute, versioned thresholds, never invented per-call
    (docs/COACHING.md, "Gap bands — mechanics"): seconds-based bands score
    the phase's `cumulative_loss` for every principle that maps to a phase;
    `same_lap_twice` has no phase (consistency is cross-cutting, per
    taxonomy.py) and bands on its own normalized dispersion instead — the
    dispersion-band thresholds exist for that one principle. Below the moderate floor is negligible
    (silent, never surfaced); moderate is quiet (mentioned only if asked);
    notable/major are loud (the headline candidate pool).
    """

    gap_band_moderate_s: float = Field(
        default=0.05,
        description="Phase cumulative-loss seconds at/above which a "
        "principle's tone rises from negligible (silent) to moderate "
        "(quiet, secondary only).",
    )
    gap_band_notable_s: float = Field(
        default=0.15,
        description="Phase cumulative-loss seconds at/above which a "
        "principle's tone rises to notable (loud, headline-eligible).",
    )
    gap_band_major_s: float = Field(
        default=0.35,
        description="Phase cumulative-loss seconds at/above which a "
        "principle's tone rises to major (loud, headline-eligible).",
    )
    cv_band_moderate: float = Field(
        default=1.15,
        description="Superseded by A58 (SPEC.md): retained for stored-config "
        "compatibility; no gate reads this field. "
        "same_lap_twice's normalized-CV floor for moderate tone "
        "(coach-onto-v4, SPEC.md A52). Each metric's CV is divided by its "
        "unit's typical scale (config.model.consistency_unit_reference_cv) "
        "before pooling, so the scale runs: 0 = perfectly repeatable, 1.0 = "
        "exactly unit-typical, consistency_cv_ceiling (2.0) = maximally "
        "inconsistent. 1.15 is therefore '15% above typical' — which is what "
        "this field's description claimed while the value still said 0.15, a "
        "raw-CV number A42 never converted when it changed the quantity "
        "being measured.",
    )
    cv_band_notable: float = Field(
        default=1.50,
        description="Superseded by A58 (SPEC.md): retained for stored-config "
        "compatibility; no gate reads this field. "
        "same_lap_twice's normalized-CV floor for notable tone "
        "(coach-onto-v4); midway from unit-typical (1.0) to the ceiling "
        "(2.0). See cv_band_moderate for the scale.",
    )
    cv_band_major: float = Field(
        default=2.00,
        description="Superseded by A58 (SPEC.md): retained for stored-config "
        "compatibility; no gate reads this field. "
        "same_lap_twice's normalized-CV floor for major tone "
        "(coach-onto-v4). Deliberately equal to "
        "config.model.consistency_cv_ceiling: under dm-v2 that was also "
        "the point the scoring layer scored this component zero, so the "
        "two layers agreed on what 'as bad as it gets' means. dm-v3 (A56) "
        "re-based scoring on absolute dispersion; the coaching scale "
        "keeps its own normalized-CV ceiling rather than silently "
        "following, so the equality is now a coaching-layer choice, not "
        "a cross-layer agreement. See cv_band_moderate for the scale.",
    )
    commitment_cv_floor: float = Field(
        default=0.15,
        description="Superseded by A58 (SPEC.md): retained for stored-config "
        "compatibility; no gate reads this field. "
        "trust_the_proxy's trigger: brake_point_dist_pct's raw "
        "coefficient of variation for this corner must reach this floor "
        "before the entry-commitment proxy principle is eligible. Single "
        "metric — no unit normalization needed.",
    )
    consistency_cv_floor: float = Field(
        default=1.15,
        description="Superseded by A58 (SPEC.md): retained for stored-config "
        "compatibility; no gate reads this field. "
        "same_lap_twice's trigger (coach-onto-v4, SPEC.md A52): a "
        "corner's per-unit normalized pooled CV must reach this floor before "
        "the principle is eligible. Each metric's raw CV is first divided by "
        "its unit's typical scale (config.model.consistency_unit_reference_cv), "
        "then pooled two levels — mean within each unit, then mean across "
        "units — so no unit dominates purely by metric count. On that scale "
        "1.0 is exactly unit-typical, so 1.15 = '15% above typical "
        "variability' — the reading this description always claimed while the "
        "value was still 0.15, i.e. 85% BETTER than typical, which let every "
        "corner through the gate. Equal to cv_band_moderate: a CV candidate "
        "that exists is at least moderate.",
    )
    consistency_dispersion_floor: float = Field(
        default=1.15,
        description="same_lap_twice's trigger (coach-onto-v6, SPEC.md A58): "
        "a corner's per-unit normalized pooled scaled-MAD dispersion must "
        "reach this floor before the principle is eligible. Each metric's "
        "scaled MAD (dm-v3, A56) is first divided by its own reference "
        "dispersion (config.model.consistency_metric_reference_dispersion, "
        "fallback per-unit), then pooled two levels — mean within each "
        "unit, then mean across units — so no unit dominates purely by "
        "metric count. On that scale 1.0 is exactly reference-typical, so "
        "1.15 = '15% above typical variability'. Equal to "
        "dispersion_band_moderate: a dispersion candidate that exists is "
        "at least moderate. Anchors verified on the owner's 851-lap corpus "
        "(2026-10-29): per-metric current medians run 0.84x-1.27x the A56 "
        "anchors, so the A56 table is reused, not re-measured.",
    )
    dispersion_band_moderate: float = Field(
        default=1.15,
        description="same_lap_twice's normalized-dispersion floor for "
        "moderate tone (coach-onto-v6, SPEC.md A58): 1.15 is '15% above "
        "reference-typical dispersion' on the dm-v3 scale (1.0 = exactly "
        "typical). Replaces cv_band_moderate's 1.15, same stated intent, "
        "new statistic.",
    )
    dispersion_band_notable: float = Field(
        default=1.50,
        description="same_lap_twice's normalized-dispersion floor for "
        "notable tone (coach-onto-v6, SPEC.md A58); midway from "
        "reference-typical (1.0) toward the major band. See "
        "dispersion_band_moderate for the scale.",
    )
    dispersion_band_major: float = Field(
        default=2.00,
        description="same_lap_twice's normalized-dispersion floor for major "
        "tone (coach-onto-v6, SPEC.md A58): twice reference-typical "
        "dispersion. Replaces cv_band_major's 2.00, same value, new "
        "statistic — the value is a coaching tone choice, not the dm-v3 "
        "scoring ceiling (3.0). See dispersion_band_moderate for the "
        "scale.",
    )
    stat_band_notable_multiple: float = Field(
        default=1.5,
        description="Stat-banded principles' notable multiple (coach-onto-v9, "
        "SPEC.md A62): a firing stat-gate statistic at or above this "
        "multiple of its own gate floor reads notable. Mirrors the "
        "dispersion scale's structure (notable at 1.50x) with the gate "
        "floor as the 1.0x point, so the tone is comparable across "
        "kinds without sharing a unit.",
    )
    stat_band_major_multiple: float = Field(
        default=2.0,
        description="Stat-banded principles' major multiple (coach-onto-v9, "
        "SPEC.md A62): a firing stat-gate statistic at or above this "
        "multiple of its own gate floor reads major. Moderate needs no "
        "threshold — firing implies at least moderate, since firing "
        "means the statistic crossed its floor.",
    )
    commitment_dispersion_floor: float = Field(
        default=1.15,
        description="trust_the_proxy's trigger (coach-onto-v6, SPEC.md A58): "
        "brake_point_dist_pct's normalized scaled-MAD dispersion for this "
        "corner must reach this floor before the entry-commitment proxy "
        "principle is eligible. Single metric — its own reference "
        "dispersion (0.41386 % lap, A56; current-corpus median 0.43451, "
        "ratio 1.05) is the normalizer. 1.15 = '15% above typical', the "
        "same stated intent as the pooled floor; on the current corpus "
        "about 45% of corners clear it before measured-over-proxy "
        "suppression. Replaces commitment_cv_floor's raw-CV 0.15, whose "
        "meaning depended on where the brake point sits (the BUG-044 "
        "defect).",
    )
    braking_zone_peak_floor: float = Field(
        default=0.50,
        description="Scope guard for the MetricStatGate entry principles "
        "(coach-onto-v5, SPEC.md A57): a corner is only in scope for "
        "trail-braking / brake-application coaching when its median "
        "brake_peak reaches this — half pedal, a substantial braking "
        "event rather than a brush. Below it there is no application to "
        "judge the rate of and nothing to trail. Anchored to the owner's "
        "282-lap corpus (2026-10-08): the ~30th percentile of per-corner "
        "median brake_peak across all 106 corners (p25 = 0.45, p50 = 0.71).",
    )
    trail_brake_overlap_floor_s: float = Field(
        default=0.10,
        description="cp.trail_braking.carry_the_brake's trigger "
        "(coach-onto-v5, SPEC.md A57): a corner (in scope per "
        "braking_zone_peak_floor) whose MEDIAN trail_brake_overlap_s sits "
        "at or below this is a corner where the brake is fully released "
        "before the steering starts — 0.10 s is six samples at 60 Hz, "
        "effectively never braking while steering. Anchored to the "
        "owner's corpus: among the 62 corners with a substantial braking "
        "event, the ~13th percentile of per-corner median overlap "
        "(p25 = 0.45 s, p50 = 1.03 s).",
    )
    brake_application_rate_floor: float = Field(
        default=0.35,
        description="cp.brake_application.get_to_peak's trigger "
        "(coach-onto-v5, SPEC.md A57): a corner (in scope per "
        "braking_zone_peak_floor) whose MEDIAN brake_application_rate "
        "(fraction of pedal per second, brake_start to peak) sits at or "
        "below this is a squeeze, not an application — peak pressure "
        "arrives seconds into the braking zone, so most of the zone is "
        "spent below the tire's limit. Anchored to the owner's corpus: "
        "among the 62 substantial-braking corners, between the 10th "
        "(0.28/s) and 25th (0.43/s) percentiles of per-corner median rate "
        "(~17th).",
    )
    brake_point_iqr_floor_pct: float = Field(
        default=1.0,
        description="cp.brake_point_selection.same_marker's trigger "
        "(coach-onto-v5, SPEC.md A57): a corner whose brake_point_dist_pct "
        "INTERQUARTILE RANGE reaches this — the middle half of the "
        "driver's brake points spans a full percent of the lap, which is "
        "a brake point chosen by feel rather than a marker. IQR, not the "
        "coefficient of variation trust_the_proxy uses: a CV divides by "
        "the mean, and a position metric's mean can approach zero, so "
        "the CV measures 1/mean more than dispersion (the defect family "
        "in BUG-042/043/044); the IQR is in the metric's own units and "
        "needs no mean at all. Anchored to the owner's corpus: the ~73rd "
        "percentile of per-corner IQR across the 64 corners with >= 8 "
        "laps (p50 = 0.54, p75 = 1.03).",
    )
    steering_smoothness_floor_dps2: float = Field(
        default=500.0,
        description="cp.steering_smoothness.smooth_hands's trigger "
        "(coach-onto-v8, SPEC.md A60): a corner whose MEDIAN "
        "steering_smoothness_dps2 (RMS steering acceleration, turn-in "
        "to apex) reaches this is a corner driven with rough hands — "
        "the wheel is being worked mid-corner instead of placed once "
        "and held. Anchored to the owner's 851-lap corpus (2026-10-29): "
        "the ~75th percentile of per-corner median dps2 across the 267 "
        "corners with >= 2 laps (p25 = 298, p50 = 385, p75 = 484, "
        "p90 = 592); 500 fires on 62/267 corners.",
    )
    throttle_modulation_floor_count: float = Field(
        default=1.0,
        description="cp.throttle_modulation.one_squeeze's trigger "
        "(coach-onto-v8, SPEC.md A60): a corner whose MEDIAN "
        "throttle_modulation_count reaches this is a corner where the "
        "typical lap stabs and lifts between pickup and full throttle "
        "instead of squeezing once — the median, not the trigger rate, "
        "because one bad lap is an event and the median says what the "
        "driver usually does. Anchored to the owner's 851-lap corpus "
        "(2026-10-29): the median count is 0 at p75 and 1 at p90 "
        "across the 286 corners with >= 2 laps (225/286 corners sit at "
        "exactly 0); 1.0 fires on 46/286 corners.",
    )
    exit_accel_floor_ms2: float = Field(
        default=1.25,
        description="cp.exit_acceleration.commit_early's trigger "
        "(coach-onto-v8, SPEC.md A60): a corner whose MEDIAN "
        "exit_accel_ms2 (mean longitudinal acceleration, apex to full "
        "throttle) sits at or below this is a weak exit — the car is "
        "not accelerating hard out of the corner. Deliberately NOT "
        "full_throttle_dist_pct: that metric reads lap position, not "
        "technique (Brands Hatch medians run 10.2 → 93.8 across "
        "C01→C09), so leveling it across corners would fault late "
        "corners for being late. Anchored to the owner's 851-lap corpus "
        "(2026-10-29): the ~25th percentile of per-corner median exit "
        "acceleration across the 314 corners with >= 2 laps (p25 = "
        "1.286, p50 = 1.874, p75 = 2.391); 1.25 fires on 76/314 corners.",
    )
    abs_active_ratio_floor: float = Field(
        default=0.25,
        description="cp.abs_usage.stay_off_the_abs's trigger "
        "(coach-onto-v9, SPEC.md A62): a corner whose MEDIAN "
        "abs_active_ratio (share of braking time with ABS active) "
        "reaches this is a corner where the typical lap leans on ABS "
        "— the tire is past peak grip and the system is doing the "
        "stopping. No guard: the metric exists only where a braking "
        "event exists, so absence already silences the gate. The band "
        "comes from the statistic itself (SPEC.md A62 stat banding: a "
        "multiple of this floor), so a firing corner surfaces at "
        "moderate or above on its own ABS reliance, not on entry loss. "
        "Anchored to the "
        "owner's 885-lap corpus (2026-10-30): just above the ~75th "
        "percentile of per-corner median ABS ratio across the 295 "
        "corners with >= 2 laps (p25 = 0.000, p50 = 0.000, p75 = "
        "0.223, p90 = 0.407); 0.25 fires on 66/295 corners. Per-car "
        "shares of braking samples with ABS active are uneven "
        "(Ray FF1600 0.000, MX-5 Cup 0.914) — a channel property of "
        "the cars, not adjusted for.",
    )
    thin_evidence_floor_n: int = Field(
        default=8,
        description="Below this many contributing laps, an eligible "
        "principle is still shown at its earned gap band but flagged "
        "thin-evidence — confidence_floor's tempering signal "
        "(docs/COACHING.md: 'softens phrasing when the measured evidence "
        "itself is thin,' never the gap band itself).",
    )
    tendency_persistent_min_share: float = Field(
        default=0.5,
        description="Tendency layer (SPEC.md A55, Stage 1): a rollup "
        "pattern that fired in the most recent era is 'persistent' when "
        "the share of all eras it fired in reaches this fraction; below "
        "it (but fired in at least two eras, the latest included) it is "
        "'recurring'. Fired only in the most recent era is 'new'. "
        "Annotation only — this threshold gates no eligibility, band or "
        "score anywhere.",
    )
    tendency_resolved_min_eras: int = Field(
        default=2,
        description="Tendency layer (SPEC.md A59, Stage 2): a previously "
        "fired pattern is 'resolved' only after this many consecutive "
        "clearing eras (not fired, and either a strength or evaluated "
        "below its gate); below this, a trailing absence is 'dormant'. "
        "Anchored on the owner corpus at build: 833 dated laps make 2 "
        "eras at the 500-lap size, so K=2 — the smallest 'larger K' past "
        "Stage 1's single-era resolved — yields a resolved state within "
        "one more era cycle, while K=3 would need 4 eras (~2000 laps) "
        "before any fix could be claimed. Annotation only — this "
        "threshold gates no eligibility, band or score anywhere.",
    )
    tendency_era_size_laps: int = Field(
        default=500,
        description="Tendency layer (SPEC.md A59, Stage 2): the default "
        "fixed-era size in laps. Each driver may override it in "
        "driver_tendency_settings; the override sizes only eras created "
        "after it is set — closed eras and the open era keep their "
        "creation sizes, so eras are never re-cut. The 500 default is "
        "the owner's own era size.",
    )


class AuthConfig(_Section):
    """Single-driver session policy (docs/DEPLOY-SPEC.md track H1).

    Policy only — **the passphrase itself is never here**. `DRIVERDNA_ACCESS_TOKEN`
    is env-only like every other secret: never persisted, never written to this
    TOML, never logged. What lives here is how long a session lasts and how hard
    it is to guess at, which are ordinary tunables and belong on the audited
    ConfigStore path like every other threshold.
    """

    session_ttl_hours: int = Field(
        default=720,
        gt=0,
        description="How long a login lasts before the driver signs in again. "
        "Default 30 days: this is a personal instrument reached from a phone, "
        "and a short TTL on a single-driver tool trains the habit of retyping "
        "a passphrase rather than adding security. Rotating "
        "DRIVERDNA_ACCESS_TOKEN invalidates every outstanding session "
        "immediately, which is the revocation path.",
    )
    login_max_attempts: int = Field(
        default=5,
        gt=0,
        description="Failed logins from one client address before further "
        "attempts are refused for login_lockout_seconds. Stops trivial "
        "scanning of a publicly reachable instrument; the real defence "
        "against a determined attacker is passphrase entropy.",
    )
    login_lockout_seconds: int = Field(
        default=300,
        gt=0,
        description="How long a locked-out client address must wait. Kept "
        "short deliberately: a long lockout on a single-driver tool is a way "
        "for a stranger to keep the owner out of their own cockpit.",
    )


class ApiConfig(_Section):
    """Limits on the served API (docs/DEPLOY-SPEC.md track H1, item 3).

    Serving-layer bounds rather than auth policy, which is why they are their
    own section: they apply whether or not a passphrase is configured, because
    an unbounded upload is a bad idea on loopback too.
    """

    max_upload_mb: int = Field(
        default=25,
        gt=0,
        description="Largest single lap CSV accepted by /api/laps/upload. The "
        "committed fixture laps are ~1.8MB each, so 25 leaves roughly an "
        "order of magnitude for a long track at a high sample rate while "
        "still bounding what one request can spend.",
    )
    sse_heartbeat_seconds: float = Field(
        default=15.0,
        gt=0,
        description="How often a streaming endpoint emits an SSE comment while "
        "the work behind it is silent. The long phases of a driver payload "
        "(driver model, census) announce themselves once and then compute for "
        "minutes with nothing to report, and a reverse proxy reads that silence "
        "as a dead connection — Cloudflare's idle timeout is ~100 s, which is "
        "what killed /api/driver in production (BUG-026). Comments are ignored "
        "by EventSource, so this costs one line and changes no payload.",
    )
    chat_requests_per_minute: int = Field(
        default=20,
        gt=0,
        description="Requests per minute per client address to /api/chat/*. "
        "Chat and coach are the only paths that reach a third-party model, so "
        "they are the only ones that cost money and quota. Set above a real "
        "conversation's pace — one chat turn can issue several tool steps — "
        "so this bounds runaway loops, not the driver.",
    )


class SyncConfig(_Section):
    """Bounds on what one `driverdna sync` pulls from Garage61.

    Ingest scope, not measurement: nothing here changes how a lap is scored,
    only which laps are offered to the pipeline in the first place.
    """

    max_cohorts: int = Field(
        default=40,
        ge=0,
        description="How many cohorts one sync pulls, most recently driven "
        "first. An account accumulates a cohort per (car, track) ever driven, "
        "most of which never gain another lap, so a full sync spends its time "
        "on combos that are finished. 0 syncs every cohort. Cohorts past the "
        "limit are reported by name with their last-driven date, never "
        "silently dropped — and a cohort re-enters the window as soon as it "
        "is driven again. Raised from 10 to 40 in A53: the audit found a "
        "veteran with 25-40 accumulated cohorts hit the cap on day one, and "
        "an older cohort past the window does not sync unless re-driven. "
        "The knob's other tenant (a light user with 1-3 cohorts) is "
        "unaffected — they never reach either limit.",
    )
    skip_pitlane_laps: bool = Field(
        default=False,
        description="Skip laps the API flags `pitlane` before fetching "
        "their CSV. Default off on purpose: the boolean's exact meaning "
        "is documented nowhere, and no sync has settled it against trace "
        "evidence yet (A49/A66). This knob is only about the API boolean; "
        "trace-proven pit laps are excluded from analysis by "
        "exclude_pitlane_trace_laps regardless of this setting.",
    )
    exclude_pitlane_trace_laps: bool = Field(
        default=True,
        description="Exclude laps whose own trace proves pit involvement "
        "(pit_lane_samples flag: PositionType 1 pit lane, 2 pit stop, or "
        "stationary type 0 in the box; A66) from analysis inputs: corner "
        "maps, observations, tendencies, scoring. Excluded laps stay "
        "stored and countable in reports; they are never deleted. "
        "Default on: owner-supplied in/out laps 2026-12-24 settled the "
        "trace semantics. Turning it off measures pit laps like any "
        "other lap, for laps imported while it is off.",
    )


class DriverDNAConfig(_Section):
    """Root configuration. One TOML file; sections per subsystem."""

    smoothing: SmoothingConfig = Field(default_factory=SmoothingConfig)
    segmentation: SegmentationConfig = Field(default_factory=SegmentationConfig)
    identity: IdentityConfig = Field(default_factory=IdentityConfig)
    classification: ClassificationConfig = Field(default_factory=ClassificationConfig)
    metrics: MetricsConfig = Field(default_factory=MetricsConfig)
    detectors: DetectorsConfig = Field(default_factory=DetectorsConfig)
    attribution: AttributionConfig = Field(default_factory=AttributionConfig)
    gates: GatesConfig = Field(default_factory=GatesConfig)
    coach: CoachConfig = Field(default_factory=CoachConfig)
    retention: RetentionConfig = Field(default_factory=RetentionConfig)
    incidents: IncidentConfig = Field(default_factory=IncidentConfig)
    model: ModelConfig = Field(default_factory=ModelConfig)
    coaching: CoachingConfig = Field(default_factory=CoachingConfig)
    auth: AuthConfig = Field(default_factory=AuthConfig)
    api: ApiConfig = Field(default_factory=ApiConfig)
    sync: SyncConfig = Field(default_factory=SyncConfig)


def load_config(path: Path | None = None) -> DriverDNAConfig:
    """Defaults, with an optional TOML file merged over them.

    Unknown keys anywhere in the file raise — a misspelled threshold must
    fail loudly, never silently fall back to a default.
    """
    if path is None or not Path(path).exists():
        return DriverDNAConfig()
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return DriverDNAConfig.model_validate(data)


def config_snapshot(config: DriverDNAConfig) -> dict[str, object]:
    """Flat {dotted key: value} view of every threshold in force."""
    snapshot: dict[str, object] = {}
    for section, model in config:
        for key, value in model:
            snapshot[f"{section}.{key}"] = value
    return snapshot


def config_fingerprint(config: DriverDNAConfig) -> str:
    """Stable fingerprint of the effective config (SPEC A53/A68).

    Stored beside every measurement so a number computed under one
    user's thresholds stays reproducible and decomposable. Canonical
    JSON of the flat snapshot (sorted keys); dict values sort too.
    """
    canonical = json.dumps(
        config_snapshot(config), sort_keys=True, separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


#: Sections that are instance operations, not driver thresholds: session
#: policy and serving limits protect the instance, so one user must not
#: retune them for themselves (a longer session or a bigger upload cap
#: is exactly the abuse shape). They stay on the instance TOML, changed
#: by the operator through the CLI ConfigStore path.
INSTANCE_ONLY_SECTIONS = frozenset({"auth", "api"})

_SECRET_MARKERS = ("api_key", "apikey", "token", "secret", "password",
                   "credential", "private_key")


def _reject_non_per_user_key(key: str) -> None:
    """Per-user config never stores secrets and never retunes instance
    operations (SPEC A68). Rejected loudly, before any lookup, so a
    secret-shaped key cannot even probe the schema."""
    lowered = key.lower()
    if any(marker in lowered for marker in _SECRET_MARKERS):
        raise ValueError(
            f"config key {key!r} looks like a secret; secrets are "
            "env-only and are never stored in per-user config"
        )
    section = key.partition(".")[0]
    if section in INSTANCE_ONLY_SECTIONS:
        raise ValueError(
            f"config section {section!r} is instance-operational and "
            "cannot be overridden per user; the operator changes it in "
            "the instance config"
        )


def describe_key(key: str) -> str | None:
    """The documented description of a dotted config key, if it exists."""
    section, _, field_name = key.partition(".")
    section_field = DriverDNAConfig.model_fields.get(section)
    if section_field is None or not field_name:
        return None
    section_cls = section_field.annotation
    field = section_cls.model_fields.get(field_name) if section_cls else None
    return None if field is None else field.description


def _render_toml_value(value) -> str:
    """Hand-rolled TOML rendering (no writer dependency; tomllib is read-only
    stdlib) for exactly the value shapes a DriverDNAConfig field can hold.
    Dicts render as inline tables with quoted keys - needed since dm-v2's
    consistency_unit_reference_cv keys (e.g. "% lap", "m/s^2") aren't valid
    bare TOML keys, and Python's repr() (the pre-dict fallback here) uses ':'
    and single quotes, neither valid TOML."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return f'"{value}"'
    if isinstance(value, dict):
        inner = ", ".join(
            f'"{k}" = {_render_toml_value(v)}' for k, v in value.items()
        )
        return "{" + inner + "}"
    return repr(value)


class ConfigStore:
    """The single write path for parameter changes — CLI or a confirmed chat
    proposal. Every change is validated against the typed schema and
    recorded in config_history: versioned and reversible. Nothing retunes
    a threshold silently.

    Two layers (SPEC A68, BUG-032b): the instance TOML at `path` is the
    defaults layer, written only by the operator/CLI path
    (`per_user=False`, the historical behaviour). With `per_user=True`
    (the served API and its chat), `current()` layers the calling
    user's `user_config_overrides` rows (keyed by `db.user_pk`) over
    the instance defaults, and `apply()` writes an override row for
    that user only — never the TOML, never another user's config. No
    override rows means the instance config exactly, byte-identical.
    """

    def __init__(self, path: Path, db, *, per_user: bool = False):
        self.path = Path(path)
        self.db = db
        self.per_user = per_user

    def current(self) -> DriverDNAConfig:
        instance = load_config(self.path)
        if not self.per_user:
            return instance
        rows = self.db.conn.execute(
            "SELECT key, value_json FROM user_config_overrides "
            "WHERE owner_user_pk=?",
            (self.db.user_pk,),
        ).fetchall()
        if not rows:
            return instance
        data = instance.model_dump()
        for row in rows:
            section, _, field_name = row["key"].partition(".")
            if section not in data or field_name not in data[section]:
                raise ValueError(
                    f"stored config override {row['key']!r} is not a "
                    "known config key; refusing to guess"
                )
            data[section][field_name] = json.loads(row["value_json"])
        return DriverDNAConfig.model_validate(data)

    def get(self, key: str):
        snapshot = config_snapshot(self.current())
        if key not in snapshot:
            raise KeyError(f"unknown config key: {key}")
        return snapshot[key]

    def propose(self, key: str, new_value) -> dict:
        """Validate and stage a change WITHOUT applying it."""
        if self.per_user:
            _reject_non_per_user_key(key)
        old_value = self.get(key)  # raises on unknown key
        self._validated_data(key, new_value)  # raises on type-invalid value
        return {"key": key, "old_value": old_value, "new_value": new_value,
                "description": describe_key(key)}

    def apply(self, proposal: dict, *, source: str, note: str | None = None) -> int:
        """Write a staged proposal through, plus its history row.

        Per-user: upsert this user's override row; the instance TOML
        and every other user are untouched. Instance/CLI: rewrite the
        TOML defaults, as before A68."""
        if self.per_user:
            _reject_non_per_user_key(proposal["key"])
            self._validated_data(proposal["key"], proposal["new_value"])
            with self.db.conn:
                self.db.conn.execute(
                    "INSERT INTO user_config_overrides "
                    "(owner_user_pk, key, value_json, updated_at) "
                    "VALUES (?, ?, ?, ?) "
                    "ON CONFLICT (owner_user_pk, key) DO UPDATE SET "
                    "value_json=excluded.value_json, "
                    "updated_at=excluded.updated_at",
                    (
                        self.db.user_pk, proposal["key"],
                        json.dumps(proposal["new_value"]),
                        datetime.now(UTC).isoformat(),
                    ),
                )
        else:
            data = self._validated_data(proposal["key"], proposal["new_value"])
            self._write_toml(data)
        return self.db.record_config_change(
            key=proposal["key"],
            old_value=str(proposal["old_value"]),
            new_value=str(proposal["new_value"]),
            source=source,
            note=note,
        )

    def revert(self, change_pk: int, *, note: str | None = None) -> int:
        """Apply a recorded change's old value back (as a new change).

        BUG-032a (SPEC.md A53): the lookup filters on
        `(change_pk, owner_user_pk)` — without the owner term any
        authenticated caller could revert any other user's change by
        guessing (or being given) a small integer, and would rewrite the
        instance's TOML in the process. `config_history` has carried
        `owner_user_pk` since migration 009; the write path always set
        it, only the read paths did not filter on it.

        A change belonging to another user is reported as absent (same
        `KeyError` shape as an unknown `change_pk`) so the endpoint does
        not confirm the change exists. The `handler at ui/api.py`
        translates that to HTTP 404, matching the shape a genuine unknown
        `change_pk` already used.
        """
        row = self.db.conn.execute(
            "SELECT * FROM config_history WHERE change_pk=? AND owner_user_pk=?",
            (change_pk, self.db.user_pk),
        ).fetchone()
        if row is None:
            raise KeyError(f"no config change #{change_pk}")
        current = self.get(row["key"])
        old_typed = self._coerce_like(row["key"], row["old_value"])
        proposal = {"key": row["key"], "old_value": current, "new_value": old_typed}
        return self.apply(
            proposal, source=row["source"],
            note=note or f"revert of change #{change_pk}",
        )

    def _coerce_like(self, key: str, text: str):
        current = self.get(key)
        if isinstance(current, bool):
            return text == "True"
        return type(current)(text)

    def _validated_data(self, key: str, new_value) -> dict:
        section, _, field_name = key.partition(".")
        config = self.current()
        data = config.model_dump()
        if section not in data or field_name not in data[section]:
            raise KeyError(f"unknown config key: {key}")
        data[section][field_name] = new_value
        DriverDNAConfig.model_validate(data)  # type/shape check, loud
        return data

    def _write_toml(self, data: dict) -> None:
        lines = []
        for section in sorted(data):
            lines.append(f"[{section}]")
            for field_name, value in sorted(data[section].items()):
                lines.append(f"{field_name} = {_render_toml_value(value)}")
            lines.append("")
        self.path.write_text("\n".join(lines))

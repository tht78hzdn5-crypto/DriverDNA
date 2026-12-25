"""Retrospective period measurement, slice 1 (issue #101, SPEC A70).

Measurement only, per docs/RETROSPECTIVE-DESIGN.md: pure aggregates and
deltas over stored-row-shaped records (laps + corner observations with
their detector/metric rows). Nothing driver-facing reads this yet; no
payload, ontology, scoring, or tendency number moves. A retrospective
claim ("this changed") additionally needs the evidence gates and
confounder surfacing the design doc names — this module computes the
numbers and the confounder facts, and refuses (None / insufficient)
where evidence is thin. It never claims causation: a delta between two
periods is a fact about two samples, and the confounders beside it say
what else differed between those samples.

Reference laps never enter: callers pass self laps only, the standing
rule. Pit-flagged laps (A66) are excluded from aggregates and counted,
never silently dropped. Undated laps are in no period.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Period:
    """A half-open date range [start, end), ISO dates (YYYY-MM-DD).

    Half-open so adjacent periods partition without double-counting the
    boundary day. Era/session/user-marked period definitions are design
    options (design doc); slice 1 implements calendar ranges only.
    """

    label: str
    start: str
    end: str


def assign_period(lap_date: str | None, period: Period) -> bool:
    """True when a dated lap falls in the period. Undated: no period."""
    if lap_date is None:
        return False
    return period.start <= lap_date[:10] < period.end


@dataclass(frozen=True)
class LapRow:
    """The stored lap fields a period aggregate needs (self laps only)."""

    lap_pk: int
    lap_date: str | None
    car: str
    track: str
    session_key: str | None
    pit_flagged: bool = False  # A66 quality flag on the stored lap


@dataclass(frozen=True)
class ObservationRow:
    """One corner observation with its detector/metric rows flattened."""

    lap_pk: int
    corner_class: str | None  # slow/medium/fast; None = unclassified
    detector_triggers: dict[str, bool] = field(default_factory=dict)
    metric_values: dict[str, float | None] = field(default_factory=dict)
    config_fingerprint: str | None = None  # A68; None = pre-A68 unknown
    min_speed_ms: float | None = None


@dataclass(frozen=True)
class Rate:
    n: int
    triggered: int
    rate: float  # triggered / n; only constructed when n > 0


@dataclass(frozen=True)
class Median:
    n: int
    median: float  # only constructed when n > 0


@dataclass(frozen=True)
class PeriodAggregate:
    label: str
    n_laps: int  # self, dated-or-not as passed, pit-flagged excluded
    n_pit_flagged_laps: int
    n_sessions: int  # distinct non-null session_keys among counted laps
    n_observations: int
    date_first: str | None
    date_last: str | None
    cohort_mix: dict[tuple[str, str], float]  # (car, track) -> lap share
    detector_rates: dict[str, Rate]
    metric_medians: dict[str, Median]
    min_speed_by_class: dict[str, Median]
    config_fingerprints: tuple[str, ...]  # distinct known, sorted
    n_unknown_fingerprint_obs: int


def period_aggregate(
    label: str,
    laps: list[LapRow],
    observations: list[ObservationRow],
) -> PeriodAggregate:
    """Aggregate one period's stored rows. Empty in, empty (not zero) out.

    Observations on pit-flagged laps are excluded with their lap; the
    caller is expected to pass only this period's laps, but observations
    naming an unpassed lap are ignored rather than trusted.
    """
    counted = [lap for lap in laps if not lap.pit_flagged]
    counted_pks = {lap.lap_pk for lap in counted}
    obs = [o for o in observations if o.lap_pk in counted_pks]
    dates = sorted(lap.lap_date[:10] for lap in counted if lap.lap_date)

    mix: dict[tuple[str, str], float] = {}
    if counted:
        for lap in counted:
            key = (lap.car, lap.track)
            mix[key] = mix.get(key, 0.0) + 1.0 / len(counted)

    det_n: dict[str, int] = {}
    det_hit: dict[str, int] = {}
    metric_vals: dict[str, list[float]] = {}
    class_speeds: dict[str, list[float]] = {}
    fingerprints: set[str] = set()
    n_unknown_fp = 0
    for o in obs:
        for slug, triggered in o.detector_triggers.items():
            det_n[slug] = det_n.get(slug, 0) + 1
            det_hit[slug] = det_hit.get(slug, 0) + (1 if triggered else 0)
        for name, value in o.metric_values.items():
            if value is not None:  # missing is missing, never zero
                metric_vals.setdefault(name, []).append(value)
        if o.corner_class is not None and o.min_speed_ms is not None:
            class_speeds.setdefault(o.corner_class, []).append(o.min_speed_ms)
        if o.config_fingerprint is None:
            n_unknown_fp += 1
        else:
            fingerprints.add(o.config_fingerprint)

    return PeriodAggregate(
        label=label,
        n_laps=len(counted),
        n_pit_flagged_laps=len(laps) - len(counted),
        n_sessions=len({lap.session_key for lap in counted if lap.session_key}),
        n_observations=len(obs),
        date_first=dates[0] if dates else None,
        date_last=dates[-1] if dates else None,
        cohort_mix=mix,
        detector_rates={
            slug: Rate(n=n, triggered=det_hit[slug], rate=det_hit[slug] / n)
            for slug, n in sorted(det_n.items())
        },
        metric_medians={
            name: Median(n=len(vals), median=statistics.median(vals))
            for name, vals in sorted(metric_vals.items())
        },
        min_speed_by_class={
            cls: Median(n=len(vals), median=statistics.median(vals))
            for cls, vals in sorted(class_speeds.items())
        },
        config_fingerprints=tuple(sorted(fingerprints)),
        n_unknown_fingerprint_obs=n_unknown_fp,
    )


@dataclass(frozen=True)
class PeriodComparison:
    """Deltas (later - earlier) plus the confounder facts beside them.

    ``sufficient`` False means at least one period fell below the
    caller's ``min_laps`` gate: deltas are empty and the reason names
    the thin period. The gate value is the caller's (config, once
    wired); slice 1 invents no default threshold.
    """

    earlier_label: str
    later_label: str
    sufficient: bool
    insufficient_reason: str | None
    detector_rate_deltas: dict[str, float]
    metric_median_deltas: dict[str, float]
    cohort_mix_shift: float | None  # total variation distance, 0..1
    confounders: tuple[str, ...]


def compare_periods(
    earlier: PeriodAggregate,
    later: PeriodAggregate,
    *,
    min_laps: int,
) -> PeriodComparison:
    thin = [
        agg.label for agg in (earlier, later) if agg.n_laps < min_laps
    ]
    if thin:
        return PeriodComparison(
            earlier_label=earlier.label,
            later_label=later.label,
            sufficient=False,
            insufficient_reason=(
                f"period(s) {', '.join(thin)} below min_laps={min_laps} "
                f"({earlier.label} n={earlier.n_laps}, "
                f"{later.label} n={later.n_laps})"
            ),
            detector_rate_deltas={},
            metric_median_deltas={},
            cohort_mix_shift=None,
            confounders=(),
        )

    keys = set(earlier.cohort_mix) | set(later.cohort_mix)
    shift = 0.5 * sum(
        abs(earlier.cohort_mix.get(k, 0.0) - later.cohort_mix.get(k, 0.0))
        for k in keys
    )

    confounders: list[str] = []
    if shift > 0.0:
        confounders.append("cohort_mix_changed")
    if earlier.config_fingerprints != later.config_fingerprints:
        confounders.append("config_fingerprint_changed")
    if earlier.n_unknown_fingerprint_obs or later.n_unknown_fingerprint_obs:
        confounders.append("config_fingerprint_unknown")
    if earlier.n_pit_flagged_laps or later.n_pit_flagged_laps:
        confounders.append("pit_flagged_laps_excluded")

    return PeriodComparison(
        earlier_label=earlier.label,
        later_label=later.label,
        sufficient=True,
        insufficient_reason=None,
        detector_rate_deltas={
            slug: later.detector_rates[slug].rate - rate.rate
            for slug, rate in earlier.detector_rates.items()
            if slug in later.detector_rates
        },
        metric_median_deltas={
            name: later.metric_medians[name].median - med.median
            for name, med in earlier.metric_medians.items()
            if name in later.metric_medians
        },
        cohort_mix_shift=shift,
        confounders=tuple(confounders),
    )

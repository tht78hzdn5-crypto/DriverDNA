"""Retrospective period measurement slice 1 (issue #101, SPEC A70).

Pure aggregates/deltas over stored-row-shaped records. No driver-facing
claim, no threshold judgement: insufficient evidence is None, confounders
are reported beside every delta, and nothing here reads the DB.
"""

from __future__ import annotations

from driverdna.coaching.retrospective import (
    LapRow,
    ObservationRow,
    Period,
    assign_period,
    compare_periods,
    period_aggregate,
)


def _lap(pk, date, car="GT4", track="Okayama", session="s1", pit=False):
    return LapRow(
        lap_pk=pk, lap_date=date, car=car, track=track,
        session_key=session, pit_flagged=pit,
    )


def _obs(lap_pk, corner_class="slow", detectors=(), metrics=(),
         fingerprint="fp1", min_speed=20.0):
    return ObservationRow(
        lap_pk=lap_pk, corner_class=corner_class,
        detector_triggers=dict(detectors), metric_values=dict(metrics),
        config_fingerprint=fingerprint, min_speed_ms=min_speed,
    )


def test_assign_period_half_open_and_undated():
    p = Period(label="dec", start="2026-12-01", end="2027-01-01")
    assert assign_period("2026-12-01", p) is True
    assert assign_period("2026-12-31", p) is True
    assert assign_period("2027-01-01", p) is False  # end exclusive
    assert assign_period("2026-11-30", p) is False
    assert assign_period(None, p) is False  # undated: in no period


def test_aggregate_counts_rates_and_mix():
    laps = [_lap(1, "2026-12-02"), _lap(2, "2026-12-03", session="s2"),
            _lap(3, "2026-12-03", pit=True)]
    obs = [
        _obs(1, detectors=[("coast-window", True)],
             metrics=[("brake_release_gap_s", 0.4)]),
        _obs(1, corner_class="fast", detectors=[("coast-window", False)],
             metrics=[("brake_release_gap_s", 0.2)], min_speed=45.0),
        _obs(2, detectors=[("coast-window", True)],
             metrics=[("brake_release_gap_s", None)]),
    ]
    agg = period_aggregate("dec", laps, obs)
    assert agg.n_laps == 2  # pit-flagged lap excluded, but counted below
    assert agg.n_pit_flagged_laps == 1
    assert agg.n_sessions == 2
    assert agg.n_observations == 3
    assert agg.date_first == "2026-12-02" and agg.date_last == "2026-12-03"
    assert agg.cohort_mix == {("GT4", "Okayama"): 1.0}
    rate = agg.detector_rates["coast-window"]
    assert rate.n == 3 and rate.triggered == 2
    assert abs(rate.rate - 2 / 3) < 1e-12
    # None metric values are missing data, not zeros.
    med = agg.metric_medians["brake_release_gap_s"]
    assert med.n == 2 and abs(med.median - 0.3) < 1e-12
    assert agg.min_speed_by_class["slow"].n == 2
    assert agg.min_speed_by_class["fast"].median == 45.0
    assert agg.config_fingerprints == ("fp1",)
    assert agg.n_unknown_fingerprint_obs == 0


def test_aggregate_empty_is_insufficient_not_zero():
    agg = period_aggregate("empty", [], [])
    assert agg.n_laps == 0 and agg.date_first is None
    assert agg.detector_rates == {} and agg.cohort_mix == {}


def test_compare_deltas_with_confounders():
    laps_a = [_lap(i, "2026-11-05") for i in range(1, 6)]
    laps_b = [_lap(i, "2026-12-05", track="Spa") for i in range(6, 11)]
    obs_a = [_obs(i, detectors=[("coast-window", True)]) for i in range(1, 6)]
    obs_b = [_obs(i, detectors=[("coast-window", False)],
                  fingerprint=None) for i in range(6, 11)]
    cmp = compare_periods(
        period_aggregate("nov", laps_a, obs_a),
        period_aggregate("dec", laps_b, obs_b),
        min_laps=5,
    )
    assert cmp.sufficient is True
    assert cmp.detector_rate_deltas["coast-window"] == -1.0
    # Mix changed entirely and fingerprints went unknown: surfaced, not hidden.
    assert cmp.cohort_mix_shift == 1.0
    assert "cohort_mix_changed" in cmp.confounders
    assert "config_fingerprint_unknown" in cmp.confounders


def test_compare_below_min_laps_is_none_not_a_delta():
    laps_a = [_lap(1, "2026-11-05")]
    laps_b = [_lap(i, "2026-12-05") for i in range(2, 8)]
    obs = [_obs(1, detectors=[("coast-window", True)])]
    cmp = compare_periods(
        period_aggregate("nov", laps_a, obs),
        period_aggregate("dec", laps_b, []),
        min_laps=5,
    )
    assert cmp.sufficient is False
    assert cmp.detector_rate_deltas == {}
    assert cmp.insufficient_reason is not None
    assert "nov" in cmp.insufficient_reason


def test_compare_same_mix_same_fingerprint_no_confounders():
    laps_a = [_lap(i, "2026-11-05") for i in range(1, 6)]
    laps_b = [_lap(i, "2026-12-05") for i in range(6, 11)]
    obs_a = [_obs(i, detectors=[("coast-window", True)]) for i in range(1, 6)]
    obs_b = [_obs(i, detectors=[("coast-window", True)]) for i in range(6, 11)]
    cmp = compare_periods(
        period_aggregate("nov", laps_a, obs_a),
        period_aggregate("dec", laps_b, obs_b),
        min_laps=5,
    )
    assert cmp.sufficient is True
    assert cmp.cohort_mix_shift == 0.0
    assert cmp.confounders == ()
    assert cmp.detector_rate_deltas["coast-window"] == 0.0

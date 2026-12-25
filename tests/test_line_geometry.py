"""Tranche 2 slice 1 (issue #100, SPEC A69): corner-context geometry.

Measurement only. These functions describe where a corner sits in the
lap and where its landmarks sit inside the corner; nothing here is a
coaching claim, a score, or a threshold. The design and the honesty
boundaries live in docs/LINE-GEOMETRY-DESIGN.md.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from driverdna.coaching.geometry import (
    apex_phase_fraction,
    corner_contexts,
    landmark_offset_pct,
)
from driverdna.config import DriverDNAConfig
from driverdna.corners.segmenter import segment_lap
from driverdna.ingest.parser import parse_lap

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_context_gaps_wrap_and_rank() -> None:
    ctx = corner_contexts([("C01", 0.10), ("C02", 0.30), ("C03", 0.90)])
    by_id = {c.corner_id: c for c in ctx}
    # Gap to next corner, circular in lap fraction.
    assert by_id["C01"].gap_to_next == pytest.approx(0.20)
    assert by_id["C02"].gap_to_next == pytest.approx(0.60)
    assert by_id["C03"].gap_to_next == pytest.approx(0.20)  # wraps past S/F
    assert by_id["C01"].gap_from_prev == pytest.approx(0.20)
    assert by_id["C02"].gap_from_prev == pytest.approx(0.20)
    assert by_id["C03"].gap_from_prev == pytest.approx(0.60)
    # The corner onto the longest run ranks first; ties break by ID so the
    # ordering is deterministic.
    assert by_id["C02"].exit_run_rank == 1
    assert by_id["C01"].exit_run_rank == 2
    assert by_id["C03"].exit_run_rank == 3
    assert by_id["C02"].is_longest_exit_run is True
    assert by_id["C01"].is_longest_exit_run is False


def test_context_single_corner_is_insufficient_not_zero() -> None:
    # One corner: the "gap to next" is the whole lap, which says nothing
    # about what follows. Report insufficient (None), never a number that
    # looks like a long straight.
    (only,) = corner_contexts([("C01", 0.5)])
    assert only.gap_to_next is None
    assert only.gap_from_prev is None
    assert only.exit_run_rank is None
    assert only.is_longest_exit_run is False


def test_context_empty_and_duplicate_positions() -> None:
    assert corner_contexts([]) == ()
    ctx = corner_contexts([("C01", 0.25), ("C02", 0.25)])
    # Coincident apexes (a map defect, e.g. BUG-057's spurious corner):
    # gap is a real measured zero, surfaced, not repaired.
    assert ctx[0].gap_to_next == pytest.approx(0.0)


def test_apex_phase_fraction() -> None:
    # Turn-in at 0.20, apex 0.23, exit 0.26: apex at the midpoint.
    assert apex_phase_fraction(0.20, 0.23, 0.26) == pytest.approx(0.5)
    # Late apex.
    assert apex_phase_fraction(0.20, 0.245, 0.26) == pytest.approx(0.75)
    # Wrap across start/finish (unwrapped coordinates may exceed 1).
    assert apex_phase_fraction(0.98, 1.01, 1.04) == pytest.approx(0.5)


def test_apex_phase_fraction_insufficient_cases() -> None:
    assert apex_phase_fraction(None, 0.23, 0.26) is None
    assert apex_phase_fraction(0.20, 0.23, None) is None
    # Degenerate window: no span, no fraction.
    assert apex_phase_fraction(0.23, 0.23, 0.23) is None
    # Apex outside the turn-in..exit window is a segmentation fact to
    # surface as insufficient, not a fraction outside [0, 1] to coach on.
    assert apex_phase_fraction(0.20, 0.19, 0.26) is None
    assert apex_phase_fraction(0.20, 0.27, 0.26) is None


def test_landmark_offset_pct_signed_and_wrapped() -> None:
    # Self apex 0.2% of a lap later than the reference apex.
    assert landmark_offset_pct(0.302, 0.300) == pytest.approx(0.2)
    assert landmark_offset_pct(0.298, 0.300) == pytest.approx(-0.2)
    # Across start/finish the short way round.
    assert landmark_offset_pct(0.001, 0.999) == pytest.approx(0.2)
    assert landmark_offset_pct(None, 0.3) is None
    assert landmark_offset_pct(0.3, None) is None


@pytest.mark.parametrize(
    "filename", ["Garage_61_RH11X7.csv", "Garage_61_HKWPXX.csv"]
)
def test_fixture_lap_contexts_partition_the_lap(filename: str) -> None:
    lap = parse_lap(FIXTURES_DIR / filename)
    spans = segment_lap(lap, DriverDNAConfig())
    assert len(spans) >= 2
    ctx = corner_contexts(
        [(f"C{i + 1:02d}", span.apex_lap_dist(lap)) for i, span in enumerate(spans)]
    )
    # Apex-to-apex gaps partition the lap exactly.
    assert sum(c.gap_to_next or 0.0 for c in ctx) == pytest.approx(1.0)
    assert sum(1 for c in ctx if c.is_longest_exit_run) == 1
    # Apex phase fractions on real segmentation are in [0, 1] or honestly
    # insufficient; never outside.
    for span in spans:
        lm = span.landmarks
        frac = apex_phase_fraction(
            float(lap.lap_dist[lm.turn_in]) if lm.turn_in is not None else None,
            float(lap.lap_dist[lm.apex]),
            float(lap.lap_dist[lm.exit]),
        )
        assert frac is None or 0.0 <= frac <= 1.0

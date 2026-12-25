"""Corner-context geometry measurements (Tranche 2 slice 1, issue #100).

Measurement only, per docs/LINE-GEOMETRY-DESIGN.md and SPEC.md A69:
these functions describe where a corner sits in the lap (what follows
it, what precedes it) and where landmarks sit inside a corner. They
produce no coaching claim, no score, and no threshold judgement, and
nothing in the payload, ontology, or tendency layer reads them yet.
Wiring any of this into driver-facing language requires the follow-up
slices in the design doc: a versioned principle, a deterministic
trigger, and thresholds validated against real traces.

All positions are lap-distance fractions. ``corner_contexts`` takes
apex positions modulo 1 (the frozen corner map's ``lap_dist``);
``apex_phase_fraction`` takes unwrapped positions from one lap, so a
corner crossing start/finish keeps a sane ordering.

Insufficient data returns None, never a plausible-looking number: a
single-corner map has no "what follows" to measure, and an apex
outside its turn-in..exit window is a segmentation fact, not a
fraction outside [0, 1] to coach on.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CornerContext:
    """One corner's place in the lap, from apex positions alone.

    Gaps are lap fractions between apexes, so they overstate the true
    straight (they include half of each corner) — a ranking signal for
    "which corner leads onto the longest run", not a straight length.
    The design doc names the window-based refinement as a follow-up.
    """

    corner_id: str
    apex_lap_dist: float  # modulo 1
    gap_to_next: float | None  # lap fraction to the next corner's apex
    gap_from_prev: float | None
    exit_run_rank: int | None  # 1 = longest gap_to_next; ties by corner_id
    is_longest_exit_run: bool


def corner_contexts(
    corners: list[tuple[str, float]],
) -> tuple[CornerContext, ...]:
    """Contexts for (corner_id, apex lap_dist) pairs, in input order.

    Input is expected in track order (the frozen map's order); gaps are
    computed circularly between consecutive entries. Fewer than two
    corners is insufficient data for every field.
    """
    n = len(corners)
    if n == 0:
        return ()
    if n == 1:
        corner_id, dist = corners[0]
        return (
            CornerContext(
                corner_id=corner_id,
                apex_lap_dist=dist % 1.0,
                gap_to_next=None,
                gap_from_prev=None,
                exit_run_rank=None,
                is_longest_exit_run=False,
            ),
        )
    gaps = [
        (corners[(i + 1) % n][1] - corners[i][1]) % 1.0 for i in range(n)
    ]
    # Rank by gap descending, corner_id ascending: deterministic ties.
    order = sorted(range(n), key=lambda i: (-gaps[i], corners[i][0]))
    ranks = {i: rank + 1 for rank, i in enumerate(order)}
    return tuple(
        CornerContext(
            corner_id=corner_id,
            apex_lap_dist=dist % 1.0,
            gap_to_next=gaps[i],
            gap_from_prev=gaps[i - 1],
            exit_run_rank=ranks[i],
            is_longest_exit_run=ranks[i] == 1,
        )
        for i, (corner_id, dist) in enumerate(corners)
    )


def apex_phase_fraction(
    turn_in_dist: float | None,
    apex_dist: float,
    exit_dist: float | None,
) -> float | None:
    """Where the apex sits between turn-in (0.0) and exit (1.0).

    Unwrapped lap-distance fractions from one lap. None when a landmark
    is missing, the window has no span, or the apex falls outside the
    window. This is a position description, not an early/late verdict:
    what fraction is *right* depends on corner shape the engine does
    not yet classify (design doc, candidate C2).
    """
    if turn_in_dist is None or exit_dist is None:
        return None
    span = exit_dist - turn_in_dist
    if span <= 0:
        return None
    fraction = (apex_dist - turn_in_dist) / span
    if not 0.0 <= fraction <= 1.0:
        return None
    return fraction


def landmark_offset_pct(
    self_dist: float | None, other_dist: float | None
) -> float | None:
    """Signed offset of a landmark vs another lap's, in % of lap.

    Positive means the self landmark sits later. Circular: the short
    way round start/finish. Used for apex/turn-in placement vs a
    reference or self-best lap; the comparison lap's provenance rules
    (reference never enters self history) are the caller's, per the
    design doc.
    """
    if self_dist is None or other_dist is None:
        return None
    delta = (self_dist - other_dist) % 1.0
    if delta > 0.5:
        delta -= 1.0
    return delta * 100.0

"""BUG-057 / issue #95: Hockenheim corner-map defects, synthetic shapes.

Three mechanisms, each reproduced from the Dec 2026 Hockenheim evidence:

1. A flat-out kink (Parabolika: steering activity, no brake, ~4 km/h speed
   range, ~0.9 s) segmented as a corner and was admitted to the map.
   A lift-only kink with a real speed drop (T7: no brake, ~17 km/h range)
   is a corner and must stay.
2. Mobil 1 -> Sachs -> Südkurve merged into one 21-31 s activity span
   (steering never released long enough to split), so Südkurve existed
   only as a secondary apex inside Sachs' observation and could never be
   admitted. A large speed recovery between apexes means the car left one
   corner and arrived at another: split there. A chicane's small recovery
   must not split.
3. Alternate segmentations of one complex (apex wandering >75 m match
   radius) accumulated as unmatched candidates and were admitted as
   duplicate identities (live map reached 25 corners). Admission must
   refuse a cluster that sits within the minimum separation of an
   existing corner; genuinely new geometry (Südkurve, ~250 m from Sachs)
   still admits.
"""

from __future__ import annotations

import numpy as np
import pytest

from driverdna.config import DriverDNAConfig
from driverdna.corners.segmenter import segment_lap
from driverdna.db import Database
from synth import CORNER_WINDOWS, TRACK_LAT, TRACK_LON, make_lap, ramp, track_lap
from synth import run_synthetic_lap as _run

CONFIG = DriverDNAConfig()
N = 3600


def _kink_lap(*, min_speed: float, brake_peak: float = 0.0):
    """One steering kink at 65 m/s; depth of the speed dip varies."""
    steering = np.zeros(N)
    steering[1700:1800] = 18.0
    speed = np.full(N, 65.0)
    ramp(speed, 1700, 1750, 65.0, min_speed)
    ramp(speed, 1750, 1800, min_speed, 65.0)
    brake = np.zeros(N)
    brake[1700:1750] = brake_peak
    return make_lap(
        N, speed=speed, brake=brake, steering_deg=steering,
        lat=TRACK_LAT.copy(), lon=TRACK_LON.copy(),
    )


def test_flat_out_kink_is_not_a_corner():
    # Parabolika shape: 65 -> 64 m/s (3.6 km/h range), no brake.
    assert segment_lap(_kink_lap(min_speed=64.0), CONFIG) == []


def test_lift_only_kink_with_speed_drop_is_a_corner():
    # T7 shape: 65 -> 60 m/s (18 km/h range), no brake.
    corners = segment_lap(_kink_lap(min_speed=60.0), CONFIG)
    assert len(corners) == 1


def test_braking_span_with_small_speed_range_is_a_corner():
    # Evidence is brake OR speed range: a braked span stays even when the
    # speed trace is nearly flat (e.g. braking into a downhill).
    corners = segment_lap(_kink_lap(min_speed=64.0, brake_peak=0.5), CONFIG)
    assert len(corners) == 1


def _complex_lap(*, recovery_speed: float):
    """Two dips in one continuous steering span (Sachs -> Südkurve shape).

    Apexes at samples 1000 and 1700 (11.7 s apart at 60 Hz, as measured),
    minima 23 and 25 m/s, intervening recovery to `recovery_speed`.
    """
    steering = np.zeros(N)
    steering[700:2000] = 25.0
    speed = np.full(N, 50.0)
    ramp(speed, 700, 1000, 50.0, 23.0)
    ramp(speed, 1000, 1350, 23.0, recovery_speed)
    ramp(speed, 1350, 1700, recovery_speed, 25.0)
    ramp(speed, 1700, 2000, 25.0, 50.0)
    brake = np.zeros(N)
    brake[700:950] = 0.8
    brake[1400:1650] = 0.8
    return make_lap(
        N, speed=speed, brake=brake, steering_deg=steering,
        lat=TRACK_LAT.copy(), lon=TRACK_LON.copy(),
    )


def test_merged_complex_splits_at_large_speed_recovery():
    corners = segment_lap(_complex_lap(recovery_speed=44.0), CONFIG)
    assert len(corners) == 2
    apexes = [c.landmarks.apex for c in corners]
    assert abs(apexes[0] - 1000) <= 10
    assert abs(apexes[1] - 1700) <= 10


def test_chicane_small_recovery_does_not_split():
    corners = segment_lap(_complex_lap(recovery_speed=28.0), CONFIG)
    assert len(corners) == 1
    assert len(corners[0].landmarks.apexes) == 2


@pytest.fixture()
def db():
    with Database.open(":memory:") as database:
        yield database


def test_admission_refuses_near_duplicate_of_existing_corner(db):
    # Extra window apex ~124 m from C02's apex: outside the 75 m match
    # radius (so it accumulates as a candidate) but inside the minimum
    # separation — an alternate segmentation of the same complex, not a
    # new corner. Three laps of it must not admit a duplicate identity.
    near = CORNER_WINDOWS + [(2100, 2250)]
    _run(db, track_lap(src="base.csv"))
    for i in range(3):
        result = _run(db, track_lap(windows=near, src=f"near{i}.csv"))
        assert result.admitted == []
    corners = db.conn.execute("SELECT COUNT(*) n FROM corners").fetchone()["n"]
    assert corners == len(CORNER_WINDOWS)


def test_admission_still_admits_genuinely_new_corner(db):
    # Südkurve shape: well separated from every existing corner.
    far = CORNER_WINDOWS + [(2200, 2350)]
    _run(db, track_lap(src="base.csv"))
    admitted = []
    for i in range(3):
        admitted = _run(db, track_lap(windows=far, src=f"far{i}.csv")).admitted
    assert admitted == ["C04"]

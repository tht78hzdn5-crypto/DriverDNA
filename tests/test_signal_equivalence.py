"""Numpy signal primitives vs scipy (issue #107 mobile spike, step 1).

The engine's only scipy uses were savgol_filter (signals.smooth) and
find_peaks (corner apex detection). Both now live in driverdna.signals as
numpy implementations so scipy leaves the runtime dependencies; scipy
stays in the dev extra purely as the reference oracle for these tests.
Tolerance: savgol outputs must agree to 1e-9 absolute plus 1e-11
relative (observed agreement at engine defaults, window 7 / polyorder 2
on fixture speeds, is ~1e-13; the relative term covers polynomial-fit
conditioning at extreme window/polyorder/magnitude combinations, and
the bound leaves room for BLAS variation across platforms without
letting a real divergence through).
find_peaks indices must match exactly.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from scipy.signal import find_peaks as scipy_find_peaks
from scipy.signal import savgol_filter as scipy_savgol

from driverdna.ingest.parser import parse_lap
from driverdna.signals import find_peaks, savgol_filter

FIXTURES = Path(__file__).parent / "fixtures"
SAVGOL_ATOL = 1e-9
SAVGOL_RTOL = 1e-11


def _synthetic_traces() -> list[np.ndarray]:
    rng = np.random.default_rng(20261224)
    traces = [
        rng.normal(size=7) * 10,
        rng.normal(size=8) * 10,
        rng.normal(size=50) * 10 + np.linspace(0, 5, 50),
        rng.normal(size=5000) * 3 + 40 + 20 * np.sin(np.linspace(0, 40, 5000)),
        np.zeros(100),
        np.full(100, 42.0),
        np.arange(200, dtype=np.float64) ** 1.5,
    ]
    return traces


def _fixture_speeds() -> list[np.ndarray]:
    speeds = []
    for path in sorted(FIXTURES.glob("*.csv")):
        lap = parse_lap(path)
        speeds.append(np.asarray(lap.speed, dtype=np.float64))
    assert speeds, "no fixture laps found"
    return speeds


@pytest.mark.parametrize(
    ("window", "polyorder"),
    [(3, 0), (3, 1), (5, 2), (7, 2), (7, 3), (9, 2), (11, 4), (21, 3), (31, 5)],
)
def test_savgol_matches_scipy_synthetic(window: int, polyorder: int) -> None:
    for trace in _synthetic_traces():
        if len(trace) < window:
            continue
        expected = scipy_savgol(trace, window, polyorder)
        actual = savgol_filter(trace, window, polyorder)
        assert np.allclose(actual, expected, atol=SAVGOL_ATOL, rtol=SAVGOL_RTOL)


@pytest.mark.parametrize(
    ("window", "polyorder"), [(5, 2), (7, 2), (7, 3), (15, 3)]
)
def test_savgol_matches_scipy_fixture_speeds(window: int, polyorder: int) -> None:
    for speed in _fixture_speeds():
        expected = scipy_savgol(speed, window, polyorder)
        actual = savgol_filter(speed, window, polyorder)
        assert np.allclose(actual, expected, atol=SAVGOL_ATOL, rtol=SAVGOL_RTOL)


def test_savgol_window_equals_length() -> None:
    trace = np.arange(7, dtype=np.float64) ** 2
    assert np.allclose(
        savgol_filter(trace, 7, 2), scipy_savgol(trace, 7, 2), atol=SAVGOL_ATOL, rtol=SAVGOL_RTOL
    )


def test_savgol_rejects_bad_parameters() -> None:
    trace = np.ones(20)
    with pytest.raises(ValueError):
        savgol_filter(trace, 6, 2)
    with pytest.raises(ValueError):
        savgol_filter(trace, 5, 5)
    with pytest.raises(ValueError):
        savgol_filter(trace, 25, 2)


def _peak_cases() -> list[np.ndarray]:
    rng = np.random.default_rng(7)
    cases = [
        np.array([0.0, 1.0, 0.0, 2.0, 0.0, 1.0, 0.0]),
        np.array([0.0, 2.0, 2.0, 2.0, 0.0, 1.0, 1.0, 0.0]),  # plateaus
        np.array([0.0, 3.0, 0.0, 3.0, 0.0]),  # equal-height tie
        np.array([5.0, 1.0, 2.0, 1.0, 5.0]),  # endpoints are not peaks
        np.zeros(50),
        np.linspace(0, 10, 100),  # monotonic: no peaks
        rng.normal(size=2000),
        40 + 20 * np.sin(np.linspace(0, 60, 3000)) + rng.normal(size=3000),
    ]
    # Quantized trace: many exact ties and plateaus, like pedal channels.
    cases.append(np.round(rng.normal(size=1500) * 2) / 2)
    return cases


@pytest.mark.parametrize("distance", [1, 5, 60, 120])
@pytest.mark.parametrize("prominence", [0.0, 0.5, 1.0, 3.0])
def test_find_peaks_matches_scipy_synthetic(
    distance: int, prominence: float
) -> None:
    for trace in _peak_cases():
        expected, _ = scipy_find_peaks(
            trace, distance=distance, prominence=prominence
        )
        actual = find_peaks(trace, distance=distance, prominence=prominence)
        assert actual.tolist() == expected.tolist()


@pytest.mark.parametrize("distance", [30, 60, 120])
@pytest.mark.parametrize("prominence", [0.5, 1.0, 2.0])
def test_find_peaks_matches_scipy_fixture_speeds(
    distance: int, prominence: float
) -> None:
    # The segmenter runs find_peaks on negated smoothed speed; cover both
    # signs over every fixture lap.
    for speed in _fixture_speeds():
        for trace in (speed, -speed):
            expected, _ = scipy_find_peaks(
                trace, distance=distance, prominence=prominence
            )
            actual = find_peaks(trace, distance=distance, prominence=prominence)
            assert actual.tolist() == expected.tolist()

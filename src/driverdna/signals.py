"""Shared numeric helpers for detection code (M1+).

Small, tested primitives so segmentation, metrics, and detectors share one
implementation of smoothing and run/mask logic instead of re-deriving them.
"""

from __future__ import annotations

import numpy as np

from driverdna.config import SmoothingConfig


def savgol_filter(x: np.ndarray, window: int, polyorder: int) -> np.ndarray:
    """Savitzky-Golay smoothing, numpy-only (issue #107 mobile spike).

    Matches ``scipy.signal.savgol_filter`` with its default ``mode="interp"``
    for the parameter shapes this engine uses: odd ``window`` greater than
    ``polyorder``, 1-D float input. Interior samples use the exact
    least-squares convolution coefficients; the ``window // 2`` samples at
    each edge come from evaluating the polynomial fitted to the first/last
    window, which is what scipy's interp mode does. Equivalence against
    scipy is pinned in tests/test_signal_equivalence.py; scipy is a
    dev-only dependency for that comparison, not a runtime one.
    """
    y = np.asarray(x, dtype=np.float64)
    if window % 2 == 0 or window < 1:
        raise ValueError("window must be a positive odd integer")
    if polyorder < 0 or polyorder >= window:
        raise ValueError("polyorder must be >= 0 and < window")
    if len(y) < window:
        raise ValueError("window must not exceed the input length")
    half = window // 2
    offsets = np.arange(-half, half + 1, dtype=np.float64)
    design = np.vander(offsets, polyorder + 1, increasing=True)
    coeffs = np.linalg.pinv(design)[0]
    out = np.empty_like(y)
    out[half : len(y) - half] = np.correlate(y, coeffs, mode="valid")
    if half:
        positions = np.arange(window, dtype=np.float64)
        left_fit = np.polyfit(positions, y[:window], polyorder)
        out[:half] = np.polyval(left_fit, positions[:half])
        right_fit = np.polyfit(positions, y[len(y) - window :], polyorder)
        out[len(y) - half :] = np.polyval(right_fit, positions[window - half :])
    return out


def _local_maxima(x: np.ndarray) -> list[int]:
    """Peak indices, plateau midpoints included, endpoints excluded.

    Mirrors scipy's ``_local_maxima_1d``: a plateau counts when both
    neighbouring samples are strictly smaller, and its midpoint (floor)
    is the peak index.
    """
    peaks: list[int] = []
    n = len(x)
    i = 1
    while i < n - 1:
        if x[i - 1] < x[i]:
            j = i
            while j + 1 < n and x[j + 1] == x[i]:
                j += 1
            if j < n - 1 and x[j + 1] < x[i]:
                peaks.append((i + j) // 2)
            i = j + 1
        else:
            i += 1
    return peaks


def _prominence(x: np.ndarray, peak: int) -> float:
    """Topographic prominence of one peak, scipy's definition.

    Extend left and right until a strictly higher sample or the array
    edge; the base on each side is the minimum over that span, and
    prominence is the peak height above the higher of the two bases.
    """
    height = x[peak]
    left_min = height
    i = peak - 1
    while i >= 0 and x[i] <= height:
        left_min = min(left_min, x[i])
        i -= 1
    right_min = height
    i = peak + 1
    while i < len(x) and x[i] <= height:
        right_min = min(right_min, x[i])
        i += 1
    return float(height - max(left_min, right_min))


def find_peaks(
    x: np.ndarray, *, distance: int, prominence: float
) -> np.ndarray:
    """Peak indices with distance and prominence filters, numpy-only.

    Matches ``scipy.signal.find_peaks(x, distance=..., prominence=...)``
    as used by the corner segmenter, including evaluation order: distance
    first (highest peaks win; a peak is dropped when a kept peak sits
    closer than ``distance`` samples), then prominence on the survivors.
    Equal-height distance ties follow scipy's own selection order
    (reversed ``np.argsort`` of peak heights), reproduced here so ties
    resolve identically; pinned in tests/test_signal_equivalence.py.
    """
    values = np.asarray(x, dtype=np.float64)
    if distance < 1:
        raise ValueError("distance must be >= 1")
    peaks = _local_maxima(values)
    if peaks:
        priority = np.argsort(values[peaks])
        order = [peaks[int(i)] for i in priority[::-1]]
        kept: list[int] = []
        for peak in order:
            if all(abs(peak - other) >= distance for other in kept):
                kept.append(peak)
        peaks = sorted(kept)
    return np.array(
        [p for p in peaks if _prominence(values, p) >= prominence],
        dtype=np.int64,
    )


def smooth(x: np.ndarray, cfg: SmoothingConfig) -> np.ndarray:
    """Savitzky-Golay smoothing, degrading gracefully on short arrays."""
    window = min(cfg.window_samples, len(x))
    if window % 2 == 0:
        window -= 1
    if window <= cfg.polyorder:
        return x.astype(np.float64, copy=True)
    return savgol_filter(x.astype(np.float64), window, cfg.polyorder)


def runs_of(mask: np.ndarray) -> list[tuple[int, int]]:
    """Contiguous True runs as half-open [start, end) index pairs."""
    if len(mask) == 0:
        return []
    padded = np.concatenate(([False], mask.astype(bool), [False]))
    edges = np.flatnonzero(np.diff(padded.astype(np.int8)))
    return [(int(edges[i]), int(edges[i + 1])) for i in range(0, len(edges), 2)]


def close_gaps(mask: np.ndarray, max_gap: int) -> np.ndarray:
    """Fill False gaps of at most max_gap samples between True runs."""
    out = mask.astype(bool).copy()
    spans = runs_of(out)
    for (_, prev_end), (next_start, _) in zip(spans, spans[1:], strict=False):
        if next_start - prev_end <= max_gap:
            out[prev_end:next_start] = True
    return out


def drop_short_runs(mask: np.ndarray, min_len: int) -> np.ndarray:
    """Remove True runs shorter than min_len samples."""
    out = mask.astype(bool).copy()
    for start, end in runs_of(out):
        if end - start < min_len:
            out[start:end] = False
    return out


def first_sustained_run(
    mask: np.ndarray, min_len: int, start: int = 0, end: int | None = None
) -> int | None:
    """Index where the first True run of at least min_len begins, in [start, end)."""
    end = len(mask) if end is None else end
    for run_start, run_end in runs_of(mask[start:end]):
        if run_end - run_start >= max(1, min_len):
            return start + run_start
    return None

"""M1 parser tests: real fixtures + synthetic malformed inputs."""

from pathlib import Path

import numpy as np
import pytest

from driverdna.ingest.contract import EXPECTED_HEADER, load_fixture_manifest
from driverdna.ingest.parser import FlagCode, ParseError, parse_garage61_filename, parse_lap

FIXTURES_DIR = Path(__file__).parent / "fixtures"
MANIFEST = load_fixture_manifest(FIXTURES_DIR)

parametrized = pytest.mark.parametrize(
    "entry", MANIFEST, ids=[e["lap_id"] for e in MANIFEST]
)


def write_csv(path: Path, n: int = 120, mutate=None) -> Path:
    """Write a minimal contract-shaped export (single wrap, clean values)."""
    ldp = [f"{v:.6f}" for v in np.linspace(0.001, 0.999, n - 1)] + ["0.0005"]
    cols: dict[str, list[str]] = {
        "Speed": ["30.0"] * n,
        "LapDistPct": ldp,
        "Lat": ["36.58"] * n,
        "Lon": ["-121.75"] * n,
        "Brake": ["0"] * n,
        "Throttle": ["0.5"] * n,
        "RPM": ["4000"] * n,
        "SteeringWheelAngle": ["0.1"] * n,
        "Gear": ["3"] * n,
        "Clutch": ["1"] * n,
        "ABSActive": ["false"] * n,
        "DRSActive": ["false"] * n,
        "LatAccel": ["0"] * n,
        "LongAccel": ["0"] * n,
        "VertAccel": ["9.8"] * n,
        "Yaw": ["0"] * n,
        "YawRate": ["0"] * n,
        "PositionType": ["3"] * n,
    }
    if mutate:
        mutate(cols)
    header = [c for c in EXPECTED_HEADER if c in cols]
    lines = [",".join(header)]
    length = len(next(iter(cols.values())))
    for i in range(length):
        lines.append(",".join(cols[c][i] for c in header))
    path.write_text("\n".join(lines) + "\n")
    return path


# --- Real fixtures ---------------------------------------------------------


@parametrized
def test_fixture_parses_clean(entry):
    lap = parse_lap(FIXTURES_DIR / entry["file"])
    assert lap.lap_id == entry["lap_id"]
    assert abs(lap.duration_s - entry["lap_time_s"]) < 0.005
    assert lap.n_samples == len(lap.speed) == len(lap.elapsed_s)
    # Only expected flag on the real files is clipped_pedal (when counts > 0).
    codes = {f.code for f in lap.quality_flags}
    assert codes <= {FlagCode.CLIPPED_PEDAL}


@parametrized
def test_fixture_pedals_clipped_and_flagged(entry):
    lap = parse_lap(FIXTURES_DIR / entry["file"])
    assert float(lap.throttle.min()) >= 0.0 and float(lap.throttle.max()) <= 1.0
    assert float(lap.brake.min()) >= 0.0 and float(lap.brake.max()) <= 1.0
    flag = lap.flag(FlagCode.CLIPPED_PEDAL)
    assert flag is not None, "both fixtures have pedal excursions"
    assert flag.detail == {
        "throttle_over": entry["throttle_over"],
        "throttle_under": entry["throttle_under"],
        "brake_over": entry["brake_over"],
        "brake_under": entry["brake_under"],
    }


@parametrized
def test_fixture_units_and_types(entry):
    lap = parse_lap(FIXTURES_DIR / entry["file"])
    # Steering converted to degrees: peaks range from ~150° up to ~430° at
    # slow hairpins (road-car wheel past a full turn). If radians hadn't been
    # converted the max would be single digits, failing the lower bound.
    assert 90 < float(np.abs(lap.steering_deg).max()) < 720
    assert lap.abs_active.dtype == np.bool_ and lap.drs_active.dtype == np.bool_
    assert not lap.drs_active.any()
    assert lap.gear.dtype == np.int64
    assert set(np.unique(lap.position_type)) <= {1, 2, 3, 4, 5}


@parametrized
def test_fixture_lap_dist_continuous(entry):
    lap = parse_lap(FIXTURES_DIR / entry["file"])
    # Unwrapped distance spans one full lap and never jumps backwards.
    assert abs((lap.lap_dist[-1] - lap.lap_dist[0]) - 1.0) < 0.01
    assert float(np.diff(lap.lap_dist).min()) > -0.01


# --- Synthetic faults ------------------------------------------------------


def test_clean_synthetic_has_no_flags(tmp_path):
    lap = parse_lap(write_csv(tmp_path / "Garage_61_SYNTH1.csv"))
    assert lap.quality_flags == []
    assert lap.lap_id == "SYNTH1"


def test_malformed_float_becomes_nan_and_flagged(tmp_path):
    def mutate(cols):
        cols["Speed"][5] = "abc"

    lap = parse_lap(write_csv(tmp_path / "Garage_61_BADF.csv", mutate=mutate))
    assert np.isnan(lap.speed[5])
    flag = lap.flag(FlagCode.MALFORMED_VALUES)
    assert flag is not None and flag.detail["counts"] == {"Speed": 1}


def test_malformed_bool_becomes_false_and_flagged(tmp_path):
    def mutate(cols):
        cols["ABSActive"][3] = "TRUE"  # contract booleans are lowercase

    lap = parse_lap(write_csv(tmp_path / "Garage_61_BADB.csv", mutate=mutate))
    assert not bool(lap.abs_active[3])
    flag = lap.flag(FlagCode.MALFORMED_VALUES)
    assert flag is not None and flag.detail["counts"] == {"ABSActive": 1}


def test_missing_channel_flagged_not_fatal(tmp_path):
    def mutate(cols):
        del cols["Clutch"]

    lap = parse_lap(write_csv(tmp_path / "Garage_61_NOCL.csv", mutate=mutate))
    flag = lap.flag(FlagCode.MISSING_CHANNEL)
    assert flag is not None and flag.detail["channels"] == ["Clutch"]
    assert np.isnan(lap.clutch).all()
    assert lap.flag(FlagCode.MALFORMED_VALUES) is None


def test_line_to_line_lap_is_clean(tmp_path):
    # A complete lap sampled exactly start/finish-line to line: 0 wraps, full
    # coverage. This is not a defect — it must parse clean (no wrap/coverage
    # flag), only the clip flag the synthetic pedals earn.
    def mutate(cols):
        n = len(cols["LapDistPct"])
        cols["LapDistPct"] = [f"{v:.6f}" for v in np.linspace(0.0, 1.0, n)]

    lap = parse_lap(write_csv(tmp_path / "Garage_61_LINE2LINE.csv", mutate=mutate))
    assert lap.flag(FlagCode.UNEXPECTED_WRAP_COUNT) is None
    assert lap.flag(FlagCode.INCOMPLETE_LAP) is None
    assert float(lap.lap_dist[0]) == 0.0 and float(lap.lap_dist[-1]) == 1.0


def test_partial_lap_flagged_incomplete(tmp_path):
    # A file covering only part of a lap (0 wraps but short span) must be
    # flagged, not silently accepted as complete.
    def mutate(cols):
        n = len(cols["LapDistPct"])
        cols["LapDistPct"] = [f"{v:.6f}" for v in np.linspace(0.25, 0.72, n)]

    lap = parse_lap(write_csv(tmp_path / "Garage_61_PARTIAL.csv", mutate=mutate))
    flag = lap.flag(FlagCode.INCOMPLETE_LAP)
    assert flag is not None and flag.detail["coverage"] < 0.5
    assert lap.flag(FlagCode.UNEXPECTED_WRAP_COUNT) is None


def test_multi_wrap_flagged_and_unwrapped(tmp_path):
    def mutate(cols):
        n = len(cols["LapDistPct"])
        third = n // 3
        seq = (
            list(np.linspace(0.4, 0.99, third))
            + list(np.linspace(0.0, 0.99, third))
            + list(np.linspace(0.0, 0.6, n - 2 * third))
        )
        cols["LapDistPct"] = [f"{v:.6f}" for v in seq]

    lap = parse_lap(write_csv(tmp_path / "Garage_61_MULTI.csv", mutate=mutate))
    flag = lap.flag(FlagCode.UNEXPECTED_WRAP_COUNT)
    assert flag is not None and flag.detail["observed"] == 2
    assert float(np.diff(lap.lap_dist).min()) > -0.01


def test_synthetic_pedal_clipping(tmp_path):
    def mutate(cols):
        cols["Throttle"][10] = "1.02"
        cols["Throttle"][11] = "-0.03"
        cols["Brake"][12] = "-0.5"

    lap = parse_lap(write_csv(tmp_path / "Garage_61_CLIP.csv", mutate=mutate))
    assert lap.throttle[10] == 1.0 and lap.throttle[11] == 0.0 and lap.brake[12] == 0.0
    flag = lap.flag(FlagCode.CLIPPED_PEDAL)
    assert flag is not None
    assert flag.detail == {
        "throttle_over": 1,
        "throttle_under": 1,
        "brake_over": 0,
        "brake_under": 1,
    }


def test_empty_file_raises(tmp_path):
    p = tmp_path / "Garage_61_EMPTY.csv"
    p.write_text("")
    with pytest.raises(ParseError):
        parse_lap(p)


def test_header_only_raises(tmp_path):
    p = tmp_path / "Garage_61_HDR.csv"
    p.write_text(",".join(EXPECTED_HEADER) + "\n")
    with pytest.raises(ParseError):
        parse_lap(p)


def test_foreign_filename_gives_no_lap_id(tmp_path):
    lap = parse_lap(write_csv(tmp_path / "someones-lap.csv"))
    assert lap.lap_id is None
    assert lap.flag(FlagCode.METADATA_FAILURE) is None


# --- newer Garage61 filename shape: Garage_61__<driver>__<car>__<track>__
# <laptime>__<id>.csv -- embeds car/track directly, unlike the older
# Garage_61_<ID>.csv form that carries only an opaque ID. -----------------


def test_new_filename_format_extracts_car_track_and_lap_id():
    detected = parse_garage61_filename(
        "Garage_61__Benjamin_Richards__Ford_Mustang_GT4__Summit_Point_Raceway__"
        "01.26.602__01KY31T54KGGQ351PDAMC7M6ER.csv"
    )
    assert detected == {
        "car": "Ford Mustang GT4",
        "track": "Summit Point Raceway",
        "lap_id": "01KY31T54KGGQ351PDAMC7M6ER",
    }


def test_new_filename_format_handles_re_download_suffix_with_space():
    """A browser re-download appends "(1)" before .csv. It is stripped before
    the fields are split, so it can never leak into lap_id — the copy then
    lands as a content-hash duplicate at import, which is the honest report."""
    detected = parse_garage61_filename(
        "Garage_61__Benjamin_Richards__Ford_Mustang_GT4__Summit_Point_Raceway__"
        "01.31.115__01KY31T54KGGQ351PDABVEREMJ1 (1).csv"
    )
    assert detected is not None
    assert detected["car"] == "Ford Mustang GT4"
    assert detected["lap_id"] == "01KY31T54KGGQ351PDABVEREMJ1"


def test_new_filename_format_handles_re_download_suffix_without_space():
    """Real evidence beats the assumption above: the owner's own Windows
    machine produced this exact shape (no space before the parenthesis) on a
    real re-download, 2026-07-26 — the space-separated form above was only
    ever assumed, never observed. Both are accepted since either could recur."""
    detected = parse_garage61_filename(
        "Garage_61__Benjamin_Richards__Ford_Mustang_GT4__Summit_Point_Raceway__"
        "01.31.115__01KY31T54KGGQ351PDABVEREMJ1(1).csv"
    )
    assert detected is not None
    assert detected["car"] == "Ford Mustang GT4"
    assert detected["lap_id"] == "01KY31T54KGGQ351PDABVEREMJ1"


def test_old_filename_format_not_matched_by_new_parser():
    assert parse_garage61_filename("Garage_61_HKWPXX.csv") is None


def test_unrelated_filename_not_matched():
    assert parse_garage61_filename("someones-lap.csv") is None


def test_parse_lap_uses_new_format_for_lap_id(tmp_path):
    dest = write_csv(
        tmp_path / (
            "Garage_61__Benjamin_Richards__Ford_Mustang_GT4__Summit_Point_Raceway__"
            "01.26.602__01KY31T54KGGQ351PDAMC7M6ER.csv"
        )
    )
    lap = parse_lap(dest)
    assert lap.lap_id == "01KY31T54KGGQ351PDAMC7M6ER"


# --- a second newer shape, observed 2026-07-26: the same five fields, but
# " - " delimited with literal spaces inside each field (SPEC.md A24). -----


HYPHEN_SHAPE = (
    "Garage 61 - Benjamin Richards - Ford Mustang GT4 - Summit Point Raceway - "
    "01.27.017 - 01KY31T54KGGQ351PDAGJDTZJM.csv"
)


def test_hyphen_filename_shape_extracts_car_track_and_lap_id():
    assert parse_garage61_filename(HYPHEN_SHAPE) == {
        "car": "Ford Mustang GT4",
        "track": "Summit Point Raceway",
        "lap_id": "01KY31T54KGGQ351PDAGJDTZJM",
    }


def test_both_filename_shapes_give_byte_identical_car_track():
    """car/track are cohort keys: the same lap spelled either way must produce
    the same strings, or one cohort silently splits into two. The underscore
    shape decodes _ to space; the hyphen shape's fields already carry spaces."""
    underscore = parse_garage61_filename(
        "Garage_61__Benjamin_Richards__Ford_Mustang_GT4__Summit_Point_Raceway__"
        "01.26.602__01KY31T54KGGQ351PDAMC7M6ER.csv"
    )
    hyphen = parse_garage61_filename(HYPHEN_SHAPE)
    assert underscore["car"] == hyphen["car"] == "Ford Mustang GT4"
    assert underscore["track"] == hyphen["track"] == "Summit Point Raceway"


def test_hyphen_filename_shape_handles_re_download_suffix_without_space():
    """The real, owner-reported failure (2026-07-26): a Windows re-download of
    this exact hyphen-shape filename came back with no space before the
    parenthesis, and `parse_garage61_filename` returned None for it — every
    committed test up to that point used the space-separated form, which was
    only ever assumed. Both forms are accepted now."""
    detected = parse_garage61_filename(HYPHEN_SHAPE.replace(".csv", "(1).csv"))
    assert detected is not None
    assert detected["car"] == "Ford Mustang GT4"
    assert detected["lap_id"] == "01KY31T54KGGQ351PDAGJDTZJM"


def test_hyphen_filename_shape_handles_re_download_suffix_with_space():
    detected = parse_garage61_filename(HYPHEN_SHAPE.replace(".csv", " (1).csv"))
    assert detected is not None
    assert detected["car"] == "Ford Mustang GT4"
    assert detected["lap_id"] == "01KY31T54KGGQ351PDAGJDTZJM"


def test_delimiter_inside_a_field_is_refused_never_a_guessed_cohort():
    """A surplus delimiter makes car-vs-track genuinely ambiguous, and the
    ambiguity would land in the cohort key — invisible if guessed wrong. The
    file is refused so the driver supplies --car/--track instead."""
    assert parse_garage61_filename(
        "Garage 61 - Ben - GR86 - Spa - Francorchamps - 01.27.017 - "
        "01KY31T54KGGQ351PDAGJDTZJM.csv"
    ) is None


def test_hyphen_shape_requires_every_field_to_be_stated():
    assert parse_garage61_filename("Garage 61 - HKWPXX.csv") is None
    # Five fields, but no laptime and no plausible id in the last two.
    assert parse_garage61_filename("Garage 61 - a - b - c - d - e.csv") is None


def test_parse_lap_uses_hyphen_shape_for_lap_id(tmp_path):
    lap = parse_lap(write_csv(tmp_path / HYPHEN_SHAPE))
    assert lap.lap_id == "01KY31T54KGGQ351PDAGJDTZJM"


def test_pit_lane_samples_flagged_with_location(tmp_path):
    # PositionType 1 = in pit lane, 2 = pit stop (docs/garage61-api.md).
    # A lap that starts in the pits must carry that evidence as a quality
    # flag on every ingest path, so the API `pitlane` field's meaning can
    # be settled against it (issue #103). Flagged, never dropped here.
    def mutate(cols):
        cols["PositionType"] = ["1"] * 10 + ["2"] * 5 + ["3"] * 105

    lap = parse_lap(write_csv(tmp_path / "Garage_61_PITSTART.csv", mutate=mutate))
    flag = lap.flag(FlagCode.PIT_LANE_SAMPLES)
    assert flag is not None
    assert flag.detail["pitlane_samples"] == 10
    assert flag.detail["pitstop_samples"] == 5
    assert flag.detail["first_lap_dist_pct"] < 0.2


def test_pit_at_lap_end_flagged_at_lap_end(tmp_path):
    # The rival reading of `pitlane`: pitted at the end, driving fine.
    # Location in the flag is what distinguishes the two readings.
    def mutate(cols):
        cols["PositionType"] = ["3"] * 110 + ["1"] * 10

    lap = parse_lap(write_csv(tmp_path / "Garage_61_PITEND.csv", mutate=mutate))
    flag = lap.flag(FlagCode.PIT_LANE_SAMPLES)
    assert flag is not None
    assert flag.detail["pitlane_samples"] == 10
    assert flag.detail["pitstop_samples"] == 0
    assert flag.detail["first_lap_dist_pct"] > 0.8


def test_clean_lap_has_no_pit_flag(tmp_path):
    lap = parse_lap(write_csv(tmp_path / "Garage_61_CLEAN.csv"))
    assert lap.flag(FlagCode.PIT_LANE_SAMPLES) is None

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from footprints import UTM, build_footprints, interpolate_track  # noqa: E402
from hurdat import parse_hurdat2  # noqa: E402
from loss import HURDAT_PATH, run, strongest_band  # noqa: E402

RADII = [f"r{kt}_{q}" for kt in (34, 50, 64) for q in ("ne", "se", "sw", "nw")]


def make_track(times, radius_values, lat=30.0, lon=-85.5):
    track = pd.DataFrame(
        {
            "time_utc": pd.to_datetime(times, utc=True),
            "lat": lat,
            "lon": lon,
        }
    )
    for col in RADII:
        track[col] = 0.0
    track["r34_ne"] = radius_values
    return track


def properties_at(points_lonlat):
    df = pd.DataFrame(
        {
            "property_id": [f"T{i}" for i in range(len(points_lonlat))],
            "lon": [p[0] for p in points_lonlat],
            "lat": [p[1] for p in points_lonlat],
        }
    )
    return gpd.GeoDataFrame(
        df, geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs="EPSG:4326"
    ).to_crs(UTM)


def test_no_interpolation_across_missing_radii():
    track = make_track(
        ["2020-01-01 00:00", "2020-01-01 06:00", "2020-01-01 12:00"],
        [10.0, np.nan, 40.0],
    )
    out = interpolate_track(track, step="3h").set_index("time_utc")["r34_ne"]
    assert out.iloc[0] == 10
    assert out.iloc[1:4].isna().all()
    assert out.iloc[4] == 40


def test_interpolation_between_valid_radii():
    track = make_track(["2020-01-01 00:00", "2020-01-01 06:00"], [10.0, 40.0])
    out = interpolate_track(track, step="3h")["r34_ne"]
    assert out.tolist() == [10, 25, 40]


def test_zero_radii_give_no_footprint():
    track = make_track(["2020-01-01 00:00"], [0.0])
    assert build_footprints(track).empty


def test_footprint_points_northeast():
    track = make_track(["2020-01-01 00:00"], [30.0])
    props = properties_at([(-85.3, 30.2), (-85.7, 29.8)])
    bands = strongest_band(props, build_footprints(track))
    assert bands.tolist() == [34, 0]


def test_strongest_band_wins_and_counts_once():
    track = make_track(["2020-01-01 00:00"], [60.0])
    track[["r50_ne", "r50_se", "r50_sw", "r50_nw"]] = 30.0
    track[["r64_ne", "r64_se", "r64_sw", "r64_nw"]] = 10.0
    props = properties_at([(-85.5, 30.01), (-85.0, 30.3), (-80.0, 25.0)])
    bands = strongest_band(props, build_footprints(track))
    assert bands.tolist() == [64, 34, 0]
    assert len(bands) == len(props)


def test_row_count_mismatch_raises(tmp_path):
    path = tmp_path / "bad.txt"
    path.write_text(
        "AL012020,                TEST,      2,\n"
        "20200101, 0000,  , TS, 25.0N,  80.0W,  40, 1000," + "    0," * 12 + " -999,\n"
    )
    with pytest.raises(ValueError, match="Row count mismatch"):
        parse_hurdat2(path)


@pytest.mark.skipif(not HURDAT_PATH.exists(), reason="HURDAT2 file not downloaded")
def test_michael_regression():
    results, _, _ = run(plot=False)
    assert len(results) == 100
    assert results["property_id"].is_unique
    assert (results["threshold_kt"] == 64).sum() == 88
    assert (results["threshold_kt"] == 50).sum() == 12
    assert results["gross_damage"].sum() == pytest.approx(6_749_400)
    assert results["insured_payout"].sum() == pytest.approx(6_013_200)

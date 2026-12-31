import geopandas as gpd
import numpy as np
import pandas as pd

from flrisk.paths import COUNTY_PATH

BAY_COUNTY_GEOID = "12005"


def load_county(geoid=BAY_COUNTY_GEOID, path=COUNTY_PATH):
    counties = gpd.read_file(path)
    county = counties[counties["GEOID"] == geoid]
    return county.to_crs(epsg=4326)


def make_properties(county, n=100, seed=42):
    rng = np.random.default_rng(seed)
    points = county.geometry.sample_points(n, rng=rng).explode(index_parts=False)
    value = rng.uniform(150_000, 600_000, n)

    df = pd.DataFrame(
        {
            "property_id": [f"P{i:03d}" for i in range(1, n + 1)],
            "lon": points.x.to_numpy(),
            "lat": points.y.to_numpy(),
            "replacement_value": value.round(-3),
        }
    )
    df["deductible"] = df["replacement_value"] * 0.02
    df["coverage_limit"] = df["replacement_value"]
    return df


def to_points(df, crs="EPSG:4326"):
    return gpd.GeoDataFrame(
        df, geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs="EPSG:4326"
    ).to_crs(crs)

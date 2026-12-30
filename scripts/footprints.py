import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

NM_TO_M = 1852
UTM = "EPSG:32616"
THRESHOLDS = (34, 50, 64)
QUADRANTS = {"ne": 0, "se": 90, "sw": 180, "nw": 270}


def interpolate_track(track, step="30min"):
    track = track.set_index("time_utc").sort_index()
    numeric = track.select_dtypes("number")
    times = pd.date_range(track.index.min(), track.index.max(), freq=step)
    full = numeric.reindex(numeric.index.union(times))
    full = full.interpolate(method="time", limit_area="inside")
    for col in numeric.columns:
        missing = numeric[col].isna().astype(float).reindex(full.index)
        unsupported = (missing.ffill() == 1) | (missing.bfill() == 1)
        full.loc[unsupported, col] = np.nan
    return full.rename_axis("time_utc").reset_index()


def quadrant_sector(x, y, radius_m, start_deg, n=16):
    angles = np.radians(np.linspace(start_deg, start_deg + 90, n))
    arc = [(x + radius_m * np.sin(a), y + radius_m * np.cos(a)) for a in angles]
    return Polygon([(x, y), *arc])


def build_footprints(track):
    points = gpd.GeoSeries(
        gpd.points_from_xy(track["lon"], track["lat"]), crs="EPSG:4326"
    ).to_crs(UTM)
    rows = []
    for (_, obs), center in zip(track.iterrows(), points):
        for kt in THRESHOLDS:
            sectors = [
                quadrant_sector(center.x, center.y, obs[f"r{kt}_{q}"] * NM_TO_M, deg)
                for q, deg in QUADRANTS.items()
                if obs[f"r{kt}_{q}"] > 0
            ]
            if sectors:
                rows.append(
                    {
                        "time_utc": obs["time_utc"],
                        "threshold_kt": kt,
                        "geometry": gpd.GeoSeries(sectors).union_all(),
                    }
                )
    columns = ["time_utc", "threshold_kt", "geometry"]
    return gpd.GeoDataFrame(rows, columns=columns, geometry="geometry", crs=UTM)

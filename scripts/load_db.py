import geopandas as gpd
from check_db import get_engine
from county import load_county
from footprints import build_footprints, interpolate_track
from hurdat import parse_hurdat2
from loss import HURDAT_PATH, STORM_ID, run
from sqlalchemy import text

SQL_CHECK = """
WITH bands AS (
    SELECT p.property_id, COALESCE(MAX(f.threshold_kt), 0) AS threshold_kt
    FROM properties p
    LEFT JOIN footprints f ON ST_Within(p.geometry, f.geometry)
    GROUP BY p.property_id
)
SELECT
    COUNT(*) FILTER (WHERE b.threshold_kt <> l.threshold_kt) AS band_mismatches,
    SUM(l.insured_payout) AS total_payout
FROM bands b
JOIN losses l USING (property_id)
"""


def points(df):
    return gpd.GeoDataFrame(
        df, geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs="EPSG:4326"
    )


def main():
    engine = get_engine()
    track = parse_hurdat2(HURDAT_PATH)
    track = track[track["storm_id"] == STORM_ID]
    footprints = build_footprints(interpolate_track(track)).to_crs("EPSG:4326")
    results = run()

    tables = {
        "counties": load_county()[["GEOID", "NAME", "geometry"]],
        "track_points": points(track),
        "footprints": footprints,
        "properties": points(
            results[
                [
                    "property_id",
                    "lon",
                    "lat",
                    "replacement_value",
                    "deductible",
                    "coverage_limit",
                ]
            ]
        ),
        "losses": results,
    }
    for name, df in tables.items():
        if isinstance(df, gpd.GeoDataFrame):
            df.to_postgis(name, engine, if_exists="replace", index=False)
        else:
            df.to_sql(name, engine, if_exists="replace", index=False)
        print(f"{name}: {len(df)} rows")

    with engine.begin() as conn:
        mismatches, total = conn.execute(text(SQL_CHECK)).one()
    print(f"SQL band mismatches: {mismatches}")
    print(f"SQL total insured payout: ${total:,.0f}")


if __name__ == "__main__":
    main()

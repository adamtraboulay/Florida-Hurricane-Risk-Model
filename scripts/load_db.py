import geopandas as gpd
from check_db import get_engine
from county import load_county
from loss import DAMAGE_CURVE, run
from sqlalchemy import text

SQL_CHECK = """
WITH bands AS (
    SELECT p.property_id, COALESCE(MAX(f.threshold_kt), 0) AS threshold_kt
    FROM properties p
    LEFT JOIN footprints f ON ST_Intersects(p.geometry, f.geometry)
    GROUP BY p.property_id
),
sql_losses AS (
    SELECT
        p.property_id,
        b.threshold_kt,
        p.replacement_value * d.damage_fraction AS gross_damage,
        LEAST(
            p.coverage_limit,
            GREATEST(0, p.replacement_value * d.damage_fraction - p.deductible)
        ) AS insured_payout
    FROM properties p
    JOIN bands b USING (property_id)
    JOIN damage_curve d USING (threshold_kt)
)
SELECT
    (SELECT COUNT(*) FROM properties) AS properties,
    COUNT(s.property_id) AS sql_rows,
    COUNT(l.property_id) AS python_rows,
    COUNT(*) FILTER (
        WHERE s.property_id IS NULL
        OR l.property_id IS NULL
        OR s.threshold_kt <> l.threshold_kt
        OR ABS(s.gross_damage - l.gross_damage) > 0.005
        OR ABS(s.insured_payout - l.insured_payout) > 0.005
    ) AS mismatches,
    SUM(s.gross_damage) AS sql_gross,
    SUM(s.insured_payout) AS sql_payout
FROM sql_losses s
FULL OUTER JOIN losses l USING (property_id)
"""

PROPERTY_COLUMNS = [
    "property_id",
    "lon",
    "lat",
    "replacement_value",
    "deductible",
    "coverage_limit",
]


def points(df):
    return gpd.GeoDataFrame(
        df, geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs="EPSG:4326"
    )


def main():
    results, footprints, track = run(plot=False)
    tables = {
        "counties": load_county()[["GEOID", "NAME", "geometry"]],
        "track_points": points(track),
        "footprints": footprints.to_crs("EPSG:4326"),
        "damage_curve": DAMAGE_CURVE,
        "properties": points(results[PROPERTY_COLUMNS]),
        "losses": results,
    }

    with get_engine().begin() as conn:
        for name, df in tables.items():
            if isinstance(df, gpd.GeoDataFrame):
                df.to_postgis(name, conn, if_exists="replace", index=False)
            else:
                df.to_sql(name, conn, if_exists="replace", index=False)
            print(f"{name}: {len(df)} rows")

        check = conn.execute(text(SQL_CHECK)).mappings().one()
        if check["mismatches"] or not (
            check["properties"] == check["sql_rows"] == check["python_rows"]
        ):
            raise ValueError(f"SQL and Python disagree: {dict(check)}")

    print(f"SQL and Python agree on all {check['properties']} properties")
    print(f"SQL gross damage:   ${check['sql_gross']:,.0f}")
    print(f"SQL insured payout: ${check['sql_payout']:,.0f}")


if __name__ == "__main__":
    main()

import os

import geopandas as gpd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

from flrisk.paths import ROOT

load_dotenv(ROOT / ".env")


def get_engine():
    url = URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", 5432)),
        database=os.environ["POSTGRES_DB"],
    )
    return create_engine(url)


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


def write_tables(conn, tables):
    for name, df in tables.items():
        if isinstance(df, gpd.GeoDataFrame):
            df.to_postgis(name, conn, if_exists="replace", index=False)
        else:
            df.to_sql(name, conn, if_exists="replace", index=False)


def verify_losses(conn):
    check = conn.execute(text(SQL_CHECK)).mappings().one()
    if check["mismatches"] or not (
        check["properties"] == check["sql_rows"] == check["python_rows"]
    ):
        raise ValueError(f"SQL and Python disagree: {dict(check)}")
    return check

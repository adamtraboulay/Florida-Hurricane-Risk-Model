from run_event import run

from flrisk.database import get_engine, verify_losses, write_tables
from flrisk.exposure import to_points
from flrisk.vulnerability import DAMAGE_CURVE

PROPERTY_COLUMNS = [
    "property_id",
    "lon",
    "lat",
    "replacement_value",
    "deductible",
    "coverage_limit",
]


def main():
    county, track, footprints, results = run(plot=False)
    tables = {
        "counties": county[["GEOID", "NAME", "geometry"]],
        "track_points": to_points(track),
        "footprints": footprints.to_crs("EPSG:4326"),
        "damage_curve": DAMAGE_CURVE,
        "properties": to_points(results[PROPERTY_COLUMNS]),
        "losses": results,
    }

    with get_engine().begin() as conn:
        write_tables(conn, tables)
        check = verify_losses(conn)

    for name, df in tables.items():
        print(f"{name}: {len(df)} rows")
    print(f"SQL and Python agree on all {check['properties']} properties")
    print(f"SQL gross damage:   ${check['sql_gross']:,.0f}")
    print(f"SQL insured payout: ${check['sql_payout']:,.0f}")


if __name__ == "__main__":
    main()

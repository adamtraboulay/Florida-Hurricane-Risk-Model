import sys

from sqlalchemy import text

from flrisk.database import get_engine


def main() -> int:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        pg = conn.execute(text("SHOW server_version")).scalar_one()
        postgis = conn.execute(text("SELECT PostGIS_Version()")).scalar_one()
    print(f"PostgreSQL {pg}")
    print(f"PostGIS    {postgis}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

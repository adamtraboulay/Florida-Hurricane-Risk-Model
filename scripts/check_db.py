"""Step 2 check: connect to PostgreSQL from Python and confirm PostGIS is enabled.

Usage:
    docker compose up -d
    .venv/bin/python scripts/check_db.py
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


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


def main() -> int:
    engine = get_engine()
    with engine.begin() as conn:
        # Idempotent: also done by db/init on first start, repeated here so the
        # check works against any database, not only the Docker one.
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        pg = conn.execute(text("SHOW server_version")).scalar_one()
        postgis = conn.execute(text("SELECT PostGIS_Version()")).scalar_one()
    print(f"PostgreSQL {pg}")
    print(f"PostGIS    {postgis}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

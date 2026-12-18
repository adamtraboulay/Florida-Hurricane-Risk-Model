import sys

import numpy as np
import pandas as pd

RADII_COLS = [f"r{kt}_{q}" for kt in (34, 50, 64) for q in ("ne", "se", "sw", "nw")]

DATA_COLS = (
    ["date", "time", "record_id", "status", "lat", "lon", "vmax_kt", "mslp_mb"]
    + RADII_COLS
    + ["rmw_nm"]
)

NUMERIC_COLS = ["vmax_kt", "mslp_mb"] + RADII_COLS + ["rmw_nm"]


def parse_latlon(value: str) -> float:
    """'30.0N' -> 30.0, '85.5W' -> -85.5. South and west are negative."""
    number, hemisphere = float(value[:-1]), value[-1]
    if hemisphere in ("N", "E"):
        return number
    if hemisphere in ("S", "W"):
        return -number
    raise ValueError(f"Unrecognised hemisphere in {value!r}")


def parse_hurdat2(path) -> pd.DataFrame:
    rows = []
    storm_id = name = None
    expected = {}

    with open(path) as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip().rstrip(",")
            if not line:
                continue
            fields = [x.strip() for x in line.split(",")]

            if fields[0][:2].isalpha():
                storm_id, name = fields[0], fields[1]
                expected[storm_id] = int(fields[2])
                continue
            values = fields[: len(DATA_COLS)]
            values += ["-999"] * (len(DATA_COLS) - len(values))
            row = dict(zip(DATA_COLS, values))
            row["storm_id"], row["name"], row["line_no"] = storm_id, name, line_no
            rows.append(row)

    df = pd.DataFrame(rows)

    df["time_utc"] = pd.to_datetime(
        df["date"] + df["time"], format="%Y%m%d%H%M", utc=True
    )
    df["lat"] = df["lat"].map(parse_latlon)
    df["lon"] = df["lon"].map(parse_latlon)

    for col in NUMERIC_COLS:
        df[col] = pd.to_numeric(df[col]).astype(float)
        df.loc[df[col] < 0, col] = np.nan
    counts = df.groupby("storm_id").size()
    bad = {
        s: (n, counts.get(s, 0)) for s, n in expected.items() if counts.get(s, 0) != n
    }
    if bad:
        raise ValueError(f"Row count mismatch (expected, got): {bad}")

    cols = [
        "storm_id",
        "name",
        "time_utc",
        "record_id",
        "status",
        "lat",
        "lon",
    ] + NUMERIC_COLS
    return df[cols]


if __name__ == "__main__":
    path = sys.argv[1]
    df = parse_hurdat2(path)
    if len(sys.argv) > 2:
        df = df[df["storm_id"] == sys.argv[2]]
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(df.shape)
    print(df.to_string(index=False))

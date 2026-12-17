from pathlib import Path

import numpy as np
import pandas as pd

from county import load_county

OUT_PATH = Path(__file__).parent.parent / "data" / "processed" / "properties.csv"
N = 100


def make_properties(seed=42):
    rng = np.random.default_rng(seed)
    bay = load_county()

    # random points inside the county, one per row
    points = bay.geometry.sample_points(N, rng=rng).explode(index_parts=False)

    # replacement values between $150,000 and $600,000
    value = rng.uniform(150_000, 600_000, N)

    df = pd.DataFrame({
        "property_id": [f"P{i:03d}" for i in range(1, N + 1)],
        "lon": points.x.to_numpy(),
        "lat": points.y.to_numpy(),
        "replacement_value": value.round(-3),
    })

    # simplified policy terms: 2% deductible, limit equal to replacement value
    df["deductible"] = df["replacement_value"] * 0.02
    df["coverage_limit"] = df["replacement_value"]
    return df


if __name__ == "__main__":
    df = make_properties()
    df.to_csv(OUT_PATH, index=False)
    print(df.head())
    print("rows:", len(df))
    print("duplicate IDs:", df["property_id"].duplicated().sum())

import argparse

import pandas as pd

from flrisk.hurdat import parse_hurdat2
from flrisk.paths import HURDAT_PATH


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("storm_id", nargs="?")
    parser.add_argument("--path", default=HURDAT_PATH)
    args = parser.parse_args()

    df = parse_hurdat2(args.path)
    if args.storm_id:
        df = df[df["storm_id"] == args.storm_id]
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(df.shape)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()

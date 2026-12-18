from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point

ZIP_PATH = Path(__file__).parent.parent / "data" / "raw" / "cb_2024_us_county_500k.zip"


def load_county():
    counties = gpd.read_file(ZIP_PATH)
    bay = counties[counties["GEOID"] == "12005"]
    bay = bay.to_crs(epsg=4326)
    return bay


if __name__ == "__main__":
    bay = load_county()
    print(bay["NAME"].iloc[0])
    print(bay.crs)
    print(bay.total_bounds)
    panama_city = Point(-85.66, 30.16)  # longitude, latitude
    print(bay.geometry.iloc[0].contains(panama_city))

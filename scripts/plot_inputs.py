from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from county import load_county
from hurdat import parse_hurdat2
from properties import make_properties

ROOT = Path(__file__).parent.parent
HURDAT_PATH = ROOT / "data" / "raw" / "hurdat2-1851-2025-092326.txt"
OUT_PATH = ROOT / "data" / "processed" / "inputs_map.png"
STORM_ID = "AL142018"


def main():
    bay = load_county()
    props = make_properties()
    track = parse_hurdat2(HURDAT_PATH)
    track = track[track["storm_id"] == STORM_ID]

    props_gdf = gpd.GeoDataFrame(
        props, geometry=gpd.points_from_xy(props["lon"], props["lat"]), crs="EPSG:4326"
    )

    print("duplicate property IDs:", props["property_id"].duplicated().sum())
    print("properties outside county:", (~props_gdf.within(bay.geometry.iloc[0])).sum())
    print("track rows:", len(track))
    print("missing radii per column:")
    print(track.filter(regex=r"^r(34|50|64)_").isna().sum().to_string())

    fig, ax = plt.subplots(figsize=(8, 8))
    bay.plot(ax=ax, color="lightgrey", edgecolor="black")
    props_gdf.plot(ax=ax, color="tab:blue", markersize=12, label="Properties")
    ax.plot(
        track["lon"], track["lat"], color="tab:red", marker="o", label="Michael track"
    )

    landfall = track[track["record_id"] == "L"]
    ax.scatter(
        landfall["lon"],
        landfall["lat"],
        color="black",
        marker="*",
        s=200,
        zorder=5,
        label="Landfall",
    )

    minx, miny, maxx, maxy = bay.total_bounds
    ax.set_xlim(minx - 0.6, maxx + 0.6)
    ax.set_ylim(miny - 0.8, maxy + 0.6)

    ax.set_title("Hurricane Michael (2018), Bay County, FL, and synthetic properties")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend()
    fig.savefig(OUT_PATH, dpi=150, bbox_inches="tight")
    print("saved", OUT_PATH)


if __name__ == "__main__":
    main()

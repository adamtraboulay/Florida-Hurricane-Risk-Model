from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from county import load_county
from footprints import UTM, build_footprints, interpolate_track
from hurdat import parse_hurdat2
from properties import make_properties

ROOT = Path(__file__).parent.parent
HURDAT_PATH = ROOT / "data" / "raw" / "hurdat2-1851-2025-092326.txt"
OUT_DIR = ROOT / "data" / "processed"
STORM_ID = "AL142018"

DAMAGE_CURVE = pd.DataFrame(
    {
        "wind_band": ["below 34 kt", "34-49 kt", "50-63 kt", "64+ kt"],
        "threshold_kt": [0, 34, 50, 64],
        "representative_kt": [0, 42, 57, 90],
        "damage_fraction": [0.0, 0.01, 0.05, 0.20],
    }
)


def insured_payout(gross, deductible, limit):
    return (gross - deductible).clip(lower=0).clip(upper=limit)


def strongest_band(props_utm, footprints):
    hits = gpd.sjoin(props_utm, footprints, predicate="intersects")
    band = hits.groupby("property_id")["threshold_kt"].max()
    return props_utm["property_id"].map(band).fillna(0).astype(int)


def run(plot=True):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bay = load_county()
    props = make_properties()
    track = parse_hurdat2(HURDAT_PATH)
    track = track[track["storm_id"] == STORM_ID]
    fine_track = interpolate_track(track)
    footprints = build_footprints(fine_track)

    props_utm = gpd.GeoDataFrame(
        props, geometry=gpd.points_from_xy(props["lon"], props["lat"]), crs="EPSG:4326"
    ).to_crs(UTM)
    props["threshold_kt"] = strongest_band(props_utm, footprints)

    results = props.merge(DAMAGE_CURVE, on="threshold_kt", how="left")
    results["gross_damage"] = results["replacement_value"] * results["damage_fraction"]
    results["insured_payout"] = insured_payout(
        results["gross_damage"], results["deductible"], results["coverage_limit"]
    )
    results.to_csv(OUT_DIR / "michael_losses.csv", index=False)

    print(results["wind_band"].value_counts().reindex(DAMAGE_CURVE["wind_band"]))
    print(f"Total gross damage:   ${results['gross_damage'].sum():,.0f}")
    print(f"Total insured payout: ${results['insured_payout'].sum():,.0f}")

    if plot:
        plot_map(bay, track, footprints, results)
    return results, footprints, track


def plot_map(bay, track, footprints, results):
    fig, ax = plt.subplots(figsize=(9, 9))
    colors = {34: "#fde68a", 50: "#f59e0b", 64: "#b91c1c"}
    swaths = footprints.dissolve(by="threshold_kt").to_crs("EPSG:4326")
    for kt, color in colors.items():
        if kt not in swaths.index:
            continue
        swaths.loc[[kt]].plot(ax=ax, color=color, alpha=0.6, label=f"{kt}+ kt swath")
    bay.boundary.plot(ax=ax, color="black", linewidth=1.2)
    ax.plot(track["lon"], track["lat"], color="black", marker="o", markersize=3)

    pts = gpd.GeoDataFrame(
        results,
        geometry=gpd.points_from_xy(results["lon"], results["lat"]),
        crs="EPSG:4326",
    )
    pts.plot(
        ax=ax,
        column="insured_payout",
        cmap="Blues",
        edgecolor="black",
        markersize=25,
        legend=True,
        legend_kwds={"label": "Insured payout (USD)", "shrink": 0.6},
    )

    minx, miny, maxx, maxy = bay.total_bounds
    ax.set_xlim(minx - 0.8, maxx + 0.8)
    ax.set_ylim(miny - 0.8, maxy + 0.6)
    ax.set_title(
        "Hurricane Michael (2018): wind swaths and modeled payouts, Bay County"
    )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=c, alpha=0.6) for c in colors.values()
        ],
        labels=[f"{kt}+ kt winds" for kt in colors],
        loc="upper left",
    )
    fig.savefig(OUT_DIR / "michael_loss_map.png", dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    run()

import matplotlib.pyplot as plt

from flrisk.exposure import to_points


def plot_inputs(county, track, properties, out_path, title):
    fig, ax = plt.subplots(figsize=(8, 8))
    county.plot(ax=ax, color="lightgrey", edgecolor="black")
    to_points(properties).plot(
        ax=ax, color="tab:blue", markersize=12, label="Properties"
    )
    ax.plot(
        track["lon"], track["lat"], color="tab:red", marker="o", label="Storm track"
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

    minx, miny, maxx, maxy = county.total_bounds
    ax.set_xlim(minx - 0.6, maxx + 0.6)
    ax.set_ylim(miny - 0.8, maxy + 0.6)

    ax.set_title(title)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")


def plot_loss_map(county, track, footprints, results, out_path, title):
    fig, ax = plt.subplots(figsize=(9, 9))
    colors = {34: "#fde68a", 50: "#f59e0b", 64: "#b91c1c"}
    swaths = footprints.dissolve(by="threshold_kt").to_crs("EPSG:4326")
    for kt, color in colors.items():
        if kt not in swaths.index:
            continue
        swaths.loc[[kt]].plot(ax=ax, color=color, alpha=0.6, label=f"{kt}+ kt swath")
    county.boundary.plot(ax=ax, color="black", linewidth=1.2)
    ax.plot(track["lon"], track["lat"], color="black", marker="o", markersize=3)

    to_points(results).plot(
        ax=ax,
        column="insured_payout",
        cmap="Blues",
        edgecolor="black",
        markersize=25,
        legend=True,
        legend_kwds={"label": "Insured payout (USD)", "shrink": 0.6},
    )

    minx, miny, maxx, maxy = county.total_bounds
    ax.set_xlim(minx - 0.8, maxx + 0.8)
    ax.set_ylim(miny - 0.8, maxy + 0.6)
    ax.set_title(title)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=c, alpha=0.6) for c in colors.values()
        ],
        labels=[f"{kt}+ kt winds" for kt in colors],
        loc="upper left",
    )
    fig.savefig(out_path, dpi=150, bbox_inches="tight")

import argparse

from flrisk.event import event_losses
from flrisk.exposure import load_county, make_properties
from flrisk.hurdat import load_storm
from flrisk.paths import PROCESSED_DIR
from flrisk.plotting import plot_inputs, plot_loss_map
from flrisk.vulnerability import DAMAGE_CURVE


def run(storm_id="AL142018", plot=True):
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    county = load_county()
    properties = make_properties(county)
    track = load_storm(storm_id)
    results, footprints = event_losses(track, properties)
    results.to_csv(PROCESSED_DIR / f"{storm_id}_losses.csv", index=False)

    if plot:
        name = f"{track['name'].iloc[0].title()} ({storm_id})"
        plot_inputs(
            county,
            track,
            properties,
            PROCESSED_DIR / f"{storm_id}_inputs_map.png",
            f"{name}, Bay County, FL, and synthetic properties",
        )
        plot_loss_map(
            county,
            track,
            footprints,
            results,
            PROCESSED_DIR / f"{storm_id}_loss_map.png",
            f"{name}: wind swaths and modeled payouts, Bay County",
        )
    return county, track, footprints, results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("storm_id", nargs="?", default="AL142018")
    args = parser.parse_args()
    _, _, _, results = run(args.storm_id)
    print(results["wind_band"].value_counts().reindex(DAMAGE_CURVE["wind_band"]))
    print(f"Total gross damage:   ${results['gross_damage'].sum():,.0f}")
    print(f"Total insured payout: ${results['insured_payout'].sum():,.0f}")


if __name__ == "__main__":
    main()

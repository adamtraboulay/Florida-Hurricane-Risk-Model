import geopandas as gpd

from flrisk.exposure import to_points
from flrisk.financial import apply_policy_terms
from flrisk.footprints import UTM, build_footprints, interpolate_track
from flrisk.vulnerability import apply_damage_curve


def strongest_band(props_utm, footprints):
    hits = gpd.sjoin(props_utm, footprints, predicate="intersects")
    band = hits.groupby("property_id")["threshold_kt"].max()
    return props_utm["property_id"].map(band).fillna(0).astype(int)


def event_losses(track, properties):
    footprints = build_footprints(interpolate_track(track))
    props = properties.copy()
    props["threshold_kt"] = strongest_band(to_points(props, UTM), footprints)
    results = apply_policy_terms(apply_damage_curve(props))
    return results, footprints

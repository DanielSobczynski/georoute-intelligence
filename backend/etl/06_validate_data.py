from pathlib import Path
import json

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox


ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data/processed"
REPORTS = ROOT / "data/reports"

REPORTS.mkdir(parents=True, exist_ok=True)

report = {
    "checks": {},
    "network": {},
    "coverage": {},
    "sensitivity_analysis": []
}


def check(name, condition):

    passed = bool(condition)

    report["checks"][name] = passed

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {name}")


# Load datasets
print("Loading datasets...", flush=True)

G = ox.io.load_graphml(
    DATA / "road_network.graphml"
)

demand = gpd.read_file(
    DATA / "demand_points_snapped.gpkg"
)

original_demand = gpd.read_file(
    DATA / "demand_points.gpkg"
)

poi = gpd.read_file(
    DATA / "poi_snapped.gpkg"
)

competitors = poi.loc[
    poi["category"] == "fitness_centre"
].copy()

study_area = gpd.read_file(
    DATA / "study_area.gpkg"
).to_crs(4326)


# 1. Road network validation
print("\n--- Network validation ---")

check("Graph is directed", G.is_directed())
check("Graph is multigraph", G.is_multigraph())
check("Graph is not empty", G.number_of_nodes() > 0)

node_ids = set(G.nodes)

invalid_edges = 0

for u, v, key, attributes in G.edges(
    keys=True,
    data=True
):

    for field in [
        "length",
        "speed_kph",
        "travel_time"
    ]:

        value = attributes.get(field)

        if (
            value is None
            or not np.isfinite(value)
            or value <= 0
        ):
            invalid_edges += 1
            break

check(
    "All edges have valid travel costs",
    invalid_edges == 0
)


# 2. Network connectivity
print("\n--- Network connectivity ---")

weak_components = list(
    nx.weakly_connected_components(G)
)

strong_components = list(
    nx.strongly_connected_components(G)
)

largest_wcc = max(weak_components, key=len)
largest_scc = max(strong_components, key=len)

node_count = G.number_of_nodes()

report["network"] = {
    "nodes": node_count,
    "edges": G.number_of_edges(),
    "invalid_edges": invalid_edges,
    "weak_components": len(weak_components),
    "strong_components": len(strong_components),
    "largest_wcc_nodes": len(largest_wcc),
    "largest_scc_nodes": len(largest_scc),
    "largest_wcc_pct":
        len(largest_wcc) / node_count * 100,
    "largest_scc_pct":
        len(largest_scc) / node_count * 100
}

for key, value in report["network"].items():
    print(f"{key}: {value}")


# 3. Geometry and identifier validation
print("\n--- Spatial data validation ---")

for name, frame, id_field in [
    ("Demand", demand, "demand_id"),
    ("POI", poi, "poi_id")
]:

    check(
        f"{name}: unique IDs",
        frame[id_field].notna().all()
        and frame[id_field].is_unique
    )

    check(
        f"{name}: valid point geometries",
        frame.geometry.notna().all()
        and frame.geometry.is_valid.all()
        and not frame.geometry.is_empty.any()
        and frame.geom_type.eq("Point").all()
    )

    check(
        f"{name}: valid CRS",
        frame.crs is not None
        and frame.crs.to_epsg() == 4326
    )

    matched_ids = set(
        frame["node_id"].dropna().astype("int64")
    )

    check(
        f"{name}: valid node references",
        matched_ids.issubset(node_ids)
    )

    check(
        f"{name}: valid snapping distances",
        np.isfinite(frame["snap_distance_m"]).all()
        and (frame["snap_distance_m"] >= 0).all()
    )

    check(
        f"{name}: consistent snapping status",
        (
            frame["node_id"].notna()
            == frame["snap_status"].eq("matched")
        ).all()
        and frame["snap_status"].isin(
            ["matched", "unmatched"]
        ).all()
    )


# 4. Population integrity
print("\n--- Population validation ---")

total_population = int(
    demand["population"].sum()
)

check(
    "Population values are non-negative",
    demand["population"].notna().all()
    and (demand["population"] >= 0).all()
)

check(
    "Population preserved during snapping",
    original_demand.set_index("demand_id")[
        "population"
    ].sort_index().equals(
        demand.set_index("demand_id")[
            "population"
        ].sort_index()
    )
)

matched_population = int(
    demand.loc[
        demand["node_id"].notna(),
        "population"
    ].sum()
)

wcc_population = int(
    demand.loc[
        demand["node_id"].isin(largest_wcc),
        "population"
    ].sum()
)

scc_population = int(
    demand.loc[
        demand["node_id"].isin(largest_scc),
        "population"
    ].sum()
)


# 5. Coverage within Krakow
city_geometry = study_area.geometry.union_all()

city_demand = demand.loc[
    demand.geometry.intersects(city_geometry)
]

city_population = int(
    city_demand["population"].sum()
)

city_matched_population = int(
    city_demand.loc[
        city_demand["node_id"].notna(),
        "population"
    ].sum()
)

report["coverage"] = {
    "total_population": total_population,
    "matched_population": matched_population,
    "population_coverage_pct":
        matched_population / total_population * 100,
    "demand_match_rate_pct":
        demand["node_id"].notna().mean() * 100,
    "poi_match_rate_pct":
        poi["node_id"].notna().mean() * 100,
    "competitor_match_rate_pct":
        competitors["node_id"].notna().mean() * 100,
    "population_in_largest_wcc_pct":
        wcc_population / total_population * 100,
    "population_in_largest_scc_pct":
        scc_population / total_population * 100,
    "krakow_population": city_population,
    "krakow_population_coverage_pct":
        city_matched_population / city_population * 100
}

print("\n--- Coverage statistics ---")

for key, value in report["coverage"].items():
    print(f"{key}: {value:,.2f}")


# 6. Snapping sensitivity analysis
print("\n--- Snapping sensitivity analysis ---")

print(
    f"{'Tolerance':>12}"
    f"{'Demand %':>12}"
    f"{'Population %':>15}"
    f"{'POI %':>12}"
)

for tolerance in [100, 150, 200, 250, 300, 400, 500]:

    mask = demand["snap_distance_m"] <= tolerance

    demand_rate = mask.mean() * 100

    population_rate = (
        demand.loc[mask, "population"].sum()
        / total_population * 100
    )

    poi_rate = (
        poi["snap_distance_m"] <= tolerance
    ).mean() * 100

    report["sensitivity_analysis"].append({
        "tolerance_m": tolerance,
        "demand_match_rate_pct": float(demand_rate),
        "population_coverage_pct": float(population_rate),
        "poi_match_rate_pct": float(poi_rate)
    })

    print(
        f"{tolerance:>10} m"
        f"{demand_rate:>11.2f}%"
        f"{population_rate:>14.2f}%"
        f"{poi_rate:>11.2f}%"
    )


# 7. Proposed coverage targets
print("\n--- Coverage targets ---")

targets = {
    "population_coverage_pct": 95,
    "demand_match_rate_pct": 90,
    "poi_match_rate_pct": 90,
    "competitor_match_rate_pct": 95
}

report["coverage_targets"] = {}

for metric, target in targets.items():

    actual = report["coverage"][metric]
    passed = bool(actual >= target)

    report["coverage_targets"][metric] = {
        "target": target,
        "actual": float(actual),
        "passed": passed
    }

    status = "PASS" if passed else "WARNING"

    print(
        f"[{status}] {metric}: "
        f"{actual:.2f}% (target: {target}%)"
    )


# 8. Export quality report
report["integrity_checks_passed"] = all(
    report["checks"].values()
)

report["coverage_targets_met"] = all(
    item["passed"]
    for item in report["coverage_targets"].values()
)

report_path = REPORTS / "data_quality_report.json"

with report_path.open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        report,
        file,
        indent=4,
        allow_nan=False
    )

print("\n" + "=" * 50)
print("Data quality validation completed")
print("=" * 50)

print(
    "Integrity checks passed: "
    f"{report['integrity_checks_passed']}"
)

print(
    "Coverage targets met: "
    f"{report['coverage_targets_met']}"
)

print(f"Report saved to: {report_path}")

if not report["integrity_checks_passed"]:
    raise SystemExit(1)

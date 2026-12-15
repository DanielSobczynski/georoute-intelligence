# Scoring and assessment

For each candidate, snap its WGS84 position to the road network within 250 m and the supported study area. All locations must be valid before analysis starts. Dijkstra computes reachable nodes within the selected 60–1800 second threshold. Inbound searches the reverse graph; outbound uses the original directed graph. Population and competitor metrics use matched nodes, not polygon intersections. Candidates sharing a node reuse network metrics and geometry. Isochrones are approximate display geometries; Point is returned if no edge is reachable.

The scoring engine accepts 2–5 candidates with unique IDs. Weights must be finite and nonnegative; at least one of population/time must be positive. Normalization uses scaling by the largest weight before summation; inputs whose positive weights underflow to zero are rejected. Disabled criteria do not contribute. The three criteria are population (benefit), population-weighted travel time (cost) and competitor count (cost). Normalize each enabled criterion over the candidate set to [0,100]: benefit = 100*(x-min)/(max-min); cost = 100*(max-x)/(max-min). Equal values receive 50. Weighted sum uses normalized weights; round to six decimals and rank descending, stable by candidate ID for equal scores (competition ranks 1,1,3).

A true zero accessible population implies a null raw mean time; the cutoff substitutes for mean time only during scoring if enabled, with a warning. A missing competitor dataset or zero matched competitors must not be interpreted as zero reachable competitors. For the latter, an enabled competitor criterion yields HTTP 503; otherwise the indicator is null. A valid available dataset with no reachable competitor yields zero. Scores are relative to the chosen candidate set, not absolute investment recommendations.

## Recorded 15-minute inbound comparison

Snapshot `94852227-18a3-4a53-a532-125ce034d984`, static driving. Results from the user's real-data assessment demo; displayed times are rounded but scoring uses full precision.

| Candidate | Population | Mean time (min) | Competitors | Score 60/40/0 | Score equal weights |
|---|---:|---:|---:|---:|---:|
| A — Western Krakow | 804354 | 9.28 | 115 | 0.000000 | 33.333333 |
| B — Southern Krakow | 893806 | 9.16 | 122 | 75.198100 | 45.998416 |
| C — Nowa Huta | 825838 | 8.97 | 117 | 54.410410 | 65.148641 |

Default rank: B, C, A. Equal weights rank: C, B, A. These are illustrative candidate locations, not actual property evaluations. The model excludes real-time congestion, full turn restrictions, junction delays and off-network travel time. The population data represents census residents rather than customers. Fitness POIs are a proxy, not a market-share model. Results may be truncated at the analytical extent and may overestimate real-world accessibility due to static costs. The quality warning is retained (44,644 residents and 2 competitors without network association).

# Data Sources and Provenance

**Reference:** DE-04–DE-07, NFR-017 | **Baseline:** December 2026

## Source register

| ID | Source | Local input | Content | Reference date / version |
|---|---|---|---|---|
| SRC-01 | GUGiK / National Register of Boundaries (PRG), intended source of Kraków boundary | `data/raw/krakow_boundary.gpkg` | Administrative boundary | Exact source edition and acquisition date not recorded |
| SRC-02 | OpenStreetMap via Geofabrik | `data/raw/malopolskie-latest.osm.pbf` | Roads, access/direction tags, speed attributes and POI | Used in December 2026 sprint; extract timestamp/checksum not recorded |
| SRC-03 | Statistics Poland (GUS), National Census 2021 | `data/raw/population/Grid_125_1.xlsx`, `Grid_125_2.xlsx` | Nationwide 125 m grid codes and population counts | Census 2021; tabular release 26 May 2026 |

Source names and local paths follow the ETL implementation discussed during the sprint. Confirm the boundary's actual provider and edition before publishing. The same local OSM extract feeds the road and POI pipelines; it does not represent live data.

## Acquisition links

- PRG: [Geoportal official dataset page](https://www.geoportal.gov.pl/pl/dane/panstwowy-rejestr-granic-prg/).
- OSM: [Geofabrik Lesser Poland extract](https://download.geofabrik.de/europe/poland/malopolskie/). The `latest` filename is mutable; retain a dated copy for reproducibility.
- Population: [GUS national 125 m tabular release](https://portal.geo.stat.gov.pl/aktualnosci/dane-tabelaryczne-o-ludnosci-krajowej-z-nsp-2021-w-siatce-kwadratow-125m-x-125m-udostepnione-do-pobrania/), [ATOM feed](https://geo.stat.gov.pl/atom-web/atom/GRID), [ATOM Explorer](https://mapy.geoportal.gov.pl/iMapLite/atomExplorer/index.html).
- Optional validation: [GUS 125 m spatial release](https://portal.geo.stat.gov.pl/aktualnosci/nowe-dane-o-ludnosci-krajowej-z-nsp-2021-w-siatce-kwadratow-125mx125m/), [Statistics Poland regional census publication](https://krakow.stat.gov.pl/opracowania-biezace/informacje-sygnalne/ludnosc/stan-i-struktura-demograficzna-ludnosci-oraz-liczba-budynkow-i-mieszkan-w-wojewodztwie-malopolskim-wyniki-ostateczne-nsp-2021,2,1.html).

## Spatial reference systems

| CRS | Use |
|---|---|
| EPSG:3035 — ETRS89 / LAEA Europe | Native grid identifiers; reconstruct 125 m cells and centroids |
| EPSG:2180 — ETRS89 / Poland CS92 | 10 km metric buffer, POI representative points, nearest-node distance |
| EPSG:4326 — WGS 84 | GeoPackage/GraphML output and database storage; X=longitude, Y=latitude |

## Population interpretation

`PL_CODE` is a national identifier, `CODE` is the grid cell identifier, `TOT` is total population. The ETL uses `CODE` and `TOT`. The code pattern `CRS3035RES125mN2953000E5043125` encodes the cell's south-west corner (easting 5,043,125; northing 2,953,000). Add 62.5 m to both coordinates to obtain the centroid. The reconstruction was visually reviewed and an aggregate city population comparison was performed; an independent sample against the official grid geometry is still recommended. Omitted cells are not assumed to be zero without confirming the source's coverage and disclosure rules.

## POI classification

| OSM key | Values selected |
|---|---|
| amenity | school, kindergarten, childcare, clinic, doctors, hospital, pharmacy |
| shop | supermarket, convenience |
| leisure | fitness_centre, sports_centre, swimming_pool, park, playground |
| highway | bus_stop |
| railway | tram_stop, station |

A feature matching multiple tags receives the first matching category in the configured key order. Nodes and polygonal areas are extracted; line-only features are not included. Fitness competition is limited to `leisure=fitness_centre`; other sporting facilities are not automatically competitors.

## Licensing and attribution

- OSM data: Open Database License (ODbL 1.0). Attribute **© OpenStreetMap contributors** and link to [copyright and licence](https://www.openstreetmap.org/copyright). Apply the licence's relevant share-alike and attribution obligations when publishing derived data or maps. Geofabrik is the extract distributor.
- GUS: credit Statistics Poland, National Census 2021, 125 m population grid. Check the dataset's specific reuse terms and statistical disclosure documentation before redistributing source or derived datasets.
- PRG: credit GUGiK / PRG if confirmed as the source. Check the actual downloaded dataset's terms and metadata.
- The source-data licences are separate from the software repository licence. Basemap provider and terms are not yet selected.

## Outstanding provenance fields

Record the actual download date (UTC), source edition or timestamp, filename, file size, SHA-256, data licence/terms, and transformation version (Git commit) for each input. Associate these with the snapshot ID; store the final quality report and dependency versions. The current loader records core source names and quality information, but does not yet populate all provenance fields or compare file hashes.

Example PowerShell command (from the repository root):

```powershell
Get-ChildItem .\data\raw -Recurse -File | Get-FileHash -Algorithm SHA256
```

Keep raw and processed data outside Git unless intentionally publishing a small, properly licensed sample. Keep the `.env` file private.

# FE-09–10 — Routing and export

Route planning supports origin/destination selection, swapping, clearing, example endpoints, shortest and fastest paths. `POST /api/v1/routes` returns geometry and network costs; a same-node route is a Point with zero network costs. Dashed connectors indicate snapping offsets excluded from travel costs. Direction changes may alter route feasibility and costs.

Exports are generated client-side from the last successful response. Assessment CSV contains candidate identifiers, coordinates, indicators, criterion scores, rank, weights and snapshot metadata. Assessment GeoJSON contains one feature per catchment. Route CSV contains origin/destination and snapped coordinates, costs and optimisation; route GeoJSON contains the route geometry. JSON exports retain metadata and warnings. CSV uses raw units (seconds, metres), comma delimiter and UTF-8 BOM; nulls are empty cells. Formula-like text is escaped for spreadsheet safety. No server persistence is added.

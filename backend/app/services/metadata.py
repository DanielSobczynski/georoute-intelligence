"""Shared response metadata for the current MVP snapshot."""
from typing import TYPE_CHECKING

from backend.app.schemas.common import Metadata, SourceInfo

if TYPE_CHECKING:
    from backend.app.core.runtime import RuntimeServices


MVP_SNAPSHOT = '94852227-18a3-4a53-a532-125ce034d984'


def build_metadata(runtime: 'RuntimeServices', extra_warnings: list[str] | None = None) -> Metadata:
    warnings = []
    sources = []
    # Provenance documented in Sprint 3, not guessed for future snapshots.
    if runtime.snapshot_id == MVP_SNAPSHOT:
        sources = [
            SourceInfo(name='OpenStreetMap contributors / Geofabrik',
                       url='https://download.geofabrik.de/europe/poland/malopolskie/',
                       acquired_on=None, licence='ODbL 1.0', version=None),
            SourceInfo(name='Statistics Poland (GUS), National Census 2021',
                       url='https://geo.stat.gov.pl/atom-web/atom/GRID',
                       acquired_on=None, licence=None, version='NSP 2021; 125 m grid'),
            SourceInfo(name='Administrative boundary (PRG intended; provider not confirmed)',
                       url='https://www.geoportal.gov.pl/pl/dane/panstwowy-rejestr-granic-prg/',
                       acquired_on=None, licence=None, version=None),
        ]
        warnings.append('Some acquisition dates, editions and reuse terms are not recorded or verified.')
    else:
        warnings.append('Detailed source provenance is not registered for this snapshot.')
    if runtime.graph.graph.get('status') == 'validated_with_warnings':
        warnings.append('Dataset validated with warnings; see the data quality report.')
    pop = runtime.population
    comp = runtime.competition
    if pop.matched_population < pop.total_population:
        warnings.append(f'Population without a network association: {pop.total_population - pop.matched_population:,} of {pop.total_population:,} residents in the analytical extent.')
    if comp.matched_competitors < comp.total_competitors:
        warnings.append(f'Competitors without a network association: {comp.total_competitors - comp.matched_competitors} of {comp.total_competitors}.')
    if extra_warnings:
        warnings.extend(extra_warnings)
    return Metadata(
        snapshot_id=runtime.snapshot_id,
        methodology_version='0.1.0',
        sources=sources,
        assumptions=[
            'Static driving costs; inferred speeds may not reflect real traffic.',
            'Full turn restrictions, congestion and junction delays are not modelled.',
            'Nearest-node snapping; off-network travel time is excluded.',
            'Reachability is limited to the loaded network and its analytical extent.',
            'Population represents census counts at matched nodes, not customer forecasts.',
            'Fitness POI counts are a competition proxy, not a market share model.',
            'Isochrone polygons are visual approximations, not the basis for indicator aggregation.',
            'Scores are relative to the candidate set and selected weights.',
        ],
        warnings=warnings,
        snap_tolerance_m=runtime.settings.snapping_tolerance_m,
        travel_time_model='static',
    )

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Dataset snapshots
CREATE TABLE IF NOT EXISTS dataset_snapshot (
    snapshot_id UUID PRIMARY KEY,
    label TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status TEXT NOT NULL,
    coverage GEOMETRY(MULTIPOLYGON, 4326) NOT NULL,
    metadata JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_snapshot_coverage
ON dataset_snapshot
USING GIST (coverage);

-- Road network nodes
CREATE TABLE IF NOT EXISTS road_node (
    snapshot_id UUID NOT NULL,
    node_id BIGINT NOT NULL,
    geom GEOMETRY(POINT, 4326) NOT NULL,

    PRIMARY KEY (snapshot_id, node_id),

    FOREIGN KEY (snapshot_id)
        REFERENCES dataset_snapshot(snapshot_id)
);

CREATE INDEX IF NOT EXISTS idx_road_node_geom
ON road_node
USING GIST (geom);

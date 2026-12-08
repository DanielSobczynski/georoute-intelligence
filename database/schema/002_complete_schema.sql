BEGIN;

-- Directed road network edges
CREATE TABLE IF NOT EXISTS public.road_edge (
    snapshot_id UUID NOT NULL,
    u BIGINT NOT NULL,
    v BIGINT NOT NULL,
    edge_key INTEGER NOT NULL,

    length_m DOUBLE PRECISION NOT NULL
    CHECK (length_m > 0
        AND length_m < 'Infinity'::DOUBLE PRECISION),

	speed_kph DOUBLE PRECISION NOT NULL
	    CHECK (speed_kph > 0
	        AND speed_kph < 'Infinity'::DOUBLE PRECISION),

	travel_time_s DOUBLE PRECISION NOT NULL
	    CHECK (travel_time_s > 0
	        AND travel_time_s < 'Infinity'::DOUBLE PRECISION),

    geom GEOMETRY(LINESTRING, 4326) NOT NULL,

    PRIMARY KEY (snapshot_id, u, v, edge_key),

    FOREIGN KEY (snapshot_id, u)
        REFERENCES public.road_node(snapshot_id, node_id),

    FOREIGN KEY (snapshot_id, v)
        REFERENCES public.road_node(snapshot_id, node_id)
);

-- Population demand points
CREATE TABLE IF NOT EXISTS public.demand_point (
    snapshot_id UUID NOT NULL,
    demand_id BIGINT NOT NULL,
    grid_id TEXT NOT NULL,

    population INTEGER NOT NULL
        CHECK (population >= 0),

    source_year INTEGER NOT NULL,
    node_id BIGINT,

    snap_distance_m DOUBLE PRECISION NOT NULL
    CHECK (snap_distance_m >= 0
        AND snap_distance_m < 'Infinity'::DOUBLE PRECISION),

    geom GEOMETRY(POINT, 4326) NOT NULL,

    PRIMARY KEY (snapshot_id, demand_id),

    UNIQUE (snapshot_id, grid_id),

    FOREIGN KEY (snapshot_id)
        REFERENCES public.dataset_snapshot(snapshot_id),

    FOREIGN KEY (snapshot_id, node_id)
        REFERENCES public.road_node(snapshot_id, node_id)
);

-- Points of interest
CREATE TABLE IF NOT EXISTS public.poi (
    snapshot_id UUID NOT NULL,
    poi_id TEXT NOT NULL,
    osm_type TEXT NOT NULL,
    osm_id BIGINT NOT NULL,
    name TEXT,
    brand TEXT,
    tag_key TEXT NOT NULL,
    category TEXT NOT NULL,
    node_id BIGINT,

    snap_distance_m DOUBLE PRECISION NOT NULL
    CHECK (snap_distance_m >= 0
        AND snap_distance_m < 'Infinity'::DOUBLE PRECISION),

    geom GEOMETRY(POINT, 4326) NOT NULL,

    PRIMARY KEY (snapshot_id, poi_id),

    FOREIGN KEY (snapshot_id)
        REFERENCES public.dataset_snapshot(snapshot_id),

    FOREIGN KEY (snapshot_id, node_id)
        REFERENCES public.road_node(snapshot_id, node_id)
);

-- Spatial indexes
CREATE INDEX IF NOT EXISTS idx_road_edge_geom
ON public.road_edge USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_demand_point_geom
ON public.demand_point USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_poi_geom
ON public.poi USING GIST (geom);

-- Attribute indexes
CREATE INDEX IF NOT EXISTS idx_road_edge_destination
ON public.road_edge (snapshot_id, v);

CREATE INDEX IF NOT EXISTS idx_demand_point_node
ON public.demand_point (snapshot_id, node_id);

CREATE INDEX IF NOT EXISTS idx_poi_node
ON public.poi (snapshot_id, node_id);

CREATE INDEX IF NOT EXISTS idx_poi_category
ON public.poi (snapshot_id, category);

-- Fitness competitor view
CREATE OR REPLACE VIEW public.competitor AS
SELECT *
FROM public.poi
WHERE category = 'fitness_centre';

COMMIT;
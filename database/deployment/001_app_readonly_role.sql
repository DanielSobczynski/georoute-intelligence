-- Run ONCE as the existing database owner/admin, in the GeoRoute database.
-- Fail if the role already exists; do not silently reuse unknown privileges.
BEGIN;
CREATE ROLE georoute_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT;
ALTER ROLE georoute_app SET default_transaction_read_only = on;
SELECT format('GRANT CONNECT ON DATABASE %I TO georoute_app', current_database()) \gexec
GRANT USAGE ON SCHEMA public TO georoute_app;
GRANT SELECT ON TABLE public.dataset_snapshot, public.road_node,
    public.road_edge, public.demand_point, public.poi, public.competitor
    TO georoute_app;
COMMIT;
-- Set a password separately with psql's interactive \password command.

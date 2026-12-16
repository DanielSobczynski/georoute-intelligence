"""Read-only deployment check, run inside the application container."""
import os
import psycopg
from wait_for_db import connection_parameters

RELATIONS = ('dataset_snapshot', 'road_node', 'road_edge', 'demand_point', 'poi', 'competitor')
WRITE_PRIVILEGES = ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE', 'TRIGGER', 'REFERENCES')


def main():
    with psycopg.connect(**connection_parameters()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_user, current_setting('transaction_read_only'), "
                        "has_schema_privilege(current_user, 'public', 'CREATE'), "
                        "rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
                        "FROM pg_roles WHERE rolname = current_user")
            user, read_only, can_create, *elevated = cur.fetchone()
            if user != 'georoute_app' or read_only != 'on' or can_create or any(elevated):
                raise SystemExit('FAIL: unexpected application role privileges')
            print(f'[PASS] Role: {user}; transaction_read_only={read_only}')
            for table in RELATIONS:
                relation = f'public.{table}'
                cur.execute('SELECT has_table_privilege(current_user, %s, %s)', (relation, 'SELECT'))
                if not cur.fetchone()[0]:
                    raise SystemExit(f'FAIL: missing SELECT privilege for {relation}')
                for privilege in WRITE_PRIVILEGES:
                    cur.execute('SELECT has_table_privilege(current_user, %s, %s)', (relation, privilege))
                    if cur.fetchone()[0]:
                        raise SystemExit(f'FAIL: unexpected {privilege} privilege on {relation}')
                print(f'[PASS] {relation}: SELECT, no tested write privileges')
            snapshot = os.getenv('GEOROUTE_SNAPSHOT_ID', '').strip()
            if snapshot:
                cur.execute("SELECT snapshot_id, status FROM public.dataset_snapshot "
                            "WHERE snapshot_id = %s AND status IN ('validated', 'validated_with_warnings')", (snapshot,))
            else:
                cur.execute("SELECT snapshot_id, status FROM public.dataset_snapshot "
                            "WHERE status IN ('validated', 'validated_with_warnings') "
                            "ORDER BY created_at DESC, snapshot_id DESC LIMIT 1")
            row = cur.fetchone()
            if row is None:
                raise SystemExit('FAIL: eligible snapshot not found')
            print(f'[PASS] Snapshot: {row[0]} ({row[1]})')
    print('[PASS] Database access checks')


if __name__ == '__main__':
    main()

"""Wait for the database, then replace this process with a single Uvicorn worker."""
import os
import time
import psycopg


def connection_parameters():
    return {
        'host': os.environ['POSTGRES_HOST'],
        'port': os.environ['POSTGRES_PORT'],
        'dbname': os.environ['POSTGRES_DB'],
        'user': os.environ['POSTGRES_USER'],
        'password': os.environ['POSTGRES_PASSWORD'],
        'connect_timeout': 5,
    }


def main():
    deadline = time.monotonic() + 60
    params = connection_parameters()
    while True:
        try:
            with psycopg.connect(**params) as conn:
                with conn.cursor() as cur:
                    cur.execute('SELECT 1')
                    if cur.fetchone() != (1,):
                        raise RuntimeError('Unexpected database readiness result')
            break
        except psycopg.OperationalError as exc:
            if time.monotonic() >= deadline:
                raise SystemExit('Database unavailable or credentials rejected; check database and app role.') from None
            print(f'Waiting for database ({type(exc).__name__})', flush=True)
            time.sleep(2)
    print('Database reachable; starting GeoRoute Intelligence', flush=True)
    os.execvp('python', ['python', '-m', 'uvicorn', 'backend.app.main:app',
                         '--host', '0.0.0.0', '--port', '8000', '--workers', '1'])


if __name__ == '__main__':
    main()

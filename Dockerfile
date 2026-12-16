FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
RUN groupadd --gid 10001 georoute && \
    useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin georoute

COPY requirements-runtime.txt ./
RUN python -m pip install --only-binary=:all: -r requirements-runtime.txt && \
    python -m pip check && \
    python -c "import shapely; assert shapely.geos_version >= (3, 11)"

COPY backend/app/ ./backend/app/
COPY frontend/ ./frontend/
COPY deployment/wait_for_db.py deployment/verify_database_access.py ./deployment/
RUN test -f backend/app/main.py && test -f frontend/index.html

USER 10001:10001
EXPOSE 8000
CMD ["python", "deployment/wait_for_db.py"]

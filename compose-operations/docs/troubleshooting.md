# Troubleshooting Note: Compose Operations

Environment: Docker Desktop on Windows, services: api, worker, db, redis, qdrant.

## 1. Port already in use
- **Symptom:** `docker compose up -d` failed with:
- **Cause:** another process was already listening on port 8000, and the api
  service maps host port 8000.
- **How I found it:** `netstat -ano | findstr :8000` showed the process using the port.
- **Fix:** stopped the other process (or changed `API_PORT` in `.env`), then ran
  `docker compose up -d` again.
- **Prevention:** the host port is a variable (`${API_PORT:-8000}`), so it can be
  changed without editing the compose file.

## 2. Database not ready
  `<< paste your psycopg2 / connection error line >>`
- **Cause:** without a health condition, the api started as soon as the db
  container started, before Postgres was ready to accept connections.
- **How I found it:** `docker compose logs api`.
- **Fix:** added a `pg_isready` healthcheck to `db` and set
  `depends_on: db: condition: service_healthy` for api and worker.
- **Check:** `docker compose ps` shows `db (healthy)` and the api starts cleanly.

## 3. Environment variable missing
- **Symptom:** the api crashed with:
  
- **Cause:** `POSTGRES_PASSWORD` was misspelled in `.env`, so the container did
  not receive it.
- **How I found it:** `docker compose logs api` and `docker compose exec api env`.
- **Fix:** corrected the name in `.env` and ran
  `docker compose up -d --force-recreate`.
- **Prevention:** keep `.env.example` with all variable names, and check
  `docker compose config` before starting.

## 4. Extra problem: worker crashed (dependency version mismatch)
- **Symptom:** the worker exited right after starting with:
  `VersionMismatch: Redis transport requires redis-py versions 6.1.0 or later. You have 5.0.8`
- **Cause:** `kombu` was not pinned, so pip installed a newer version that needs a
  newer redis client than the one pinned in `requirements.txt`.
- **Fix:** pinned `kombu==5.4.2` in `requirements.txt`, then ran
  `docker compose build` and `docker compose up -d`.
- **Check:** `docker compose logs worker` shows `celery@... ready`.
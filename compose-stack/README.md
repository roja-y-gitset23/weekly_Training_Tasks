# Docker Compose Tasks: Compose Stack and Compose Operations

This repository contains two Docker Compose assignments.

| Task | Folder | Goal |
|---|---|---|
| Task 1 | `compose-stack/` | Build a multi-service stack: api, db (Postgres), redis, qdrant |
| Task 2 | `compose-operations/` | Add a Celery worker, practise Compose operations, prove data persistence, write a troubleshooting note |

Each task is a separate, self-contained project with its own `docker-compose.yml` and `.env`.

---

## Project structure

```
Docker App/
├── README.md
├── compose-stack/                  # Task 1
│   ├── docker-compose.yml
│   ├── .env
│   ├── .env.example
│   ├── .gitignore
│   └── api/
│       ├── Dockerfile
│       ├── requirements.txt
│       └── main.py
└── compose-operations/             # Task 2
    ├── docker-compose.yml
    ├── Dockerfile
    ├── requirements.txt
    ├── .env
    ├── .env.example
    ├── .gitignore
    ├── .dockerignore
    ├── app/
    │   ├── __init__.py
    │   ├── main.py
    │   ├── celery_app.py
    │   └── tasks.py
    └── docs/
        ├── troubleshooting.md
        └── screenshots/
```

## Prerequisites

- Docker Desktop (with Docker Compose v2) running
- Windows PowerShell (all commands below are PowerShell)
- Free port `8000` on the host

> **Important:** both tasks publish the api on port 8000. Run only one task at a time.
> Before switching tasks, stop the running one with `docker compose down` in its folder.

---

# Task 1: Compose Stack

## Requirements covered

| Requirement | How it is done |
|---|---|
| Services: api, db, redis, qdrant | Four services in `docker-compose.yml` |
| Named volumes | `pg_data` (Postgres) and `qdrant_data` (Qdrant) |
| Shared network | `app-net` (bridge) used by all services |
| Healthcheck on db | `pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}` |
| `depends_on` with `service_healthy` | api waits until db is healthy |
| Settings via `env_file: .env` | No secrets in the compose file or the image |

## Services

| Service | Image | Notes |
|---|---|---|
| api | built from `./api` | FastAPI app with `/health`, has its own healthcheck |
| db | `postgres:16` | healthcheck, data in `pg_data` |
| redis | `redis:7` | no healthcheck (shows plain `running`) |
| qdrant | `qdrant/qdrant:latest` | no healthcheck, data in `qdrant_data` |

## Run Task 1

```powershell
cd compose-stack
docker compose config
docker compose up -d --build
docker compose ps
```

Wait about 20 seconds before running `docker compose ps`.

## Expected output

```
api      running (healthy)
db       running (healthy)
redis    running
qdrant   running
```

## Extra checks

```powershell
curl http://localhost:8000/health      # {"status":"ok"}
docker volume ls                       # compose-stack_pg_data, compose-stack_qdrant_data
docker network ls                      # compose-stack_app-net
```

## Stop

```powershell
docker compose down
```

---

# Task 2: Compose Operations

## Requirements covered

| Requirement | How it is done |
|---|---|
| Celery worker using the same image | `worker` and `api` both use `image: compose-ops-app:1.0`; only the `command` differs |
| Practise Compose commands | `build`, `up -d`, `logs -f api`, `exec api bash`, `down` |
| Prove data persists in volumes | Notes (Postgres) and a collection (Qdrant) survive `down` and `up -d` |
| Show what `down -v` removes | Same data is gone after `down -v` |
| Troubleshooting note | `docs/troubleshooting.md` |

## Services

| Service | Role |
|---|---|
| api | FastAPI app (`/health`, `/notes`, `/tasks/note`, `/qdrant/collections`) |
| worker | Celery worker running `celery -A app.celery_app worker --loglevel=info` |
| db | Postgres 16, data in `pg_data` |
| redis | Celery broker and result backend |
| qdrant | Vector database, data in `qdrant_data` |

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Healthcheck |
| POST | `/notes` | Save a note directly from the api (source `api`) |
| GET | `/notes` | List saved notes |
| POST | `/tasks/note` | Queue a Celery task that saves a note (source `worker`) |
| POST | `/qdrant/collections/{name}` | Create a Qdrant collection |
| GET | `/qdrant/collections` | List Qdrant collections |

## Run Task 2

```powershell
cd compose-operations
docker compose config
docker compose build
docker compose up -d
docker compose ps
```

Expected: `api` and `db` show `(healthy)`; `worker`, `redis` and `qdrant` show `Up`.

## Practise the required commands

```powershell
docker compose logs -f api          # follow api logs, stop with Ctrl+C
docker compose logs worker          # should end with: celery@... ready
docker compose exec api bash        # open a shell inside the api container
#   inside: ls, env | grep POSTGRES, exit
docker compose down                 # stop and remove containers (keeps volumes)
```

## Create test data

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/notes -ContentType "application/json" -Body '{"text":"note from api"}'
Invoke-RestMethod -Method Post -Uri http://localhost:8000/tasks/note -ContentType "application/json" -Body '{"text":"note from celery worker"}'
Invoke-RestMethod -Method Post -Uri http://localhost:8000/qdrant/collections/demo
Invoke-RestMethod -Uri http://localhost:8000/notes
Invoke-RestMethod -Uri http://localhost:8000/qdrant/collections
docker compose logs worker
```

Expected: two notes (sources `api` and `worker`), the collection `demo`, and
`[worker] saved note: note from celery worker` in the worker logs.

## Prove data persistence

```powershell
docker compose down
docker volume ls
docker compose up -d
```

Wait about 20 seconds, then:

```powershell
Invoke-RestMethod -Uri http://localhost:8000/notes
Invoke-RestMethod -Uri http://localhost:8000/qdrant/collections
```

**Result:** both notes and the `demo` collection are still there, because
`docker compose down` removes containers and the network but keeps named volumes.

## Show what is lost with `down -v`

```powershell
docker compose down -v
docker volume ls
docker compose up -d
```

Wait about 20 seconds, then:

```powershell
Invoke-RestMethod -Uri http://localhost:8000/notes
Invoke-RestMethod -Uri http://localhost:8000/qdrant/collections
```

**Result:** the notes list is empty and the `demo` collection is gone, because
`-v` deleted `pg_data` and `qdrant_data`.

| Command | Containers | Network | Volumes (data) |
|---|---|---|---|
| `docker compose down` | removed | removed | kept |
| `docker compose down -v` | removed | removed | deleted |

## Troubleshooting summary

Full details are in [`compose-operations/docs/troubleshooting.md`](compose-operations/docs/troubleshooting.md).

| # | Problem | Symptom | Fix |
|---|---|---|---|
| 1 | Port in use | `port is already allocated` / `ports are not available` on 8000 | Stop the other process (`netstat -ano \| findstr :8000`) or set `API_PORT=8001` in `.env` |
| 2 | Database not ready | api fails with a Postgres connection error at startup | Healthcheck on `db` and `depends_on: condition: service_healthy` |
| 3 | Env variable missing | `KeyError: 'POSTGRES_PASSWORD'` in api logs | Fix the name in `.env`, then `docker compose up -d --force-recreate` |
| 4 | Worker crashed | `VersionMismatch: Redis transport requires redis-py versions 6.1.0 or later` | Pin `kombu==5.4.2` in `requirements.txt`, then `docker compose build` and `up -d` |

---

## Task 1 vs Task 2 at a glance

| | Task 1: Compose Stack | Task 2: Compose Operations |
|---|---|---|
| Folder | `compose-stack/` | `compose-operations/` |
| Services | api, db, redis, qdrant | api, worker, db, redis, qdrant |
| New idea | healthchecks, `service_healthy`, `env_file`, volumes, network | Celery worker on the same image, persistence proof, `down -v`, troubleshooting |
| Expected `docker compose ps` | api healthy, db healthy, redis running, qdrant running | same, plus worker running |
| Image | built from `api/Dockerfile` | `compose-ops-app:1.0`, shared by api and worker |

## Security notes

- Real secrets live only in `.env`, which is listed in `.gitignore` and `.dockerignore`.
- `.env.example` is the safe template to commit (secret values left empty).
- Nothing secret is baked into an image or written in a compose file.
- The sample password in `.env` (`ChangeMe123`) is for local practice only.

## Submission checklist

**Task 1**
- `docker-compose.yml`
- Screenshot of `docker compose ps` showing the expected output

**Task 2**
- `docker-compose.yml`
- Logs screenshots: `docker compose logs -f api` and `docker compose logs worker`
- `docs/troubleshooting.md`
- Optional: screenshots of the persistence proof and the `down -v` result

## Cleanup

```powershell
docker compose down -v
```

Run it inside each task folder when you are finished. This also deletes the data volumes.
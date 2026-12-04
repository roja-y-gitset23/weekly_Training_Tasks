# Cold-Start Under 10 Minutes

A one-command deployment (`deploy.sh`) that takes a **fresh server** (no images, no volumes, no build cache) to a **working `/health` endpoint**, with the timing of every stage recorded.

> **No AWS account was available**, so a local Docker environment stands in for the server. "Terminating the instance" is simulated by wiping all Docker images, volumes and build cache. CloudWatch logging and the billing alarm are replaced by local equivalents (see [Monitoring](#monitoring-local-stand-in-for-cloudwatch-and-billing-alarm)). `deploy.sh` itself is unchanged when run on a real EC2 server.

---

## Result

| Stage | Run 1 | Run 2 |
|---|---|---|
| Server ready (code pull + base images pre-pulled in parallel) | 7 s | 7 s |
| Images built | 29 s | 31 s |
| Stack healthy (db, redis, api and `/health` OK) | 13 s | 14 s |
| **Total cold-start** | **49 s** | **52 s** |

Final output printed by `deploy.sh`:

```
Server ready: 1 min | Images built: 1 min | Stack healthy: 1 min
Total cold-start: 0 min 49 s
```

- Stage values are **rounded up** to whole minutes; the total shows exact minutes and seconds.
- Exact seconds for every run are saved in [`docs/timing.md`](docs/timing.md).
- **Target: under 10 minutes. Achieved: under 1 minute.**
- The format matches the expected output (`Server ready | Images built | Stack healthy | Total cold-start`). The numbers are real measurements from this machine, so they differ from the example (`7 min 10 s`), which depends on network speed and hardware.

---

## What it does

`deploy.sh` runs three timed stages:

1. **Server ready**: pulls the latest code (`git pull --ff-only`, only if a remote exists) and pre-pulls the base images in parallel (`python:3.11-slim`, `postgres:16-alpine`, `redis:7-alpine`).
2. **Images built**: `docker compose build` builds the API image.
3. **Stack healthy**: `docker compose up -d --wait` starts Postgres, Redis and the API, waits for all health checks, then polls `GET /health` until it returns 200.

It then prints the timing summary and appends it to `docs/timing.md`.

---

## Project structure

```
cold-start-under-10-minutes/
├── app/
│   ├── main.py              # FastAPI app with GET /health (DB + Redis + LLM check)
│   └── requirements.txt
├── scripts/
│   ├── fresh_server.sh      # Simulates a brand-new server (wipes images/volumes/cache)
│   ├── setup_monitoring.sh  # Local stand-in for CloudWatch log shipping
│   └── billing_alarm.py     # Local stand-in for the CloudWatch billing alarm
├── docs/
│   └── timing.md            # Auto-generated timing record of every run
├── logs/
│   └── cloudwatch-sim/      # Auto-generated simulated log group
├── .dockerignore
├── Dockerfile
├── docker-compose.yml       # api + db (postgres) + redis, with healthchecks
├── deploy.sh                # The timed one-command deployment
└── README.md
```

---

## Prerequisites

| Software | Purpose |
|---|---|
| Docker Desktop (WSL2 backend on Windows) | builds and runs the stack |
| Git for Windows (includes Git Bash) | runs the `.sh` scripts |
| Python 3.11+ | only for `scripts/billing_alarm.py` |

Check them:

```bash
docker --version && docker compose version && git --version && python --version
```

Docker Desktop must be **running** before you start (`docker info` should print without errors).

---

## How to run

The API is published on **port 8001** (host) to avoid clashing with other containers that may already use 8000. Inside the container it still listens on 8000.

### Option A: Git Bash

```bash
cd "/c/Users/Admin/Desktop/Docker App/cold-start-under-10-minutes"
sed -i 's/\r$//' deploy.sh scripts/*.sh     # fix Windows line endings (first time only)
chmod +x deploy.sh scripts/*.sh

./scripts/fresh_server.sh      # simulate a brand-new server
./deploy.sh                    # timed cold-start
```

### Option B: PowerShell

PowerShell's own `bash` points to WSL, so call Git's bash by its full path:

```powershell
$gb = "C:\Program Files\Git\bin\bash.exe"
& $gb scripts/fresh_server.sh
& $gb deploy.sh
```

### Verify

```bash
curl http://localhost:8001/health          # PowerShell: curl.exe http://localhost:8001/health
```

Expected:

```json
{"status":"ok","db":"ok","llm":"ok"}
```

### Monitoring and billing alarm

```bash
./scripts/setup_monitoring.sh
python scripts/billing_alarm.py
```

---

## Optimisations applied

| Optimisation | Effect |
|---|---|
| `python:3.11-slim` base image | smaller image, faster pull and export |
| `requirements.txt` copied before app code | the dependency layer stays cached when only code changes |
| BuildKit pip cache mount (`--mount=type=cache`) | repeat installs reuse downloaded wheels |
| `.dockerignore` | smaller build context |
| Base images pulled in parallel (`&` + `wait`) | image downloads overlap instead of running one by one |
| `docker compose up --wait` with healthchecks | stack readiness is detected immediately instead of fixed `sleep`s |
| Non-root user (`appuser`) | no change in speed, but safer |

**Slowest step:** the Docker build, specifically `pip install` (about 13 s). Everything else took 7 to 14 s.

**If a real server is slower:** push a pre-baked base image (Python plus dependencies) to a registry and use it in the `FROM` line so the server only pulls it instead of installing packages.

---

## Monitoring (local stand-in for CloudWatch and billing alarm)

| AWS requirement | Local equivalent used |
|---|---|
| CloudWatch log group | `scripts/setup_monitoring.sh` exports container logs with timestamps to `logs/cloudwatch-sim/coldstart-api.log` |
| CloudWatch billing alarm | `scripts/billing_alarm.py` compares estimated charges (t3.micro, about $0.0104/hour) against a $5 threshold and prints `OK` or `ALARM` |

Sample output:

```
Server ready: 1 min | Images built: 1 min | Stack healthy: 1 min
Total cold-start: 0 min 52 s

Billing alarm 'coldstart-billing-5usd' | Estimated charges: $0.0104 | Threshold: $5.0 | State: OK
```

**On a real AWS server** the same stack would use the Docker `awslogs` log driver (log group `/coldstart/api`) and a CloudWatch billing alarm on `EstimatedCharges`. `deploy.sh` does not change.

---

## Demo checklist

1. Run `./scripts/fresh_server.sh` and show that there are no images (`docker images`).
2. Run `./deploy.sh` and show the three stages and the final timing summary.
3. Run `curl http://localhost:8001/health` and show the JSON response.
4. Show `docs/timing.md` (Run 1 vs Run 2), the simulated log file and the billing alarm output.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot connect to the Docker daemon` | Start Docker Desktop and wait until it is running |
| `\r: command not found` | Fix line endings: `sed -i 's/\r$//' deploy.sh scripts/*.sh` |
| `port is already allocated` | Another container uses the port. Change `"8001:8000"` in `docker-compose.yml` (and the URL in `deploy.sh`) to a free port |
| `bash` in PowerShell prints a WSL error | Use `& "C:\Program Files\Git\bin\bash.exe" deploy.sh` or open Git Bash |
| `./deploy.sh` not recognised in cmd or PowerShell | `./` works only in Git Bash. Use the PowerShell option above |
| Cold-start takes over 10 minutes | Slow image downloads. Re-run; cached layers make it much faster |
| `api` container keeps stopping | `docker compose logs api --tail 20` |
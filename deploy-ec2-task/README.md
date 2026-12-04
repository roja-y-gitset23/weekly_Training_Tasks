# Task 2 - Deploy to EC2

A containerised RAG API (FastAPI + PostgreSQL + Redis + Qdrant + Ollama) deployed with Docker Compose on a server, exposing only the API port publicly.

> **Note on environment:** No AWS account was available, so the "EC2 server" was simulated on a local Docker host (Docker Desktop). The steps are identical to a real EC2 deployment: `git clone`, production `.env`, `docker compose up -d`, restricted ports, and `/health` verified from outside. The "public IP" is the host's LAN IP (`10.188.105.129`). See [Running on a real EC2 instance](#running-on-a-real-ec2-instance) for the one-to-one mapping.

## Expected output

```
http://<ec2-public-ip>:8000/health  ->  {"status":"ok","db":"ok","llm":"ok"}
```

Actual result in this deployment:

```
http://10.188.105.129:8000/health  ->  {"status":"ok","db":"ok","llm":"ok"}
```

## Architecture

| Service  | Image                  | Public port | Purpose                         |
|----------|------------------------|-------------|---------------------------------|
| `api`    | built from `Dockerfile`| **8000**    | FastAPI app (`/health`, `/ask`) |
| `db`     | `postgres:16`          | none        | Stores questions and answers    |
| `redis`  | `redis:7-alpine`       | none        | Cache / queue (private)         |
| `qdrant` | `qdrant/qdrant:latest` | none        | Vector store (private)          |
| `ollama` | `ollama/ollama:latest` | none        | Local LLM (`qwen2.5:0.5b`)      |

Only the API is reachable from outside. The database, Redis, Qdrant and Ollama are reachable only on the internal Docker network.

## Project structure

```
deploy-ec2-task/
├── app/
│   └── main.py              # FastAPI app: /health and /ask
├── docs/                    # screenshots for submission
├── .env.example             # template for production values
├── .gitignore               # keeps .env out of git
├── Dockerfile               # python:3.11-slim, runs as non-root user
├── docker-compose.yml       # all 5 services
├── requirements.txt
└── README.md
```

## Prerequisites

- Docker Desktop (with WSL2 on Windows), or Docker Engine + Docker Compose plugin on Linux
- Git

Check:

```powershell
docker --version
docker compose version
git --version
```

## Deployment steps

### 1. Clone the project onto the server

```powershell
git clone <repo-path-or-url> deploy-ec2-task
cd deploy-ec2-task
```

For the local simulation, the "server" folder is a clone of the working folder:

```powershell
git clone "C:\Users\Admin\Desktop\Docker App\deploy-ec2-task" "C:\Users\Admin\Desktop\Docker App\ec2-server\deploy-ec2-task"
cd "C:\Users\Admin\Desktop\Docker App\ec2-server\deploy-ec2-task"
```

### 2. Create the production `.env` on the server

`.env` is not committed to git, so it is created on the server:

```powershell
copy .env.example .env
```

Contents of `.env` (change the password in both places, keeping them identical):

```
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ChangeMe_Prod_2026
POSTGRES_DB=ragdb
DATABASE_URL=postgresql://raguser:ChangeMe_Prod_2026@db:5432/ragdb
OLLAMA_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:0.5b
```

### 3. Start the stack

```powershell
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:0.5b
docker compose ps
```

The model (about 400 MB) downloads once and is stored in the `ollamadata` volume. Wait about 10 seconds after the pull before checking health.

### 4. Find the public IP

Windows (local simulation): run `ipconfig` and use the IPv4 address of the active Wi-Fi/Ethernet adapter.

Real EC2: use the instance's public IPv4 address from the AWS console.

## Verification

### Health check from outside

```powershell
curl.exe http://10.188.105.129:8000/health
```

Expected:

```
{"status":"ok","db":"ok","llm":"ok"}
```

How it is computed:

- `db` is `ok` when the API can connect to PostgreSQL and run `SELECT 1`.
- `llm` is `ok` when Ollama responds and the configured model is pulled.
- `status` is `ok` only when both are `ok`, otherwise `degraded`.

### One real question

PowerShell:

```powershell
$body = @{ question = "What is Docker in one sentence?" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://10.188.105.129:8000/ask" -Method Post -ContentType "application/json" -Body $body -TimeoutSec 180
```

The first answer can take 10 to 30 seconds while the model loads. Each question and answer is also saved in the `questions` table in PostgreSQL.

### Ports are locked down

```powershell
Test-NetConnection 10.188.105.129 -Port 5432   # Postgres -> False
Test-NetConnection 10.188.105.129 -Port 6379   # Redis    -> False
Test-NetConnection 10.188.105.129 -Port 6333   # Qdrant   -> False
Test-NetConnection 10.188.105.129 -Port 8000   # API      -> True
```

## Security

- Only port `8000` is published (`ports:` appears only on the `api` service). The DB, Redis, Qdrant and Ollama have no published ports.
- Secrets live in `.env`, which is excluded by `.gitignore`.
- The API container runs as a non-root user (`appuser`).
- HTTPS is not configured. The security requirement is met by restricting exposed ports, as allowed by the task.
- On a real EC2 instance the security group should allow only: port 22 from your own IP, and port 8000 (or 80/443 behind a reverse proxy).

## Running on a real EC2 instance

The same project works unchanged. Mapping from the local simulation:

| Local simulation                    | Real EC2                                                  |
|-------------------------------------|-----------------------------------------------------------|
| Docker Desktop host                 | Ubuntu EC2 instance (e.g. t3.small or larger)             |
| Local `git clone` to `ec2-server\`  | `git clone <github-url>` over SSH                         |
| Windows Firewall / no `ports:`      | Security group: 22 from your IP, 8000 open                |
| Host LAN IP                         | EC2 public IPv4 address                                   |

Install Docker on Ubuntu:

```bash
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER   # log out and back in
```

Then follow steps 1 to 3 above and open `http://<ec2-public-ip>:8000/health`.

## Troubleshooting

| Symptom                                       | Fix                                                                                          |
|-----------------------------------------------|----------------------------------------------------------------------------------------------|
| `"llm":"error"`                               | Model not pulled. Run `docker compose exec ollama ollama pull qwen2.5:0.5b`, wait 10 seconds |
| `"db":"error"`                                | Check `docker compose logs db`; confirm `DATABASE_URL` matches the `POSTGRES_*` values       |
| Works on `localhost`, times out on the IP     | Allow inbound TCP 8000 in Windows Firewall (or the EC2 security group)                       |
| `port is already allocated` on 8000           | Stop the other stack: `docker compose down` in the other folder                              |
| `/ask` returns 500                            | Model not ready; pull it and retry                                                           |
| Password changed but DB still rejects login   | Volume keeps the old password. Run `docker compose down -v` and start again                  |

Useful commands:

```powershell
docker compose ps
docker compose logs -f api
docker compose down          # stop, keep data
docker compose down -v       # stop and delete volumes (data loss)
```

## Submission screenshots (`docs/`)

1. `docker compose ps` showing all 5 services running
2. `/health` returning `{"status":"ok","db":"ok","llm":"ok"}` using the host IP
3. The `/ask` answer for a real question
4. `Test-NetConnection` results: 5432, 6379, 6333 closed; 8000 open
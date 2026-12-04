# Deployment Runbook: RAG API (git push to live URL)

**Owner:** <your name>   **Date:** <date>   **Version:** 1.0
**Environment:** local Docker on Windows (PowerShell). The "server" is the PC running Docker Desktop. Live URL: http://localhost:8000
Note: tested on local Docker. The AWS/CloudWatch steps in section 7 are documented but were not executed.

Replace these in the commands: `<REPO_URL>` = your GitHub repo, `<project-folder>` = the folder containing docker-compose.yml, `<branch>` = the branch you deploy (for example main), `<path-to>` = the folder holding this runbook's `scripts` folder.

## 1. Prerequisites

| Software | Check command |
|---|---|
| Git | `git --version` |
| Docker Desktop, running ("Engine running") | `docker compose version` |
| Ollama + model | `ollama pull llama3.2:1b` then `ollama list` |
| Port 8000 free | `netstat -ano | findstr :8000` (prints nothing) |

Once per PowerShell window: `Set-ExecutionPolicy -Scope Process Bypass`

## 2. Environment variables

Create `.env` in `<project-folder>` (never commit it):

| Variable | Example | Meaning |
|---|---|---|
| POSTGRES_USER / POSTGRES_PASSWORD / POSTGRES_DB | rag / MyPass123 / rag | Database setup |
| DATABASE_URL | postgresql://rag:MyPass123@db:5432/rag | API to database (same password) |
| REDIS_URL | redis://redis:6379/0 | Celery broker |
| QDRANT_URL | http://qdrant:6333 | Vector store |
| JWT_SECRET | 64 random hex characters | Signs login tokens |
| LLM_PROVIDER | ollama | LLM used |
| OLLAMA_BASE_URL | http://host.docker.internal:11434 | How containers reach Ollama |
| OLLAMA_MODEL | llama3.2:1b | Must match `ollama list` |

Make a secret: `python -c "import secrets; print(secrets.token_hex(32))"`

## 3. Server setup (one time)

```powershell
# 1. Start Docker Desktop and Ollama
# 2. Get the code
git clone <REPO_URL> <project-folder>
cd <project-folder>
# 3. Create and fill the .env file
notepad .env
```
Expected: `ls` shows docker-compose.yml and .env.

## 4. Deploy (every release)

Developer, on their machine:
```powershell
git add .
git commit -m "my change"
git push origin <branch>
```
Server, inside `<project-folder>`:
```powershell
git rev-parse --short HEAD          # write this down: it is your rollback point
git pull origin <branch>
docker compose up -d --build
docker compose ps                   # all services Up / healthy
```
Wait about 30 seconds, then run the smoke tests.

## 5. Smoke tests

```powershell
curl.exe http://localhost:8000/health
```
Expected: `{"status":"ok","db":"ok","llm":"ok"}`

```powershell
<path-to>\scripts\smoke_test.ps1
```
Expected: PASS lines and `ALL SMOKE TESTS PASSED`.
Then open http://localhost:8000/docs, log in and ask one real question. You must get an answer with sources.

## 6. Rollback

Use when the smoke tests fail after a deploy.
```powershell
cd <project-folder>
git log --oneline -5                 # find the good commit (the one you wrote down)
git checkout <good-commit>
docker compose up -d --build
curl.exe http://localhost:8000/health
```
To return to the latest code later: `git checkout <branch>` then `git pull`.
Never run `docker compose down -v` (it deletes the database).

## 7. Reading logs

On local Docker (used here):
```powershell
docker compose ps
docker compose logs --tail=100 api
docker compose logs -f api worker
docker compose logs api | Select-String "ERROR|Traceback"
docker compose logs --since 30m api
```
On AWS (CloudWatch, for a real EC2 deployment): AWS Console, CloudWatch, Logs, Log groups, open the log group, open a log stream. For errors use Logs Insights with: `fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc | limit 50`. From a terminal: `aws logs tail <log-group> --follow`.
Every request log has a `request_id`; search for it to follow one request.

## 8. Troubleshooting (5 most common failures)

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | `error during connect` / cannot connect to Docker daemon | Docker Desktop not running | Start Docker Desktop, wait for "Engine running" |
| 2 | `port is already allocated` on 8000 | Another app or old container uses 8000 | `docker compose down` (no -v), or `netstat -ano \| findstr :8000` and stop that process |
| 3 | `no configuration file provided: not found` | Command run outside the project folder | `cd <project-folder>` (must contain docker-compose.yml) |
| 4 | `/health` shows `"db":"error"` or 503 | Wrong DB values in `.env`, or db still starting | Make POSTGRES_PASSWORD equal the password in DATABASE_URL; `docker compose logs db`; `docker compose up -d` |
| 5 | `/health` shows `"llm":"error"` | Ollama not running, model missing, or wrong OLLAMA_BASE_URL | Start Ollama; `ollama pull llama3.2:1b`; check `.env`; `docker compose restart api` |

## 9. Revision history

| Version | Change | Reason |
|---|---|---|
| 1.0 | First draft | n/a |
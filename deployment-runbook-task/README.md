# Task 1: Deployment Runbook

A step-by-step runbook for deploying the RAG API, from `git push` to a working live URL, plus the peer feedback notes used to improve it.

**Environment used:** local Docker on Windows (PowerShell). No AWS account is needed. The "server" is the PC running Docker Desktop, and the live URL is `http://localhost:8000`.

**Expected result:** `http://localhost:8000/health` returns

```json
{"status":"ok","db":"ok","llm":"ok"}
```

## Folder structure

```
deployment-runbook-task/
├── README.md               This file
├── docs/
│   ├── runbook.md          The runbook (SUBMIT)
│   └── peer-feedback.md    Peer test notes (SUBMIT)
└── scripts/
    └── smoke_test.ps1      Smoke test used by the runbook
```

## What the runbook covers

| Section in `runbook.md` | Content |
|---|---|
| 1. Prerequisites | Git, Docker Desktop, Ollama and its model, free port 8000 |
| 2. Environment variables | Every `.env` variable with an example and its meaning |
| 3. Server setup | One-time clone and `.env` creation |
| 4. Deploy | `git push`, then pull and `docker compose up -d --build` |
| 5. Smoke tests | `/health` check and `smoke_test.ps1` |
| 6. Rollback | Go back to the last good commit and restart |
| 7. Reading logs | `docker compose logs` commands, plus the CloudWatch steps for AWS |
| 8. Troubleshooting | Table of the 5 most common failures |
| 9. Revision history | Changes made after the peer test |

## Software required

- Git
- Docker Desktop (running)
- Ollama, with the model `llama3.2:1b` (`ollama pull llama3.2:1b`)
- PowerShell (built into Windows)

## How to use it

1. Open `docs/runbook.md` and replace the placeholders (`<your name>`, `<date>`, `<REPO_URL>`, `<project-folder>`, `<branch>`, `<path-to>`).
2. Follow the runbook from section 1 to section 5 in your RAG project folder (the one with `docker-compose.yml`).
3. Run the smoke test:
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\scripts\smoke_test.ps1
   ```
   Expected output:
   ```
   PASS  /health -> {"status":"ok","db":"ok","llm":"ok"}
   PASS  /docs (200)
   ALL SMOKE TESTS PASSED
   ```
   To also check that login is enforced, add the endpoint: `.\scripts\smoke_test.ps1 -ProtectedPath /chat -Method POST`

## Peer review process

1. Give your peer only `docs/runbook.md`.
2. The peer follows it alone. You do not help, you only watch.
3. Write every stuck point in `docs/peer-feedback.md` (section, exact error, minutes lost).
4. Fix `runbook.md` for each stuck point, change the version to 1.1, add a row to the revision history, and fill the "Fixes made" table in `peer-feedback.md`.

## Submission

Submit these two files:

- `docs/runbook.md`
- `docs/peer-feedback.md`

## Notes

- The AWS and CloudWatch steps are documented in the runbook but were not executed, because no AWS account was used.
- Never commit your `.env` file or put real passwords in the runbook.
- Never run `docker compose down -v`. It deletes the database volume.
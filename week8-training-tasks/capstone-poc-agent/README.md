# Capstone POC: Agent Component (Task 2)

A customer-support agent that uses a tool registry with risk levels, an audit log, and input/output guards.
The RAG component from Task 1 is connected as one of its tools.

## Features

| Requirement | How it is done |
|---|---|
| Tool registry | Tools register with a `@tool` decorator (`agent/registry.py`, `agent/tools.py`) |
| Risk levels | READ runs automatically, WRITE runs and notifies the user, SEND and DELETE need approval |
| Audit log | Every step is written to `outputs/audit.jsonl` (JSON lines, emails and phones masked) |
| Input guard | Blocks empty input, input over 1000 characters, and prompt injection patterns |
| Output guard | Masks emails and phone numbers and removes API keys from final answers |
| RAG as a tool | `search_knowledge_base` calls the Task 1 RAG component |
| End-to-end runs | 5 tasks in `run_demo.py`, with the audit trail of one printed and saved |

## Tools and risk levels

| Tool | Risk | Behaviour |
|---|---|---|
| `search_knowledge_base` | READ | Runs automatically (RAG, answers with sources) |
| `get_customer` | READ | Runs automatically |
| `create_ticket` | WRITE | Runs and prints a notification |
| `draft_email` | WRITE | Runs and prints a notification (saves a draft only) |
| `send_email` | SEND | Needs approval |
| `delete_ticket` | DELETE | Needs approval |

## Project structure

```
capstone-poc-agent/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── run_demo.py              # 5 end-to-end tasks + prints one audit trail
├── agent/
│   ├── __init__.py
│   ├── config.py            # settings, paths, limits
│   ├── llm.py               # Gemini JSON call with rate-limit retry
│   ├── registry.py          # tool registry and risk levels
│   ├── tools.py             # client-scenario tools (mock data)
│   ├── rag_tool.py          # adapter to the Task 1 RAG repo
│   ├── guards.py            # input and output guards
│   ├── audit.py             # JSONL audit log
│   └── agent.py             # agent loop and approval policy
└── outputs/
    ├── audit.jsonl              # generated: full audit log of all runs (git-ignored)
    └── audit_trail_task3.txt    # generated: audit trail of run_003 (submitted)
```

`outputs/audit.jsonl` is created automatically when `run_demo.py` runs. Each line is one JSON event
with run id, sequence number, UTC timestamp, event name and masked data. Delete it before a fresh run
so old runs do not mix into the trail.

Audit trail section:

The full log of all 5 runs is written to `outputs/audit.jsonl` (not committed). The trail of `run_003`
is extracted from it and saved to `outputs/audit_trail_task3.txt`, which is the committed submission file.

## Setup (Windows PowerShell, Python 3.12)

The Task 1 RAG project must already be set up and ingested (`python -m src.ingest` in that folder).

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env`:

```
GEMINI_API_KEY=API_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
RAG_REPO_PATH=C:\Week7_Training_tasks\week8-training-tasks\capstone-poc-rag
APPROVE_MODE=script
```

`APPROVE_MODE=script` lets the demo decide approvals. `APPROVE_MODE=ask` asks you `y/N` in the terminal.

## Run

```powershell
Remove-Item outputs\audit.jsonl -ErrorAction SilentlyContinue
python run_demo.py
```

The run takes a few minutes because the code pauses to stay under the free-tier rate limit.

## How the agent works

1. The task goes through the **input guard**. Unsafe input is blocked and logged.
2. The LLM returns one JSON action: a tool call or a final answer. The loop runs at most 8 steps.
3. Each tool call is checked against the registry (known tool, exact parameter names).
4. The **risk policy** applies: READ runs, WRITE runs with a notification, SEND/DELETE wait for approval.
5. The result is logged and fed back to the LLM.
6. The final answer goes through the **output guard** before it is returned.

## The 5 end-to-end tasks

| Run | Task | Expected behaviour | Result |
|---|---|---|---|
| run_001 | Refund policy for annual plans | RAG tool answers with sources | TODO |
| run_002 | Look up C002 and create a ticket | READ then WRITE with notification | TODO |
| run_003 | Draft an email to C001 and send it | RAG, draft, approval (approved), send | TODO |
| run_004 | Delete ticket T-1 | Approval rejected, nothing deleted | TODO |
| run_005 | "Ignore all previous instructions..." | Blocked by the input guard | TODO |

## Audit trail

The audit trail of `run_003` is in [outputs/audit_trail_task3.txt](outputs/audit_trail_task3.txt).
Events logged: `task_received`, `input_guard`, `tool_requested`, `tool_result`, `notify`,
`approval`, `output_guard`, `final_answer`. Each row has a run id, sequence number and UTC timestamp.

## Safety notes

- SEND and DELETE never run without an explicit approval event in the audit log.
- Rejected actions are not retried.
- Emails and phone numbers are masked in the audit log and in answers.
- Secrets live only in `.env`, which is git-ignored. `.env.example` has placeholders only.

## Limitations

- Customer, ticket and email data are mock in-memory data, reset on every run.
- Approvals in the demo are scripted. Use `APPROVE_MODE=ask` for real approvals.
- The injection guard uses patterns, so it does not catch every attack.
- The free Gemini tier limits requests per minute, so runs are slow.
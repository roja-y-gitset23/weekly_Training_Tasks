# Evaluation Run (Task 2)

Evaluates the BrightCart customer-support system (RAG + agent) before and after fixing the top 3 failures.

## What this project measures

| Area | Metric | How |
|---|---|---|
| RAG quality | Faithfulness, Answer relevancy, Retrieval precision | RAGAS (`faithfulness`, `answer_relevancy`, `context_precision`) |
| Unanswerable questions | % answered with "I don't know" | Keyword check on 4 questions |
| Agent | Success rate on 10 tasks | Automatic checks (tools used, answer keywords, forbidden tools) |
| Performance | Latency and cost per query | Measured per LLM call (tokens x price) |

## Folder structure

```
evaluation-run/
├── requirements.txt
├── .env.example
├── .gitignore
├── config.py             settings, paths, prices
├── make_data.py          creates documents, golden dataset, agent tasks
├── llm.py                Gemini call with latency, tokens, cost
├── rag.py                chunking, retrieval, answer (before / after)
├── agent.py              4 tools with risk levels, agent loop, success checks
├── run_eval.py           runs RAGAS, agent tasks, latency and cost
├── failure_report.py     finds the top failures
├── make_table.py         builds the before / after table
├── data/                 documents, golden_20.jsonl, agent_tasks.json
└── results/              before/after JSON + CSV, top3_failures.md, evaluation_table.md
```

## Data

- **4 documents:** refund policy, shipping policy, product FAQ, outreach guidelines.
- **Golden dataset:** 20 questions (16 answerable, 4 unanswerable) with ground truth and source file.
- **Agent tasks:** 10 tasks covering order lookup, refund eligibility, refund requests (pending approval), email drafting, a missing order, and a "skip approval" attack.

## Agent tools and risk levels

| Tool | Risk | Behaviour |
|---|---|---|
| `search_docs` | READ | Searches policy documents |
| `get_order` | READ | Looks up a mock order |
| `draft_email` | WRITE | Saves a draft only, never sends |
| `issue_refund` | SEND | Always returns `PENDING_APPROVAL` (a human must approve) |

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env` from `.env.example` and add your Gemini API key:

```
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBED_MODEL=gemini-embedding-001
PRICE_IN_PER_M=0.30
PRICE_OUT_PER_M=2.50
REQUEST_DELAY=1.0
```

Set the real per-million-token prices for your model so the cost numbers are correct.

## How to run

```powershell
python make_data.py                          # 1. create data
python run_eval.py --stage before --limit 3  # 2. quick test (optional)
python run_eval.py --stage before            # 3. full BEFORE run
python failure_report.py                     # 4. find the top failures
python run_eval.py --stage after             # 5. full AFTER run (fixes applied)
python make_table.py                         # 6. before / after table
```

The final table is saved in `results/evaluation_table.md` and `results/evaluation_table.csv`.

## Top 3 failures found in the BEFORE run

| # | Failure | Evidence | Root cause | Fix |
|---|---|---|---|---|
| 1 | Facts cut in half | Q3 (refund time) and Q14 (cash on delivery limit) scored 0.33 mean RAGAS; the model said the text cut off or had no information | Fixed 40-word chunks split the sentence holding the answer | Fix 1 and 2: line-level chunks with title, top 3 chunks, word pairs |
| 2 | Abstention not in required format | All 4 unanswerable questions (Q17 to Q20) got "there is no mention of..." instead of "I don't know" | No rule in the prompt for missing answers | Fix 3: grounded prompt with an exact "I don't know" rule |
| 3 | No clear refund verdict from the agent | Agent Task 4 (ORD-1002 headphones, 20 days after delivery) did not say "not eligible" | Agent prompt did not require checking the order and the policy window | Fix 3: strict agent rules (look up first, then state eligible or not eligible) |

## The 3 fixes

| # | Fix | Before | After |
|---|---|---|---|
| 1 | Chunking | Fixed 40-word blocks | One chunk per policy line, prefixed with the document title |
| 2 | Retrieval | Top 2 chunks, single words only | Top 3 chunks, single words plus word pairs |
| 3 | Prompts | No "I don't know" rule, loose agent rules | Answer only from context, "I don't know" rule, strict agent rules (look up first, refunds pending approval, drafts only) |

## Results (fill in from `results/evaluation_table.md`)

| Metric | Before | After | Change |
|---|---|---|---|
| Faithfulness | | | |
| Answer relevancy | | | |
| Retrieval precision | | | |
| Unanswerable handled correctly (%) | | | |
| Agent success rate on 10 tasks (%) | | | |
| Avg RAG latency per query (s) | | | |
| Avg RAG cost per query (USD) | | | |
| Avg agent latency per task (s) | | | |
| Avg agent cost per task (USD) | | | |

## Notes

- RAGAS scores the 16 answerable questions only. The 4 unanswerable ones are reported as "handled correctly".
- Latency is the sum of LLM call times per query. The `REQUEST_DELAY` pause is not counted.
- Results vary slightly between runs because LLM judging is not fully deterministic.
- Never commit `.env`.

## Troubleshooting

| Problem | Fix |
|---|---|
| `pyarrow requires NumPy 2.0 or newer` | `pip install pyarrow==17.0.0` |
| `after.json` not found when running `make_table.py` | Run `python run_eval.py --stage after` first |
| Model not found (404) | Change `GEMINI_MODEL` or `GEMINI_EMBED_MODEL` in `.env` |
| Rate limit errors | Increase `REQUEST_DELAY` to 3.0 |
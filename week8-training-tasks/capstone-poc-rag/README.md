# Capstone POC: RAG Component (Task 1)

A Retrieval-Augmented Generation (RAG) component that answers questions from client documents.
Answers are grounded in the documents, cite their sources, and say "I don't know" when the answer is not found.

## Features

| Requirement | How it is done |
|---|---|
| Ingestion with metadata | Each chunk stores source, page, chunk number, doc type, file hash and ingest time |
| Incremental hashing | SHA-256 per file. Unchanged files are skipped, changed files are re-indexed, removed files are deleted |
| Hybrid search | Vector search (embeddings) + BM25 keyword search, merged with Reciprocal Rank Fusion |
| Reranker | Cross-encoder rerank of the top 20 candidates (switchable, compared in the results below) |
| Grounded answer | Prompt allows only the retrieved context, requires `[n]` citations, and a fixed "I don't know" reply |
| Testing | 10 questions (8 in the documents, 2 not) with a results table |

## Project structure

```
capstone-poc-rag/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── make_sample_data.py     # creates sample client docs + test questions
├── data/client_docs/       # client documents (md, txt, pdf, docx)
├── src/
│   ├── config.py           # settings and paths
│   ├── ingest.py           # chunking, metadata, incremental hashing
│   ├── retrieve.py         # hybrid search + reranker
│   ├── llm.py              # Gemini call with rate-limit retry
│   ├── answer.py           # grounded prompt, sources, "I don't know" rule
│   └── evaluate.py         # runs the 10 questions, writes the table
├── tests/questions.json    # the 10 test questions
├── outputs/test_table.md   # generated test table
└── storage/                # generated index (git-ignored)
```

## Setup (Windows PowerShell, Python 3.12)

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then put your GEMINI_API_KEY in .env
```

## Run

```powershell
python make_sample_data.py     # skip if you already have real client documents
python -m src.ingest           # build the index
python -m src.ingest           # run again: everything is skipped (incremental hashing)
python -m src.answer "What is the refund policy for annual plans?"
python -m src.evaluate         # writes outputs/test_table.md (takes 2-3 minutes)
```

## How it works

1. **Ingest**: read files, split into 800-character chunks (150 overlap), embed with
   `all-MiniLM-L6-v2`, store with metadata. A manifest (`storage/manifest.json`) keeps each file hash.
2. **Retrieve**: top 20 from vector search and top 20 from BM25 are fused with RRF.
   The cross-encoder `ms-marco-MiniLM-L-6-v2` then reranks them and the top 5 are used.
3. **Answer**: the 5 chunks are sent to the LLM as numbered context. The prompt allows only
   that context, requires citations, and defines the exact reply
   `I don't know based on the provided documents.` when the answer is missing.
4. **Evaluate**: each question is run with and without the reranker. A question passes when
   an in-document question gets an answer with sources, or an out-of-document question gets "I don't know".
   Answers are also checked by hand against the expected answer.

## Incremental hashing proof

| Run | Result |
|---|---|
| 1st ingest | TODO e.g. `{'new': 5, 'updated': 0, 'skipped': 0, 'deleted': 0}` |
| 2nd ingest (no change) | TODO e.g. `{'new': 0, 'updated': 0, 'skipped': 5, 'deleted': 0}` |
| After editing one file | TODO e.g. `{'new': 0, 'updated': 1, 'skipped': 4, 'deleted': 0}` |

## Test results (10 questions)

Full table: [outputs/test_table.md](outputs/test_table.md)

| Setting | Passed |
|---|---|
| With reranker | TODO /10 |
| Without reranker | TODO /10 |

**Decision:** TODO (keep the reranker if it passes more questions, otherwise turn it off with `USE_RERANKER=false`).

## Failures and notes

TODO: list each failed question and the reason, for example:
- Q#: wrong chunk retrieved / answer split across two chunks / correct answer but wrong source /
  "I don't know" although the answer exists.
- Possible fixes: larger chunk overlap, retrieve more chunks, rewrite the question before searching.

## Limitations

- Free-tier Gemini limits requests per minute, so the evaluation pauses between questions.
- Scanned PDFs without a text layer are not supported (no OCR).
- The pass/fail check is a heuristic, so answers still need a manual check.
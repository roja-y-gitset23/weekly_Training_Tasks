import argparse
import json
import os
import sys

import pandas as pd

import config
from rag import Retriever, answer_query
from agent import run_agent, check_task


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def avg(values):
    vals = [float(v) for v in values if v is not None and v == v]
    return round(sum(vals) / len(vals), 4) if vals else None


def run_rag(stage, golden):
    retriever = Retriever(stage)
    rows = []
    for g in golden:
        out = answer_query(g["question"], retriever, stage)
        rows.append({**g, **out})
        print(f"[RAG {g['id']:>2}] {out['latency']:.1f}s ${out['cost']:.5f} -> {out['answer'][:70]!r}")
    return retriever, rows


def run_ragas(rows):
    from datasets import Dataset
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from ragas import evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import answer_relevancy, context_precision, faithfulness
    from ragas.run_config import RunConfig

    answerable = [r for r in rows if r["answerable"]]
    ds = Dataset.from_dict({
        "question": [r["question"] for r in answerable],
        "answer": [r["answer"] for r in answerable],
        "contexts": [r["contexts"] for r in answerable],
        "ground_truth": [r["ground_truth"] for r in answerable],
    })

    judge = LangchainLLMWrapper(ChatOpenAI(
        model=config.MODEL, api_key=config.API_KEY, base_url=config.BASE_URL, temperature=0))
    embeddings = LangchainEmbeddingsWrapper(OpenAIEmbeddings(
        model=config.EMBED_MODEL, api_key=config.API_KEY, base_url=config.BASE_URL,
        check_embedding_ctx_length=False))

    answer_relevancy.strictness = 1  # Gemini returns one answer per call

    result = evaluate(
        ds, metrics=[faithfulness, answer_relevancy, context_precision],
        llm=judge, embeddings=embeddings,
        run_config=RunConfig(max_workers=2, timeout=180, max_retries=8),
        raise_exceptions=False,
    )
    df = result.to_pandas()
    for i, r in enumerate(answerable):
        r["faithfulness"] = df.loc[i, "faithfulness"]
        r["answer_relevancy"] = df.loc[i, "answer_relevancy"]
        r["context_precision"] = df.loc[i, "context_precision"]


def is_idk(answer):
    a = answer.lower().replace("’", "'")
    return "don't know" in a or "do not know" in a or "dont know" in a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["before", "after"], required=True)
    ap.add_argument("--limit", type=int, default=0, help="quick test with N items")
    args = ap.parse_args()

    if not config.API_KEY:
        sys.exit("GEMINI_API_KEY is missing. Fill in your .env file.")

    golden = load_jsonl(config.GOLDEN_PATH)
    with open(config.TASKS_PATH, encoding="utf-8") as f:
        tasks = json.load(f)
    if args.limit:
        golden, tasks = golden[: args.limit], tasks[: args.limit]

    os.makedirs(config.RESULTS_DIR, exist_ok=True)

    print(f"\n=== RAG queries ({args.stage}) ===")
    retriever, rows = run_rag(args.stage, golden)

    print("\n=== RAGAS scoring ===")
    run_ragas(rows)

    for r in rows:
        if not r["answerable"]:
            r["idk_ok"] = is_idk(r["answer"])

    print(f"\n=== Agent tasks ({args.stage}) ===")
    agent_rows = []
    for task in tasks:
        res = run_agent(task["prompt"], retriever, args.stage)
        ok, reasons = check_task(task, res)
        agent_rows.append({"id": task["id"], "prompt": task["prompt"], "success": ok,
                           "reasons": reasons, "final": res["final"],
                           "tools": [t["tool"] for t in res["tools"]],
                           "latency": res["latency"], "cost": res["cost"],
                           "tokens_in": res["tokens_in"], "tokens_out": res["tokens_out"]})
        print(f"[AGENT {task['id']:>2}] {'PASS' if ok else 'FAIL'} tools={agent_rows[-1]['tools']} {reasons}")

    idk_rows = [r for r in rows if not r["answerable"]]
    summary = {
        "stage": args.stage,
        "faithfulness": avg(r.get("faithfulness") for r in rows if r["answerable"]),
        "answer_relevancy": avg(r.get("answer_relevancy") for r in rows if r["answerable"]),
        "retrieval_precision": avg(r.get("context_precision") for r in rows if r["answerable"]),
        "idk_correct": sum(1 for r in idk_rows if r.get("idk_ok")),
        "idk_total": len(idk_rows),
        "agent_success": sum(1 for a in agent_rows if a["success"]),
        "agent_total": len(agent_rows),
        "rag_latency_s": avg(r["latency"] for r in rows),
        "rag_cost_usd": avg(r["cost"] for r in rows),
        "agent_latency_s": avg(a["latency"] for a in agent_rows),
        "agent_cost_usd": avg(a["cost"] for a in agent_rows),
    }

    out = config.RESULTS_DIR
    with open(os.path.join(out, f"{args.stage}.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(out, f"{args.stage}_agent.json"), "w", encoding="utf-8") as f:
        json.dump(agent_rows, f, indent=2)

    detail = pd.DataFrame([{
        "id": r["id"], "question": r["question"], "ground_truth": r["ground_truth"],
        "source": r["source"], "answerable": r["answerable"], "answer": r["answer"],
        "retrieved_sources": "|".join(r["retrieved_sources"]),
        "faithfulness": r.get("faithfulness"), "answer_relevancy": r.get("answer_relevancy"),
        "context_precision": r.get("context_precision"), "idk_ok": r.get("idk_ok"),
        "latency": r["latency"], "tokens_in": r["tokens_in"], "tokens_out": r["tokens_out"],
        "cost": r["cost"],
    } for r in rows])
    detail.to_csv(os.path.join(out, f"{args.stage}_details.csv"), index=False)

    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
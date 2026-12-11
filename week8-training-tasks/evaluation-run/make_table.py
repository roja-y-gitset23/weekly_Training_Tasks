import json
import os

import pandas as pd

import config


def load(stage):
    with open(os.path.join(config.RESULTS_DIR, f"{stage}.json"), encoding="utf-8") as f:
        return json.load(f)


b, a = load("before"), load("after")


def pct(s):
    return round(100 * s["agent_success"] / s["agent_total"], 1)


rows = [
    ("Faithfulness (RAGAS)", b["faithfulness"], a["faithfulness"]),
    ("Answer relevancy (RAGAS)", b["answer_relevancy"], a["answer_relevancy"]),
    ("Retrieval precision (RAGAS context precision)", b["retrieval_precision"], a["retrieval_precision"]),
    ("Unanswerable handled correctly (%)", round(100 * b["idk_correct"] / b["idk_total"], 1),
     round(100 * a["idk_correct"] / a["idk_total"], 1)),
    ("Agent success rate on 10 tasks (%)", pct(b), pct(a)),
    ("Avg RAG latency per query (s)", b["rag_latency_s"], a["rag_latency_s"]),
    ("Avg RAG cost per query (USD)", b["rag_cost_usd"], a["rag_cost_usd"]),
    ("Avg agent latency per task (s)", b["agent_latency_s"], a["agent_latency_s"]),
    ("Avg agent cost per task (USD)", b["agent_cost_usd"], a["agent_cost_usd"]),
]

df = pd.DataFrame([{
    "Metric": m, "Before": x, "After": y,
    "Change": round(y - x, 4) if x is not None and y is not None else None,
} for m, x, y in rows])

df.to_csv(os.path.join(config.RESULTS_DIR, "evaluation_table.csv"), index=False)

md = ["| Metric | Before | After | Change |", "|---|---|---|---|"]
for _, r in df.iterrows():
    md.append(f"| {r['Metric']} | {r['Before']} | {r['After']} | {r['Change']} |")
text = "\n".join(md)

with open(os.path.join(config.RESULTS_DIR, "evaluation_table.md"), "w", encoding="utf-8") as f:
    f.write(text)

print(text)
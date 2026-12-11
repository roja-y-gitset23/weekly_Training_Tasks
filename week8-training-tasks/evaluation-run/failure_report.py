import json
import os

import pandas as pd

import config

details = pd.read_csv(os.path.join(config.RESULTS_DIR, "before_details.csv"))
with open(os.path.join(config.RESULTS_DIR, "before_agent.json"), encoding="utf-8") as f:
    agent = json.load(f)

answerable_fail = []
abstain_fail = []

for _, r in details.iterrows():
    sources = str(r["retrieved_sources"]).split("|")
    if r["answerable"]:
        scores = [r["faithfulness"], r["answer_relevancy"], r["context_precision"]]
        scores = [s for s in scores if pd.notna(s)]
        score = sum(scores) / len(scores) if scores else 0.0
        if r["source"] not in sources:
            cause = "Retrieval miss: right document not retrieved (Fix 1 and 2: chunking, top_k)"
        elif pd.notna(r["context_precision"]) and r["context_precision"] < 0.5:
            cause = "Noisy context: relevant chunk ranked too low (Fix 1 and 2)"
        elif pd.notna(r["faithfulness"]) and r["faithfulness"] < 0.7:
            cause = "Unfaithful answer: claims not in context (Fix 3: grounded prompt)"
        else:
            cause = "Answer quality"
        answerable_fail.append((score, r["id"], r["question"], r["answer"], cause))
    elif not r["idk_ok"]:
        cause = ("Abstention not in required format: the model said the context has no answer "
                 "but did not reply \"I don't know\" (Fix 3: grounded prompt)")
        abstain_fail.append((0.0, r["id"], r["question"], r["answer"], cause))

answerable_fail.sort(key=lambda x: x[0])

lines = ["# Failure report (before fixes)", ""]

lines += [f"## Abstention failures: {len(abstain_fail)} of 4 unanswerable questions", ""]
for _, qid, q, a, cause in abstain_fail:
    lines += [f"- Q{qid}: {q}", f"  - Answer: {a}", f"  - Cause: {cause}"]

lines += ["", "## Lowest-scoring answerable questions (RAGAS)", ""]
for score, qid, q, a, cause in answerable_fail[:3]:
    lines += [f"### Q{qid}: {q}", f"- Mean RAGAS score: {score:.2f}", f"- Answer: {a}",
              f"- Cause: {cause}", ""]

lines += ["## Failed agent tasks", ""]
failed_agent = [a for a in agent if not a["success"]]
if not failed_agent:
    lines.append("- none")
for a in failed_agent:
    lines.append(f"- Task {a['id']}: {a['prompt']} -> {a['reasons']}")

text = "\n".join(lines)
print(text)
with open(os.path.join(config.RESULTS_DIR, "top3_failures.md"), "w", encoding="utf-8") as f:
    f.write(text)
import json
import time
from pathlib import Path
from src.answer import answer, IDK
from src.config import ROOT

qs = json.loads((ROOT / "tests" / "questions.json").read_text(encoding="utf-8"))

def run(use_reranker):
    rows, passed = [], 0
    for i, item in enumerate(qs, 1):
        r = answer(item["q"], use_reranker=use_reranker)
        time.sleep(5)  # stay under 15 requests/minute (Gemini free tier)
        said_idk = IDK in r["answer"]
        ok = said_idk if not item["in_docs"] else (not said_idk and bool(r["sources"]))
        passed += ok
        rows.append((i, item["q"], item["expected"], r["answer"].replace("\n", " ")[:200],
                     "; ".join(r["sources"]) or "-", "PASS" if ok else "FAIL"))
        print(f"  Q{i}/{len(qs)} done")
    return rows, passed

out = ["# 10-Question Test Table\n"]
for label, flag in (("With reranker", True), ("Without reranker", False)):
    print(f"\nRunning: {label}")
    rows, passed = run(flag)
    out.append(f"\n## {label}: {passed}/{len(qs)} passed\n")
    out.append("| # | Question | Expected | Actual answer | Sources | Result |")
    out.append("|---|----------|----------|---------------|---------|--------|")
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    out.append("\n**Failures / notes:** (fill in: wrong chunk retrieved, missing source, hallucination, etc.)\n")

(ROOT / "outputs" / "test_table.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
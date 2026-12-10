from src.retrieve import hybrid_search
from src.llm import generate

IDK = "I don't know based on the provided documents."

PROMPT = """You are a support assistant for a client. Answer ONLY using the context below.

Rules:
1. Use only facts found in the context. Do not use outside knowledge.
2. Cite every claim with its source tag like [1], [2].
3. If the context does not contain the answer, reply exactly: "{idk}"
4. Keep the answer short and clear.

Context:
{context}

Question: {question}

Answer:"""

def answer(question: str, k=5, use_reranker=None):
    hits = hybrid_search(question, k=k, use_reranker=use_reranker)
    if not hits:
        return {"answer": IDK, "sources": [], "hits": []}
    context = "\n\n".join(
        f"[{i+1}] (source: {h['meta']['source']}, page {h['meta']['page']})\n{h['text']}"
        for i, h in enumerate(hits)
    )
    text = generate(PROMPT.format(idk=IDK, context=context, question=question))
    sources = sorted({f"{h['meta']['source']} p.{h['meta']['page']}" for h in hits}) if IDK not in text else []
    return {"answer": text, "sources": sources, "hits": hits}

if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "What is the refund policy?"
    r = answer(q)
    print(r["answer"], "\nSources:", r["sources"])
import re
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder
from src.config import *
from src.ingest import get_collection, embedder

_reranker = None
def reranker():
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(RERANK_MODEL)
    return _reranker

def tok(t): return re.findall(r"\w+", t.lower())

def hybrid_search(query, k=5, fetch=20, use_reranker=None, rrf_k=60):
    use_reranker = USE_RERANKER if use_reranker is None else use_reranker
    col = get_collection()
    data = col.get(include=["documents", "metadatas"])
    ids, docs, metas = data["ids"], data["documents"], data["metadatas"]
    if not ids:
        return []

    # 1) vector search
    qemb = embedder().encode([query], normalize_embeddings=True).tolist()
    vres = col.query(query_embeddings=qemb, n_results=min(fetch, len(ids)))
    vec_rank = {cid: r for r, cid in enumerate(vres["ids"][0])}

    # 2) BM25 keyword search
    bm25 = BM25Okapi([tok(d) for d in docs])
    scores = bm25.get_scores(tok(query))
    bm_top = sorted(range(len(ids)), key=lambda i: scores[i], reverse=True)[:fetch]
    bm_rank = {ids[i]: r for r, i in enumerate(bm_top)}

    # 3) Reciprocal Rank Fusion
    fused = {}
    for rank_map in (vec_rank, bm_rank):
        for cid, r in rank_map.items():
            fused[cid] = fused.get(cid, 0) + 1 / (rrf_k + r + 1)
    top = sorted(fused, key=fused.get, reverse=True)[:fetch]

    idx = {cid: i for i, cid in enumerate(ids)}
    cands = [{"id": c, "text": docs[idx[c]], "meta": metas[idx[c]], "score": fused[c]} for c in top]

    # 4) optional cross-encoder rerank
    if use_reranker and cands:
        s = reranker().predict([(query, c["text"]) for c in cands])
        for c, sc in zip(cands, s):
            c["score"] = float(sc)
        cands.sort(key=lambda c: c["score"], reverse=True)
    return cands[:k]
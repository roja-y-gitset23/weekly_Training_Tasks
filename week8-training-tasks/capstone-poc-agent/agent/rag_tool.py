import sys
from agent.config import RAG_REPO_PATH

def ask_rag(question: str) -> dict:
    if not RAG_REPO_PATH:
        return {"answer": "RAG_REPO_PATH is not set", "sources": []}
    if RAG_REPO_PATH not in sys.path:
        sys.path.insert(0, RAG_REPO_PATH)
    from src.answer import answer        # Task 1 component
    r = answer(question)
    return {"answer": r["answer"], "sources": r["sources"]}
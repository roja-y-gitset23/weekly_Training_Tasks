import glob
import os

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import config
import llm


def load_docs():
    docs = []
    for path in sorted(glob.glob(os.path.join(config.DOCS_DIR, "*.txt"))):
        with open(path, encoding="utf-8") as f:
            docs.append((os.path.basename(path), f.read()))
    return docs


def build_chunks(stage):
    chunks = []
    for name, text in load_docs():
        if stage == "before":
            # Fixed 40-word blocks: can cut a fact in half
            words = text.split()
            for i in range(0, len(words), 40):
                chunks.append({"source": name, "text": " ".join(words[i:i + 40])})
        else:
            # FIX 1: one chunk per policy line, prefixed with the document title
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            title = lines[0]
            for line in lines[1:]:
                body = line[2:] if line.startswith("- ") else line
                chunks.append({"source": name, "text": f"{title}: {body}"})
    return chunks


class Retriever:
    def __init__(self, stage):
        self.chunks = build_chunks(stage)
        # FIX 2: word pairs and top 3 instead of single words and top 1-2
        ngram = (1, 1) if stage == "before" else (1, 2)
        self.k = 2 if stage == "before" else 3
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=ngram, sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in self.chunks])

    def search(self, query):
        sims = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        top = sims.argsort()[::-1][: self.k]
        return [self.chunks[i] for i in top]


BEFORE_SYSTEM = "You are a helpful assistant. Use the context to answer the question."

# FIX 3: grounded prompt with an "I don't know" rule
AFTER_SYSTEM = (
    "You are BrightCart's support assistant. Answer ONLY from the context. "
    "If the context does not contain the answer, reply exactly: I don't know. "
    "Do not use outside knowledge. Answer in one or two short sentences."
)


def answer_query(question, retriever, stage):
    chunks = retriever.search(question)
    context = "\n\n".join(f"[{c['source']}] {c['text']}" for c in chunks)
    system = AFTER_SYSTEM if stage == "after" else BEFORE_SYSTEM
    result = llm.chat([
        {"role": "system", "content": system},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
    ])
    return {
        "answer": result["text"].strip(),
        "contexts": [c["text"] for c in chunks],
        "retrieved_sources": sorted({c["source"] for c in chunks}),
        "latency": result["latency"],
        "tokens_in": result["tokens_in"],
        "tokens_out": result["tokens_out"],
        "cost": result["cost"],
    }
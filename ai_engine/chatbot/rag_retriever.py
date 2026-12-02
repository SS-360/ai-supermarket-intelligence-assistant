"""Hybrid FAISS + TF-IDF RAG Retriever over Supermarket Knowledge Base & Product Docs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

KB_DIR = Path(__file__).resolve().parents[1] / "knowledge_base"


@dataclass
class RetrievedChunk:
    source: str
    section: str
    content: str
    score: float


class KnowledgeBaseRAG:
    """Indexes markdown store policies, FAQs, and aisle guides into a FAISS dense cosine index."""

    def __init__(self, kb_dir: Path = KB_DIR):
        self.kb_dir = kb_dir
        self.chunks: List[RetrievedChunk] = []
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.index: faiss.IndexFlatIP | None = None
        self._build_index()

    def _load_chunks(self) -> List[RetrievedChunk]:
        chunks: List[RetrievedChunk] = []
        if not self.kb_dir.exists():
            return chunks

        for md_file in sorted(self.kb_dir.glob("*.md")):
            text = md_file.read_text(encoding="utf-8")
            sections = text.split("\n## ")
            for idx, sec in enumerate(sections):
                clean = sec.strip()
                if not clean:
                    continue
                lines = clean.splitlines()
                title = lines[0].lstrip("# ").strip()
                body = "\n".join(lines[1:]).strip() if len(lines) > 1 else clean
                full_text = f"{title}\n{body}".strip()
                chunks.append(
                    RetrievedChunk(
                        source=md_file.name,
                        section=title,
                        content=full_text,
                        score=0.0,
                    )
                )
        return chunks

    def _build_index(self) -> None:
        self.chunks = self._load_chunks()
        if not self.chunks:
            return
        corpus = [c.content for c in self.chunks]
        matrix = self.vectorizer.fit_transform(corpus).astype(np.float32).toarray()
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        normalized = matrix / norms

        dim = normalized.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(normalized)

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.08) -> List[RetrievedChunk]:
        if not self.index or not self.chunks or not query.strip():
            return []
        q_vec = self.vectorizer.transform([query]).astype(np.float32).toarray()
        norm = np.linalg.norm(q_vec, axis=1, keepdims=True)
        if norm[0, 0] == 0:
            return []
        q_vec = q_vec / norm
        scores, indices = self.index.search(q_vec, min(top_k, len(self.chunks)))

        results: List[RetrievedChunk] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or float(score) < min_score:
                continue
            chunk = self.chunks[int(idx)]
            results.append(
                RetrievedChunk(
                    source=chunk.source,
                    section=chunk.section,
                    content=chunk.content,
                    score=round(float(score), 4),
                )
            )
        return results


_rag_singleton: KnowledgeBaseRAG | None = None


def get_rag_retriever() -> KnowledgeBaseRAG:
    global _rag_singleton
    if _rag_singleton is None:
        _rag_singleton = KnowledgeBaseRAG()
    return _rag_singleton

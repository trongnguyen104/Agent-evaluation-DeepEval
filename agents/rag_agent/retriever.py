"""
retriever.py
------------
Retriever don gian dung TF-IDF (scikit-learn) tren cac file .md trong data/kb.
Khong can vector DB ngoai hay embedding API -> chay offline, phu hop lam demo.

Don vi index: moi "chunk" la 1 doan van tach theo dau "## " (heading cap 2)
trong tung file markdown, giup retrieval tra ve ngu canh du nho de citation
chinh xac (tranh ca mot file dai lam retrieval_context).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import KB_DIR  # noqa: E402


@dataclass
class Chunk:
    source_file: str
    heading: str
    text: str

    @property
    def full_text(self) -> str:
        return f"[{self.source_file} | {self.heading}]\n{self.text}"


def _split_into_chunks(file_path: Path) -> List[Chunk]:
    raw = file_path.read_text(encoding="utf-8")
    # Tach theo heading "## " (giu lai heading o dau moi chunk)
    parts = re.split(r"(?m)^## ", raw)
    chunks: List[Chunk] = []
    for part in parts[1:]:  # bo qua phan truoc heading dau tien (title "# ...")
        lines = part.strip().split("\n", 1)
        heading = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else ""
        if body:
            chunks.append(Chunk(source_file=file_path.name, heading=heading, text=body))
    return chunks


class KnowledgeBaseRetriever:
    """Load toan bo .md trong KB_DIR, tach chunk, dung TF-IDF de tra ve
    top-k chunk lien quan nhat voi 1 cau hoi."""

    def __init__(self, kb_dir: Path = KB_DIR):
        self.kb_dir = kb_dir
        self.chunks: List[Chunk] = []
        for md_file in sorted(self.kb_dir.glob("*.md")):
            self.chunks.extend(_split_into_chunks(md_file))

        if not self.chunks:
            raise RuntimeError(f"Khong tim thay chunk nao trong {self.kb_dir} (.md)")

        self._vectorizer = TfidfVectorizer(stop_words=None)
        self._matrix = self._vectorizer.fit_transform([c.text for c in self.chunks])

    def retrieve(self, query: str, top_k: int = 3) -> List[Chunk]:
        query_vec = self._vectorizer.transform([query])
        sims = cosine_similarity(query_vec, self._matrix)[0]
        top_idx = sims.argsort()[::-1][:top_k]
        return [self.chunks[i] for i in top_idx if sims[i] > 0]


if __name__ == "__main__":
    # Chay thu: python agents/rag_agent/retriever.py
    retriever = KnowledgeBaseRetriever()
    print(f"Da index {len(retriever.chunks)} chunk tu {retriever.kb_dir}")
    test_query = "ADC2 co dung duoc cung luc voi WiFi khong?"
    results = retriever.retrieve(test_query, top_k=2)
    for c in results:
        print("---")
        print(c.full_text[:300])

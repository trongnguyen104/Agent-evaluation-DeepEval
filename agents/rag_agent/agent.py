"""
agent.py (RAG agent)
---------------------
Agent hoi-dap tai lieu ky thuat dung kien truc RAG co ban:
  1) Retrieve: lay top-k chunk lien quan tu KnowledgeBaseRetriever (TF-IDF).
  2) Generate: dua chunk + cau hoi vao LLM (Anthropic Claude) de sinh cau tra loi.

Neu khong co ANTHROPIC_API_KEY, agent se fallback ve che do "extractive":
tra ve nguyen van chunk lien quan nhat kem canh bao, de pipeline van chay
duoc va co actual_output ma khong can key (phuc vu test rieng phan retrieval).

Output tra ve la RagResult, chua ca actual_output va retrieval_context
-> map thang sang LLMTestCase cua DeepEval.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import ANTHROPIC_API_KEY  # noqa: E402
from agents.rag_agent.retriever import KnowledgeBaseRetriever, Chunk  # noqa: E402

SYSTEM_PROMPT = (
    "Ban la tro ly ky thuat dien tu. Chi duoc tra loi dua tren NGU CANH duoc cung cap "
    "ben duoi. Neu ngu canh khong du thong tin de tra loi, phai noi ro la khong co du "
    "thong tin trong tai lieu, KHONG duoc bia dat so lieu hay thong so ky thuat. "
    "Tra loi ngan gon, chinh xac, uu tien dang so lieu/bang neu phu hop."
)


@dataclass
class RagResult:
    input: str
    actual_output: str
    retrieval_context: List[str] = field(default_factory=list)
    used_llm: bool = False


class RagAgent:
    def __init__(self, top_k: int = 3):
        self.retriever = KnowledgeBaseRetriever()
        self.top_k = top_k
        self._client = None
        if ANTHROPIC_API_KEY:
            try:
                import anthropic

                self._client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            except ImportError:
                self._client = None

    def _build_context_block(self, chunks: List[Chunk]) -> str:
        return "\n\n".join(f"--- Nguon: {c.source_file} ({c.heading}) ---\n{c.text}" for c in chunks)

    def _generate_with_llm(self, query: str, context_block: str) -> str:
        message = self._client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"NGU CANH:\n{context_block}\n\nCAU HOI: {query}",
                }
            ],
        )
        return "".join(block.text for block in message.content if hasattr(block, "text"))

    def _generate_fallback(self, query: str, chunks: List[Chunk]) -> str:
        if not chunks:
            return "Khong tim thay thong tin lien quan trong tai lieu."
        top = chunks[0]
        return (
            f"[CHE DO FALLBACK - khong co ANTHROPIC_API_KEY, tra ve trich doan goc]\n"
            f"Nguon: {top.source_file} ({top.heading})\n{top.text}"
        )

    def ask(self, query: str) -> RagResult:
        chunks = self.retriever.retrieve(query, top_k=self.top_k)
        retrieval_context = [c.full_text for c in chunks]

        if self._client is not None:
            context_block = self._build_context_block(chunks)
            answer = self._generate_with_llm(query, context_block)
            used_llm = True
        else:
            answer = self._generate_fallback(query, chunks)
            used_llm = False

        return RagResult(
            input=query,
            actual_output=answer,
            retrieval_context=retrieval_context,
            used_llm=used_llm,
        )


if __name__ == "__main__":
    agent = RagAgent()
    result = agent.ask("ADC2 trên ESP32 có dùng được cùng lúc với WiFi không?")
    print("used_llm:", result.used_llm)
    print("actual_output:\n", result.actual_output)
    print("\nretrieval_context:")
    for ctx in result.retrieval_context:
        print(" -", ctx[:120].replace("\n", " "))

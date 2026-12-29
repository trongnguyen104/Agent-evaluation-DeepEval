"""Chay mot TestCaseSpec qua Agent va chuan hoa ket qua de cham diem sau."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from schema import AgentType, TestCaseSpec

logger = logging.getLogger(__name__)


@dataclass
class AgentResult:
    """Ket qua mot luot chay.

    Khi Agent loi ky thuat: error la ten loai loi, actual_output la None va ca nay
    khong duoc cham diem. Tool bao loi nghiep vu (ok=False) khong phai loi ky thuat.
    """

    id: str
    agent: AgentType
    actual_output: Optional[str] = None
    retrieval_context: List[str] = field(default_factory=list)
    tools_called: List[Dict[str, Any]] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


class BaseAgentAdapter:
    """Boc mot Agent co ham ask(query), dung chung cho Agent RAG va Tool."""

    def __init__(self, agent: Any):
        self._agent = agent

    def run(self, spec: TestCaseSpec) -> AgentResult:
        if spec.agent not in ("rag", "tool"):
            raise ValueError(f"Loai agent khong ho tro: {spec.agent!r} (ca {spec.id})")

        try:
            # Chi truyen cau hoi, de dap an va du lieu tham chieu khong lot vao Agent.
            raw = self._agent.ask(spec.input)
        except Exception as exc:  # noqa: BLE001 - mot ca loi khong duoc lam dung ca luot chay
            # Chi giu ten loai loi: noi dung loi API co the chua key hoac du lieu rieng.
            error = type(exc).__name__
            logger.warning("Ca %s loi khi goi Agent: %s", spec.id, error)
            return AgentResult(id=spec.id, agent=spec.agent, error=error)

        result = AgentResult(id=spec.id, agent=spec.agent, actual_output=raw.actual_output)
        if spec.agent == "rag":
            result.retrieval_context = list(raw.retrieval_context)
            result.meta = {"used_llm": raw.used_llm}
        else:
            result.tools_called = [
                {"name": c.name, "input_parameters": c.input_parameters, "output": c.output}
                for c in raw.tools_called
            ]
            result.meta = {"routing_mode": raw.routing_mode}
        return result

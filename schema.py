"""
schema.py
---------
Dinh nghia schema test case dung chung cho ca 2 agent, va ham chuyen doi
sang deepeval.dataset.Golden (schema "goc" cua DeepEval 4.3.7).

QUAN TRONG - khong tu bia field cho Golden:
Golden (deepeval.dataset.Golden) la pydantic BaseModel CHI co cac field:
    input, expected_output, context, expected_tools, expected_labels,
    expectations, additional_metadata, comments, custom_column_key_values,
    actual_output, retrieval_context, tools_called
-> KHONG co san field "tags" hay "difficulty". Du lieu nghiep vu nay duoc
   luu trong additional_metadata (Dict) de khong pha schema goc, van doc/ghi
   duoc qua JSON/CSV binh thuong va van truy xuat duoc khi lam Reporter.

File schema cua chung ta (TestCaseSpec) la lop trung gian: de nguoi viet tay
30 case va Synthesizer sinh case deu dung chung 1 dinh dang JSON, truoc khi
nap vao EvaluationDataset.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from deepeval.dataset import Golden
from deepeval.test_case import ToolCall

AgentType = Literal["rag", "tool"]
Difficulty = Literal["easy", "medium", "hard"]


@dataclass
class TestCaseSpec:
    """1 dong trong bo test case viet tay hoac sinh tu Synthesizer.

    Fields:
        id                 : ma dinh danh duy nhat, vi du "RAG-001", "TOOL-014"
        agent               : "rag" hoac "tool" - biet dung agent nao de chay
        input               : cau hoi / yeu cau dau vao
        expected_output     : cau tra loi tham chieu (dung cho GEval/Faithfulness...)
        expected_tools      : danh sach ten tool PHAI duoc goi (chi dung cho agent="tool")
        context             : ngu canh nen tang (ground-truth) - dung khi biet
                              truoc doan van ban se tra loi dung, phuc vu
                              ContextualPrecision/Recall
        tags                : nhan phan loai tu do, vi du ["esp32", "adc"]
        difficulty          : "easy" | "medium" | "hard"
        source              : "handwritten" hoac "synthetic" - de Reporter tach rieng
        notes               : ghi chu tu do cho nguoi cham tay
    """

    # Ngan pytest tu dong thu collect class nay nhu mot test class (vi ten
    # bat dau bang "Test") moi khi schema.py duoc import trong thu muc tests/.
    __test__ = False

    id: str
    agent: AgentType
    input: str
    expected_output: Optional[str] = None
    expected_tools: List[str] = field(default_factory=list)
    context: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    difficulty: Difficulty = "medium"
    source: Literal["handwritten", "synthetic"] = "handwritten"
    notes: str = ""

    def to_golden(self) -> Golden:
        """Chuyen TestCaseSpec -> deepeval.dataset.Golden that su."""
        return Golden(
            input=self.input,
            expected_output=self.expected_output,
            context=self.context or None,
            expected_tools=[ToolCall(name=t) for t in self.expected_tools] or None,
            additional_metadata={
                "id": self.id,
                "agent": self.agent,
                "tags": self.tags,
                "difficulty": self.difficulty,
                "source": self.source,
                "notes": self.notes,
            },
        )

    @staticmethod
    def from_golden(golden: Golden, fallback_agent: AgentType = "rag") -> "TestCaseSpec":
        """Chieu nguoc lai: tu Golden (vi du sau khi Synthesizer sinh ra, hoac
        pull tu file) -> TestCaseSpec de thong nhat xu ly trong Reporter."""
        meta = golden.additional_metadata or {}
        return TestCaseSpec(
            id=meta.get("id", "UNKNOWN"),
            agent=meta.get("agent", fallback_agent),
            input=golden.input,
            expected_output=golden.expected_output,
            expected_tools=[t.name for t in (golden.expected_tools or [])],
            context=golden.context or [],
            tags=meta.get("tags", []),
            difficulty=meta.get("difficulty", "medium"),
            source=meta.get("source", "synthetic"),
            notes=meta.get("notes", ""),
        )


def load_testcase_specs(path: Path) -> List[TestCaseSpec]:
    """Doc file JSON (list of dict) -> list[TestCaseSpec]."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return [TestCaseSpec(**item) for item in raw]


def save_testcase_specs(specs: List[TestCaseSpec], path: Path) -> None:
    """Ghi list[TestCaseSpec] -> file JSON (de nguoi dung sua tay bang text editor)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    data = [asdict(s) for s in specs]
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def specs_to_goldens(specs: List[TestCaseSpec]) -> List[Golden]:
    return [s.to_golden() for s in specs]


if __name__ == "__main__":
    # Demo nhanh: tao 1 spec, chuyen qua Golden roi chuyen nguoc lai
    spec = TestCaseSpec(
        id="DEMO-001",
        agent="rag",
        input="ADC2 tren ESP32 co dung duoc cung luc voi WiFi khong?",
        expected_output="Khong, ADC2 bi driver WiFi chiem dung nen khong dung dong thoi duoc.",
        context=["ADC2: 10 kenh ..., khong dung duoc cung luc voi WiFi vi ADC2 bi driver WiFi chiem dung."],
        tags=["esp32", "adc", "wifi"],
        difficulty="medium",
    )
    g = spec.to_golden()
    print("Golden:", g.model_dump_json(indent=2, exclude_none=True))
    back = TestCaseSpec.from_golden(g)
    print("\nRound-trip TestCaseSpec:", back)

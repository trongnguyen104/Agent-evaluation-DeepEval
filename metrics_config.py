"""
metrics_config.py
-------------------
Dinh nghia bo metric DeepEval dung de cham diem 2 agent. Tach rieng file nay
(khong nhet thang vao test) de script Reporter va file test pytest dung
CHUNG mot dinh nghia, tranh lech nguong/metric giua 2 noi.

RAG agent (dung 5 metric chuan cua DeepEval cho RAG - theo tai lieu
deepeval.com/docs/guides-rag-evaluation):
    - AnswerRelevancyMetric      : cau tra loi co dung trong tam cau hoi khong (khong can expected_output)
    - FaithfulnessMetric         : cau tra loi co bam sat retrieval_context, khong bia dat (khong can expected_output)
    - ContextualRelevancyMetric  : cac chunk retrieve duoc co lien quan cau hoi khong (khong can expected_output)
    - ContextualPrecisionMetric  : chunk lien quan co duoc xep hang cao hon chunk nhieu khong (CAN expected_output)
    - ContextualRecallMetric     : chunk retrieve co bao phu du expected_output khong (CAN expected_output)

Tool agent (dung metric agentic):
    - ToolCorrectnessMetric      : tools_called co khop expected_tools khong (deterministic, khong can LLM judge
                                   neu khong dung available_tools)
    - GEval (Correctness)        : actual_output co dung noi dung so voi expected_output khong (LLM judge)

Tat ca deu nhan `threshold` tu config.METRIC_THRESHOLD de dong bo 1 noi duy nhat.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import JUDGE_MODEL, METRIC_THRESHOLD  # noqa: E402

from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
    GEval,
    ToolCorrectnessMetric,
)
from deepeval.test_case import SingleTurnParams


def build_rag_metrics(threshold: float = METRIC_THRESHOLD) -> List:
    """5 metric RAG chuan. Can ca retrieval_context (tu agent) va expected_output
    + context (tu golden) de du du lieu cho ContextualPrecision/Recall."""
    return [
        AnswerRelevancyMetric(threshold=threshold, model=JUDGE_MODEL, include_reason=True),
        FaithfulnessMetric(threshold=threshold, model=JUDGE_MODEL, include_reason=True),
        ContextualRelevancyMetric(threshold=threshold, model=JUDGE_MODEL, include_reason=True),
        ContextualPrecisionMetric(threshold=threshold, model=JUDGE_MODEL, include_reason=True),
        ContextualRecallMetric(threshold=threshold, model=JUDGE_MODEL, include_reason=True),
    ]


def build_tool_metrics(threshold: float = METRIC_THRESHOLD) -> List:
    """ToolCorrectness (deterministic, khong can judge LLM neu khong truyen
    available_tools) + GEval Correctness (can judge LLM) de kiem tra noi dung
    cau tra loi co dung voi expected_output khong, khong chi la goi dung tool."""
    tool_correctness = ToolCorrectnessMetric(threshold=threshold, include_reason=True)

    correctness_geval = GEval(
        name="Correctness",
        criteria=(
            "Danh gia xem 'actual_output' co dung ve mat noi dung so voi "
            "'expected_output' hay khong. Chap nhan cach dien dat khac nhau "
            "mien la thong tin cot loi (so lieu, trang thai, ket qua) khop nhau. "
            "Neu actual_output bia dat thong tin khong co trong expected_output "
            "hoac tu choi tra loi khi expected_output co cau tra loi ro rang, cham diem thap."
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
        ],
        threshold=threshold,
        model=JUDGE_MODEL,
    )
    return [tool_correctness, correctness_geval]


if __name__ == "__main__":
    print("RAG metrics:", [m.__class__.__name__ for m in build_rag_metrics()])
    print("Tool metrics:", [m.__class__.__name__ if not isinstance(m, GEval) else f"GEval({m.name})" for m in build_tool_metrics()])

"""
tests/test_agents.py
----------------------
Bo test pytest + DeepEval chinh thuc cho 2 agent, chay bang:

    deepeval test run tests/test_agents.py          (khuyen nghi - co log/report cua DeepEval)
    hoac
    pytest tests/test_agents.py -v                   (chay nhu pytest thuong)

Quy trinh moi case:
    1. Doc TestCaseSpec tu data/testcases/handwritten_cases.json
    2. Chay dung agent (RAG hoac Tool) voi spec.input -> co actual_output that
    3. Dung LLMTestCase (name=spec.id de de tra cuu trong Reporter)
    4. assert_test() voi bo metric tuong ung (metrics_config.py)

CAN OPENAI_API_KEY cho MOI test trong file nay, KE CA test_tool_agent_tool_correctness_only.
Da kiem chung thuc te tren deepeval==4.3.7: ToolCorrectnessMetric.__init__() goi
initialize_model() vo dieu kien (deepeval/metrics/tool_correctness/tool_correctness.py:106),
bat ke include_reason=True/False hay co available_tools hay khong -> metric nay
VAN CAN mot judge-LLM san sang ngay luc khoi tao, du phan tinh diem cot loi
(so sanh tools_called voi expected_tools) la deterministic, khong goi LLM khi
cham diem. Neu truoc day doc tai lieu thay "Tool Correctness mostly khong dung
LLM" va nghi khong can key - dieu do chi dung cho LUC CHAM DIEM, khong dung cho
LUC KHOI TAO. Vi vay KHONG CO cach nao chay bat ky test nao trong file nay ma
thieu OPENAI_API_KEY.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import HANDWRITTEN_CASES_PATH  # noqa: E402
from schema import TestCaseSpec, load_testcase_specs  # noqa: E402
from metrics_config import build_rag_metrics, build_tool_metrics  # noqa: E402
from agents.rag_agent.agent import RagAgent  # noqa: E402
from agents.tool_agent.agent import ToolAgent  # noqa: E402

from deepeval import assert_test
from deepeval.test_case import LLMTestCase, ToolCall


# ----------------------------------------------------------------------
# Fixtures dung chung 1 instance agent cho ca file test (tranh load lai
# TF-IDF retriever/model moi test case, rat ton thoi gian).
# ----------------------------------------------------------------------
@pytest.fixture(scope="session")
def rag_agent() -> RagAgent:
    return RagAgent()


@pytest.fixture(scope="session")
def tool_agent() -> ToolAgent:
    return ToolAgent()  # mode="auto"


def _load_specs() -> list["TestCaseSpec"]:
    if not HANDWRITTEN_CASES_PATH.exists():
        pytest.skip(
            f"Chua co {HANDWRITTEN_CASES_PATH}. "
            f"Chay `python scripts/make_handwritten_cases.py` truoc."
        )
    return load_testcase_specs(HANDWRITTEN_CASES_PATH)


ALL_SPECS = _load_specs() if HANDWRITTEN_CASES_PATH.exists() else []
RAG_SPECS = [s for s in ALL_SPECS if s.agent == "rag"]
TOOL_SPECS = [s for s in ALL_SPECS if s.agent == "tool"]


# ----------------------------------------------------------------------
# Test cho RAG agent: 5 metric (AnswerRelevancy, Faithfulness,
# ContextualRelevancy/Precision/Recall) - CAN OPENAI_API_KEY.
# ----------------------------------------------------------------------
@pytest.mark.parametrize("spec", RAG_SPECS, ids=[s.id for s in RAG_SPECS])
def test_rag_agent(spec: TestCaseSpec, rag_agent: RagAgent):
    result = rag_agent.ask(spec.input)

    test_case = LLMTestCase(
        name=spec.id,
        input=spec.input,
        actual_output=result.actual_output,
        expected_output=spec.expected_output,
        context=spec.context,
        retrieval_context=result.retrieval_context,
    )
    assert_test(test_case, build_rag_metrics())


# ----------------------------------------------------------------------
# Test cho Tool agent: ToolCorrectness (deterministic) + GEval Correctness
# (can OPENAI_API_KEY). ToolCorrectness mot minh co the chay khong can key
# neu khong truyen available_tools - xem test_tool_agent_tool_correctness_only.
# ----------------------------------------------------------------------
@pytest.mark.parametrize("spec", TOOL_SPECS, ids=[s.id for s in TOOL_SPECS])
def test_tool_agent(spec: TestCaseSpec, tool_agent: ToolAgent):
    result = tool_agent.ask(spec.input)

    test_case = LLMTestCase(
        name=spec.id,
        input=spec.input,
        actual_output=result.actual_output,
        expected_output=spec.expected_output,
        tools_called=[ToolCall(name=c.name, input_parameters=c.input_parameters) for c in result.tools_called],
        expected_tools=[ToolCall(name=t) for t in spec.expected_tools],
    )
    assert_test(test_case, build_tool_metrics())


# ----------------------------------------------------------------------
# Bien the "it metric hon": CHI cham ToolCorrectnessMetric (bo GEval Correctness),
# de giam 1 loi goi judge-LLM/case so voi test_tool_agent day du. VAN CAN
# OPENAI_API_KEY (xem ly do trong docstring dau file) - khong phai bien the
# "mien phi", chi la "re hon".
# ----------------------------------------------------------------------
@pytest.mark.parametrize("spec", TOOL_SPECS, ids=[s.id for s in TOOL_SPECS])
def test_tool_agent_tool_correctness_only(spec: TestCaseSpec, tool_agent: ToolAgent):
    from deepeval.metrics import ToolCorrectnessMetric

    result = tool_agent.ask(spec.input)
    test_case = LLMTestCase(
        name=spec.id,
        input=spec.input,
        actual_output=result.actual_output,
        tools_called=[ToolCall(name=c.name, input_parameters=c.input_parameters) for c in result.tools_called],
        expected_tools=[ToolCall(name=t) for t in spec.expected_tools],
    )
    metric = ToolCorrectnessMetric(threshold=0.5, include_reason=False)
    assert_test(test_case, [metric])

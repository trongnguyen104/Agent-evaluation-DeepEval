"""Test offline cho BaseAgentAdapter: dung Agent gia, khong can API key, chan mang."""
from __future__ import annotations

import socket
from types import SimpleNamespace

import pytest

from evaluation.adapters.base import BaseAgentAdapter
from schema import TestCaseSpec


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("Test offline khong duoc truy cap mang")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


class FakeAgent:
    """Ghi lai moi lan goi ask() va tra ve (hoac nem) ket qua dinh san."""

    def __init__(self, result):
        self.result = result
        self.calls = []

    def ask(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def make_spec(agent, **overrides):
    fields = {
        "id": f"{agent.upper()}-DEMO",
        "agent": agent,
        "input": "câu hỏi",
        "expected_output": "DAP AN THAM CHIEU",
        "expected_tools": ["tool_tham_chieu"],
        "context": ["CONTEXT THAM CHIEU"],
        "notes": "GHI CHU CHAM",
    }
    return TestCaseSpec(**{**fields, **overrides})


def rag_result(**overrides):
    fields = {"actual_output": "trả lời", "retrieval_context": ["đoạn 2", "đoạn 1"], "used_llm": False}
    return SimpleNamespace(**{**fields, **overrides})


def tool_result(*calls, actual_output="trả lời"):
    return SimpleNamespace(actual_output=actual_output, tools_called=list(calls), routing_mode="rule")


def test_asks_once_with_only_the_original_question():
    question = "  Thời tiết ở Đà Nẵng?\n "
    agent = FakeAgent(rag_result())

    BaseAgentAdapter(agent).run(make_spec("rag", input=question))

    assert agent.calls == [((question,), {})]


def test_rag_result_keeps_id_retrieved_order_and_mode():
    result = BaseAgentAdapter(FakeAgent(rag_result(used_llm=True))).run(make_spec("rag", id="RAG-007"))

    assert (result.id, result.agent) == ("RAG-007", "rag")
    assert result.actual_output == "trả lời"
    assert result.retrieval_context == ["đoạn 2", "đoạn 1"]
    assert result.tools_called == []
    assert result.meta == {"used_llm": True}
    assert result.error is None


def test_empty_retrieval_is_not_replaced_by_reference_context():
    result = BaseAgentAdapter(FakeAgent(rag_result(retrieval_context=[]))).run(make_spec("rag"))

    assert result.retrieval_context == []
    assert result.error is None


def test_tool_result_keeps_call_order_parameters_and_nested_output():
    order = {"ok": True, "data": {"order_id": "DH102", "items": [{"sku": "A", "qty": 2}]}}
    failed = {"ok": False, "error": "Khong the chia cho 0"}
    agent = FakeAgent(
        tool_result(
            SimpleNamespace(name="lookup_order", input_parameters={"order_id": "DH102"}, output=order),
            SimpleNamespace(name="calculate", input_parameters={"expression": "1 / 0"}, output=failed),
        )
    )

    result = BaseAgentAdapter(agent).run(make_spec("tool"))

    assert result.tools_called == [
        {"name": "lookup_order", "input_parameters": {"order_id": "DH102"}, "output": order},
        {"name": "calculate", "input_parameters": {"expression": "1 / 0"}, "output": failed},
    ]
    assert result.retrieval_context == []
    assert result.meta == {"routing_mode": "rule"}
    # Tool bao loi nghiep vu van la mot luot chay thanh cong.
    assert result.error is None


def test_no_tool_call_stays_empty():
    result = BaseAgentAdapter(FakeAgent(tool_result())).run(make_spec("tool"))

    assert result.tools_called == []
    assert result.error is None


@pytest.mark.parametrize("agent_type", ["rag", "tool"])
def test_technical_error_is_recorded_without_output_retry_or_secret(agent_type):
    agent = FakeAgent(TimeoutError("het gio, key=sk-bi-mat"))

    result = BaseAgentAdapter(agent).run(make_spec(agent_type))

    assert result.id == f"{agent_type.upper()}-DEMO"
    assert result.actual_output is None
    assert result.error == "TimeoutError"
    assert "sk-bi-mat" not in repr(result)
    assert len(agent.calls) == 1


def test_unknown_agent_type_is_rejected_before_asking():
    agent = FakeAgent(rag_result())

    with pytest.raises(ValueError, match="khac"):
        BaseAgentAdapter(agent).run(make_spec("khac"))

    assert agent.calls == []

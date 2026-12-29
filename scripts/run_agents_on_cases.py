"""
run_agents_on_cases.py
------------------------
Doc cac TestCaseSpec (tu handwritten_cases.json va/hoac synthetic_goldens.json),
chay dung agent tuong ung (RAG hoac Tool) de sinh actual_output / retrieval_context
/ tools_called, roi ghi ra 1 file JSON "da chay" (ready de Reporter cham diem).

Day la buoc trung gian giua "Golden" (ke hoach test) va "LLMTestCase" (ket qua
thuc te) theo dung trieu ly cua DeepEval: Golden khong tu co actual_output.

Chay:
    python scripts/run_agents_on_cases.py --source handwritten
    python scripts/run_agents_on_cases.py --source synthetic
    python scripts/run_agents_on_cases.py --source all
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATA_DIR, HANDWRITTEN_CASES_PATH, SYNTH_CASES_PATH  # noqa: E402
from schema import TestCaseSpec, load_testcase_specs  # noqa: E402
from agents.rag_agent.agent import RagAgent  # noqa: E402
from agents.tool_agent.agent import ToolAgent  # noqa: E402

RUN_RESULTS_PATH = DATA_DIR / "testcases" / "run_results.json"


def run_all(specs: List[TestCaseSpec]) -> List[dict]:
    rag_agent = RagAgent()
    tool_agent = ToolAgent()  # mode="auto": dung LLM neu co ANTHROPIC_API_KEY, khong thi rule-based

    results = []
    for spec in specs:
        if spec.agent == "rag":
            r = rag_agent.ask(spec.input)
            record = {
                "id": spec.id,
                "agent": spec.agent,
                "input": spec.input,
                "expected_output": spec.expected_output,
                "context": spec.context,
                "tags": spec.tags,
                "difficulty": spec.difficulty,
                "source": spec.source,
                "actual_output": r.actual_output,
                "retrieval_context": r.retrieval_context,
                "tools_called": [],
                "expected_tools": [],
                "meta": {"used_llm": r.used_llm},
            }
        else:  # agent == "tool"
            r = tool_agent.ask(spec.input)
            record = {
                "id": spec.id,
                "agent": spec.agent,
                "input": spec.input,
                "expected_output": spec.expected_output,
                "context": spec.context,
                "tags": spec.tags,
                "difficulty": spec.difficulty,
                "source": spec.source,
                "actual_output": r.actual_output,
                "retrieval_context": [],
                "tools_called": [
                    {"name": c.name, "input_parameters": c.input_parameters} for c in r.tools_called
                ],
                "expected_tools": spec.expected_tools,
                "meta": {"routing_mode": r.routing_mode},
            }
        results.append(record)
        print(f"[{spec.id}] ({spec.agent}) OK")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chay agent tren bo test case, sinh actual_output")
    parser.add_argument(
        "--source", choices=["handwritten", "synthetic", "all"], default="handwritten"
    )
    parser.add_argument("--output", type=str, default=str(RUN_RESULTS_PATH))
    args = parser.parse_args()

    specs: List[TestCaseSpec] = []
    if args.source in ("handwritten", "all"):
        if HANDWRITTEN_CASES_PATH.exists():
            specs += load_testcase_specs(HANDWRITTEN_CASES_PATH)
        else:
            print(f"CANH BAO: khong thay {HANDWRITTEN_CASES_PATH}, bo qua.")
    if args.source in ("synthetic", "all"):
        if SYNTH_CASES_PATH.exists():
            specs += load_testcase_specs(SYNTH_CASES_PATH)
        else:
            print(f"CANH BAO: khong thay {SYNTH_CASES_PATH}, bo qua (chay scripts/run_synthesizer.py truoc).")

    if not specs:
        print("Khong co test case nao de chay. Dung lai.")
        sys.exit(1)

    results = run_all(specs)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDa chay {len(results)} case, ket qua luu vao {output_path}")

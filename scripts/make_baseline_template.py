"""
make_baseline_template.py
----------------------------
Sinh file khung (template) de nguoi dung CHAM TAY 20/30 case, luu vao
reports/baseline/manual_scores_20cases.json.

Muc dich: co 1 baseline "nguoi cham" doc lap voi judge-LLM cua DeepEval,
de sau nay so sanh xem judge-LLM co cham "giong" nguoi khong (kiem tra
do tin cay cua metric tu dong).

Cach dung:
    1. Chay: python scripts/make_baseline_template.py
       -> sinh file JSON voi 20 case dau tien (uu tien lay deu ca RAG/Tool,
          deu ca 3 muc do kho) va cac truong diem de TRONG (null).
    2. Mo file do bang text editor, dien tay cac truong:
         - human_pass        : true/false - nguoi cham thay case nay dat hay khong
         - human_score       : 0.0 - 1.0 - diem tong the theo danh gia nguoi
         - human_notes       : ghi chu tu do (vi sao dat/khong dat)
    3. Chay lai script nay voi --run-agent de dien actual_output/tools_called
       THAT (lay tu agent那) vao file, giup nguoi cham co du lieu de doc truoc
       khi cham, thay vi cham "mu" chi dua vao expected_output.

QUAN TRONG: day la cham TAY, KHONG goi judge-LLM, KHONG can OPENAI_API_KEY.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import BASELINE_SCORES_PATH, HANDWRITTEN_CASES_PATH  # noqa: E402
from schema import TestCaseSpec, load_testcase_specs  # noqa: E402


def pick_20_balanced(specs: List[TestCaseSpec]) -> List[TestCaseSpec]:
    """Chon 20/30 case sao cho can doi ca agent (rag/tool) va do kho
    (easy/medium/hard), uu tien lay het cac case 'edge-case' (tags co
    'edge-case') vi day la cac case quan trong nhat can nguoi kiem tra tay."""
    edge_cases = [s for s in specs if "edge-case" in s.tags]
    rest = [s for s in specs if "edge-case" not in s.tags]

    # Uu tien edge-case truoc, roi lay thêm cho du 20, co gang can doi agent.
    selected = list(edge_cases)
    remaining_slots = 20 - len(selected)

    rest_rag = [s for s in rest if s.agent == "rag"]
    rest_tool = [s for s in rest if s.agent == "tool"]
    i = 0
    while remaining_slots > 0 and (rest_rag or rest_tool):
        if i % 2 == 0 and rest_rag:
            selected.append(rest_rag.pop(0))
            remaining_slots -= 1
        elif rest_tool:
            selected.append(rest_tool.pop(0))
            remaining_slots -= 1
        elif rest_rag:
            selected.append(rest_rag.pop(0))
            remaining_slots -= 1
        i += 1

    selected.sort(key=lambda s: s.id)
    return selected[:20]


def build_template(specs: List[TestCaseSpec], run_agent: bool) -> List[dict]:
    actual_outputs = {}
    if run_agent:
        from agents.rag_agent.agent import RagAgent
        from agents.tool_agent.agent import ToolAgent

        rag_agent = RagAgent()
        tool_agent = ToolAgent()
        for s in specs:
            if s.agent == "rag":
                r = rag_agent.ask(s.input)
                actual_outputs[s.id] = {"actual_output": r.actual_output, "retrieval_context": r.retrieval_context}
            else:
                r = tool_agent.ask(s.input)
                actual_outputs[s.id] = {
                    "actual_output": r.actual_output,
                    "tools_called": [c.name for c in r.tools_called],
                }

    rows = []
    for s in specs:
        row = {
            "id": s.id,
            "agent": s.agent,
            "difficulty": s.difficulty,
            "input": s.input,
            "expected_output": s.expected_output,
            "expected_tools": s.expected_tools,
            # --- Dien boi agent that (neu --run-agent), de nguoi cham doc truoc ---
            "actual_output": actual_outputs.get(s.id, {}).get("actual_output"),
            "retrieval_context": actual_outputs.get(s.id, {}).get("retrieval_context"),
            "tools_called": actual_outputs.get(s.id, {}).get("tools_called"),
            # --- CAC TRUONG NGUOI DUNG TU DIEN TAY (de null de dien) ---
            "human_pass": None,
            "human_score": None,
            "human_notes": "",
        }
        rows.append(row)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sinh khung JSON de cham tay 20 case baseline")
    parser.add_argument("--run-agent", action="store_true", help="Chay agent that de dien san actual_output")
    parser.add_argument("--output", type=str, default=str(BASELINE_SCORES_PATH))
    args = parser.parse_args()

    all_specs = load_testcase_specs(HANDWRITTEN_CASES_PATH)
    chosen = pick_20_balanced(all_specs)
    print(f"Da chon {len(chosen)} case: {[s.id for s in chosen]}")

    rows = build_template(chosen, run_agent=args.run_agent)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDa luu khung cham tay vao: {output_path}")
    print("=> Mo file nay va dien tay cac truong human_pass / human_score / human_notes.")

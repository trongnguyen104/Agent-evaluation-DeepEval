"""
run_reporter_baseline.py
---------------------------
Bien the Reporter KHONG CAN OPENAI_API_KEY / khong can goi judge-LLM that:
tong hop (1) diem cham TAY 20 case trong reports/baseline/manual_scores_20cases.json
va (2) ket qua ToolCorrectnessMetric deterministic (khong include_reason, tren
toan bo 15 case Tool) thanh 1 bao cao Markdown.

Day la Reporter dung duoc NGAY trong moi truong khong co quyen goi mang ra
OpenAI (vi du sandbox nay), dong vai tro "ban nhap" truoc khi co OPENAI_API_KEY
that de chay scripts/run_reporter.py (ban day du, 7 metric LLM-judge).

QUAN TRONG - khac biet voi run_reporter.py:
    - run_reporter.py       : dung evaluate() that, 7 metric LLM-judge (CAN OPENAI_API_KEY那)
    - run_reporter_baseline.py (file nay): dung diem NGUOI cham tay (human_score/human_pass)
      + ToolCorrectnessMetric deterministic (KHONG can judge LLM) -> chay duoc
      moi luc, moi noi, kem phan "doi chieu" de dien tay sau khi co ket qua
      judge-LLM that, nham tra loi cau hoi "judge-LLM co cham giong nguoi khong?"

Chay:
    python scripts/run_reporter_baseline.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import BASELINE_SCORES_PATH, HANDWRITTEN_CASES_PATH, REPORTS_DIR  # noqa: E402
from schema import TestCaseSpec, load_testcase_specs  # noqa: E402
from agents.tool_agent.agent import ToolAgent  # noqa: E402
from offline_stub_model import OfflineStubModel  # noqa: E402

from deepeval.metrics import ToolCorrectnessMetric
from deepeval.test_case import LLMTestCase, ToolCall


def run_tool_correctness_deterministic(specs: List[TestCaseSpec]) -> List[Dict]:
    """Cham ToolCorrectnessMetric tren tat ca case Tool, KHONG goi judge-LLM
    (include_reason=False, khong truyen available_tools) -> 100% deterministic,
    dua tren so khop tools_called vs expected_tools."""
    tool_agent = ToolAgent()
    results = []
    for spec in specs:
        if spec.agent != "tool":
            continue
        r = tool_agent.ask(spec.input)
        test_case = LLMTestCase(
            name=spec.id,
            input=spec.input,
            actual_output=r.actual_output,
            tools_called=[ToolCall(name=c.name, input_parameters=c.input_parameters) for c in r.tools_called],
            expected_tools=[ToolCall(name=t) for t in spec.expected_tools],
        )
        # model=OfflineStubModel(): tranh phu thuoc OPENAI_API_KEY that, vi
        # include_reason=False nen metric nay KHONG thuc su goi model.generate()
        # khi cham diem (chi so sanh tools_called vs expected_tools bang code
        # thuan Python) - xem offline_stub_model.py de biet chi tiet/gioi han.
        metric = ToolCorrectnessMetric(threshold=0.5, include_reason=False, model=OfflineStubModel())
        metric.measure(test_case)
        results.append(
            {
                "id": spec.id,
                "difficulty": spec.difficulty,
                "score": metric.score,
                "success": metric.is_successful(),
                "tools_called": [c.name for c in r.tools_called],
                "expected_tools": spec.expected_tools,
            }
        )
    return results


def render_markdown(baseline_rows: List[Dict], tool_correctness_rows: List[Dict]) -> str:
    lines = []
    lines.append("# Bao cao Baseline (khong can OPENAI_API_KEY)")
    lines.append("")
    lines.append(f"- Thoi gian chay: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(
        "- Bao cao nay gom 2 phan KHONG can goi judge-LLM that: "
        "(1) diem NGUOI CHAM TAY 20/30 case, (2) ToolCorrectnessMetric "
        "deterministic tren 15 case Tool."
    )
    lines.append(
        "- Khi co `OPENAI_API_KEY` that, chay `python scripts/run_reporter.py` "
        "de co bao cao day du 7 metric LLM-judge (AnswerRelevancy, Faithfulness, "
        "ContextualRelevancy/Precision/Recall, ToolCorrectness, GEval-Correctness)."
    )
    lines.append("")

    # --- Phan 1: baseline cham tay ---
    lines.append("## 1. Baseline cham tay (20/30 case)")
    lines.append("")
    n = len(baseline_rows)
    n_pass = sum(1 for r in baseline_rows if r["human_pass"])
    avg_score = sum(r["human_score"] for r in baseline_rows) / n
    lines.append(f"- So case da cham: **{n}**")
    lines.append(f"- So case PASS (theo nguoi cham): **{n_pass}** ({n_pass/n*100:.1f}%)")
    lines.append(f"- Diem trung binh (nguoi cham): **{avg_score:.3f}**")
    lines.append("")

    by_agent: Dict[str, List[Dict]] = {}
    for r in baseline_rows:
        by_agent.setdefault(r["agent"], []).append(r)
    lines.append("| Agent | So case | Pass | Ty le pass | Diem TB |")
    lines.append("|---|---|---|---|---|")
    for agent_name, rs in sorted(by_agent.items()):
        p = sum(1 for r in rs if r["human_pass"])
        avg = sum(r["human_score"] for r in rs) / len(rs)
        lines.append(f"| {agent_name} | {len(rs)} | {p} | {p/len(rs)*100:.1f}% | {avg:.3f} |")
    lines.append("")

    lines.append("### Chi tiet tung case (cham tay)")
    lines.append("")
    lines.append("| ID | Agent | Do kho | Pass | Diem | Ghi chu nguoi cham |")
    lines.append("|---|---|---|---|---|---|")
    for r in sorted(baseline_rows, key=lambda x: x["id"]):
        pass_str = "PASS" if r["human_pass"] else "FAIL"
        notes = (r["human_notes"] or "").replace("|", "/")
        lines.append(f"| {r['id']} | {r['agent']} | {r['difficulty']} | {pass_str} | {r['human_score']:.2f} | {notes} |")
    lines.append("")

    # --- Phan 2: ToolCorrectness deterministic ---
    lines.append("## 2. ToolCorrectnessMetric (deterministic, 15/15 case Tool)")
    lines.append("")
    n2 = len(tool_correctness_rows)
    n2_pass = sum(1 for r in tool_correctness_rows if r["success"])
    avg2 = sum(r["score"] for r in tool_correctness_rows) / n2
    lines.append(f"- So case: **{n2}**")
    lines.append(f"- Pass: **{n2_pass}** ({n2_pass/n2*100:.1f}%)")
    lines.append(f"- Diem trung binh: **{avg2:.3f}**")
    lines.append("")
    lines.append("| ID | Do kho | Score | Pass | Tools goi | Tools ky vong |")
    lines.append("|---|---|---|---|---|---|")
    for r in sorted(tool_correctness_rows, key=lambda x: x["id"]):
        pass_str = "PASS" if r["success"] else "FAIL"
        lines.append(
            f"| {r['id']} | {r['difficulty']} | {r['score']:.2f} | {pass_str} | "
            f"{', '.join(r['tools_called']) or '(khong goi tool)'} | "
            f"{', '.join(r['expected_tools']) or '(khong can tool)'} |"
        )
    lines.append("")

    # --- Phan 3: Doi chieu nguoi vs metric tu dong (phan co the dien them sau) ---
    lines.append("## 3. Doi chieu Nguoi cham vs ToolCorrectnessMetric (cho case Tool)")
    lines.append("")
    tc_by_id = {r["id"]: r for r in tool_correctness_rows}
    lines.append("| ID | Nguoi cham | ToolCorrectness | Khop nhau? |")
    lines.append("|---|---|---|---|")
    agree_count = 0
    compared = 0
    for r in baseline_rows:
        if r["agent"] != "tool" or r["id"] not in tc_by_id:
            continue
        tc = tc_by_id[r["id"]]
        human_pass = r["human_pass"]
        metric_pass = tc["success"]
        match = "Co" if human_pass == metric_pass else "KHONG"
        if human_pass == metric_pass:
            agree_count += 1
        compared += 1
        lines.append(
            f"| {r['id']} | {'PASS' if human_pass else 'FAIL'} ({r['human_score']:.2f}) | "
            f"{'PASS' if metric_pass else 'FAIL'} ({tc['score']:.2f}) | {match} |"
        )
    lines.append("")
    if compared:
        lines.append(f"- Ty le khop giua nguoi cham va ToolCorrectnessMetric: **{agree_count}/{compared}** ({agree_count/compared*100:.1f}%)")
        lines.append(
            "- Luu y: ToolCorrectnessMetric CHI kiem tra ten tool co khop expected_tools "
            "khong (mac dinh khong kiem tra input_parameters/output), nen no KHONG phat "
            "hien duoc loi sai tham so nhu case TOOL-004 (goi dung tool 'get_weather' "
            "nhung tham so city bi sai) - day la ly do nguoi cham tay van can thiet, "
            "khong the thay the hoan toan bang metric deterministic."
        )
    lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    if not BASELINE_SCORES_PATH.exists():
        print(f"Chua co {BASELINE_SCORES_PATH}. Chay scripts/make_baseline_template.py truoc va dien tay.")
        sys.exit(1)

    baseline_rows = json.loads(BASELINE_SCORES_PATH.read_text(encoding="utf-8"))
    missing = [r["id"] for r in baseline_rows if r.get("human_pass") is None]
    if missing:
        print(f"CANH BAO: cac case sau chua duoc cham tay (human_pass=null): {missing}")

    specs = load_testcase_specs(HANDWRITTEN_CASES_PATH)
    print("Dang chay ToolCorrectnessMetric (deterministic) tren 15 case Tool...")
    tool_correctness_rows = run_tool_correctness_deterministic(specs)

    md_content = render_markdown(baseline_rows, tool_correctness_rows)

    output_path = REPORTS_DIR / f"report_baseline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(md_content, encoding="utf-8")
    print(f"\nDa xuat bao cao baseline: {output_path}")

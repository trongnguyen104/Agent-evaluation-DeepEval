"""
run_reporter.py
------------------
Reporter dau tien cua pipeline: chay deepeval.evaluate() tren toan bo (hoac
mot phan) test case, roi xuat 1 file Markdown gom:
    1. Tom tat tong quan (tong so case, ty le pass, chia theo agent/do kho)
    2. Bang diem theo TUNG METRIC (trung binh, ty le pass cua rieng metric do)
    3. Bang diem theo TUNG CASE (moi case x moi metric x score x pass/fail)
    4. Chi tiet case FAIL (kem "reason" tu LLM judge de debug nhanh)

CAN OPENAI_API_KEY that (khong phai key gia) vi day la lan GOI THAT judge-LLM
de cham diem, khac voi cac lan test cau truc code truoc do.

Chay:
    python scripts/run_reporter.py --agent rag
    python scripts/run_reporter.py --agent tool
    python scripts/run_reporter.py --agent all
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import HANDWRITTEN_CASES_PATH, METRIC_THRESHOLD, REPORTS_DIR, require_openai_key  # noqa: E402
from schema import TestCaseSpec, load_testcase_specs  # noqa: E402
from metrics_config import build_rag_metrics, build_tool_metrics  # noqa: E402
from agents.rag_agent.agent import RagAgent  # noqa: E402
from agents.tool_agent.agent import ToolAgent  # noqa: E402

from deepeval import evaluate
from deepeval.evaluate import AsyncConfig, DisplayConfig
from deepeval.test_case import LLMTestCase, ToolCall


def build_test_cases(specs: List[TestCaseSpec], rag_agent: RagAgent, tool_agent: ToolAgent):
    """Chay dung agent cho tung spec, tra ve list (spec, LLMTestCase, metrics)."""
    bundles = []
    for spec in specs:
        if spec.agent == "rag":
            r = rag_agent.ask(spec.input)
            tc = LLMTestCase(
                name=spec.id,
                input=spec.input,
                actual_output=r.actual_output,
                expected_output=spec.expected_output,
                context=spec.context,
                retrieval_context=r.retrieval_context,
            )
            metrics = build_rag_metrics()
        else:
            r = tool_agent.ask(spec.input)
            tc = LLMTestCase(
                name=spec.id,
                input=spec.input,
                actual_output=r.actual_output,
                expected_output=spec.expected_output,
                tools_called=[ToolCall(name=c.name, input_parameters=c.input_parameters) for c in r.tools_called],
                expected_tools=[ToolCall(name=t) for t in spec.expected_tools],
            )
            metrics = build_tool_metrics()
        bundles.append((spec, tc, metrics))
    return bundles


def run_evaluation(specs: List[TestCaseSpec]):
    """Chay evaluate() RIENG cho tung case (vi RAG va Tool dung bo metric
    khac nhau, khong the gop chung 1 list metrics cho ca 2 loai test case
    trong 1 lan goi evaluate())."""
    require_openai_key()
    rag_agent = RagAgent()
    tool_agent = ToolAgent()

    bundles = build_test_cases(specs, rag_agent, tool_agent)

    # Gom test_case theo bo metric giong nhau de giam so lan goi evaluate().
    # RAG va Tool co 2 bo metric co dinh khac nhau (xem metrics_config.py)
    # nen gom thanh 2 nhom la du, khong can gom theo tung metric rieng le.
    rag_bundle = [(spec, tc) for spec, tc, metrics in bundles if spec.agent == "rag"]
    tool_bundle = [(spec, tc) for spec, tc, metrics in bundles if spec.agent == "tool"]

    all_results = []  # list of dict: {spec, test_result}

    if rag_bundle:
        print(f"Dang cham {len(rag_bundle)} case RAG bang 5 metric...")
        rag_test_cases = [tc for _, tc in rag_bundle]
        eval_result = evaluate(
            test_cases=rag_test_cases,
            metrics=build_rag_metrics(),
            display_config=DisplayConfig(show_indicator=True, print_results=False),
            async_config=AsyncConfig(run_async=True, max_concurrent=5),
        )
        spec_by_name = {spec.id: spec for spec, _ in rag_bundle}
        for test_result in eval_result.test_results:
            all_results.append({"spec": spec_by_name[test_result.name], "test_result": test_result})

    if tool_bundle:
        print(f"Dang cham {len(tool_bundle)} case Tool bang 2 metric...")
        tool_test_cases = [tc for _, tc in tool_bundle]
        eval_result = evaluate(
            test_cases=tool_test_cases,
            metrics=build_tool_metrics(),
            display_config=DisplayConfig(show_indicator=True, print_results=False),
            async_config=AsyncConfig(run_async=True, max_concurrent=5),
        )
        spec_by_name = {spec.id: spec for spec, _ in tool_bundle}
        for test_result in eval_result.test_results:
            all_results.append({"spec": spec_by_name[test_result.name], "test_result": test_result})

    return all_results


# ----------------------------------------------------------------------
# Xuat Markdown
# ----------------------------------------------------------------------
def render_markdown(all_results: List[Dict]) -> str:
    total = len(all_results)
    passed = sum(1 for r in all_results if r["test_result"].success)
    pass_rate = (passed / total * 100) if total else 0.0

    by_agent: Dict[str, List[Dict]] = {}
    by_difficulty: Dict[str, List[Dict]] = {}
    for r in all_results:
        by_agent.setdefault(r["spec"].agent, []).append(r)
        by_difficulty.setdefault(r["spec"].difficulty, []).append(r)

    # --- Gom diem theo tung metric (tren toan bo case) ---
    metric_scores: Dict[str, List[float]] = {}
    metric_pass: Dict[str, List[bool]] = {}
    for r in all_results:
        for md in r["test_result"].metrics_data or []:
            metric_scores.setdefault(md.name, []).append(md.score if md.score is not None else 0.0)
            metric_pass.setdefault(md.name, []).append(bool(md.success))

    lines = []
    lines.append(f"# Bao cao danh gia Agent (DeepEval)")
    lines.append("")
    lines.append(f"- Thoi gian chay: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"- Nguong pass mac dinh (threshold): `{METRIC_THRESHOLD}`")
    lines.append(f"- Tong so case: **{total}**")
    lines.append(f"- So case PASS: **{passed}** ({pass_rate:.1f}%)")
    lines.append(f"- So case FAIL: **{total - passed}**")
    lines.append("")

    # --- Tong quan theo agent ---
    lines.append("## 1. Tong quan theo Agent")
    lines.append("")
    lines.append("| Agent | So case | Pass | Fail | Ty le pass |")
    lines.append("|---|---|---|---|---|")
    for agent_name, rs in sorted(by_agent.items()):
        p = sum(1 for r in rs if r["test_result"].success)
        lines.append(f"| {agent_name} | {len(rs)} | {p} | {len(rs) - p} | {p/len(rs)*100:.1f}% |")
    lines.append("")

    # --- Tong quan theo do kho ---
    lines.append("## 2. Tong quan theo do kho")
    lines.append("")
    lines.append("| Do kho | So case | Pass | Fail | Ty le pass |")
    lines.append("|---|---|---|---|---|")
    for diff in ["easy", "medium", "hard"]:
        rs = by_difficulty.get(diff, [])
        if not rs:
            continue
        p = sum(1 for r in rs if r["test_result"].success)
        lines.append(f"| {diff} | {len(rs)} | {p} | {len(rs) - p} | {p/len(rs)*100:.1f}% |")
    lines.append("")

    # --- Diem trung binh theo metric ---
    lines.append("## 3. Diem trung binh theo Metric")
    lines.append("")
    lines.append("| Metric | So lan cham | Diem TB | Ty le pass |")
    lines.append("|---|---|---|---|")
    for metric_name, scores in sorted(metric_scores.items()):
        avg = sum(scores) / len(scores)
        p = sum(metric_pass[metric_name])
        lines.append(f"| {metric_name} | {len(scores)} | {avg:.3f} | {p/len(scores)*100:.1f}% |")
    lines.append("")

    # --- Bang chi tiet theo tung case ---
    lines.append("## 4. Chi tiet theo tung Case")
    lines.append("")
    lines.append("| ID | Agent | Do kho | Pass tong the | " + " | ".join(sorted(metric_scores.keys())) + " |")
    header_sep = "|---|---|---|---|" + "---|" * len(metric_scores)
    lines.append(header_sep)
    for r in sorted(all_results, key=lambda x: x["spec"].id):
        spec = r["spec"]
        tr = r["test_result"]
        overall = "PASS" if tr.success else "FAIL"
        score_by_metric = {md.name: md.score for md in (tr.metrics_data or [])}
        row = [spec.id, spec.agent, spec.difficulty, overall]
        for m_name in sorted(metric_scores.keys()):
            s = score_by_metric.get(m_name)
            row.append(f"{s:.2f}" if s is not None else "-")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # --- Chi tiet case FAIL (kem reason) ---
    failed_results = [r for r in all_results if not r["test_result"].success]
    lines.append(f"## 5. Chi tiet cac Case FAIL ({len(failed_results)} case)")
    lines.append("")
    if not failed_results:
        lines.append("_Khong co case nao fail._")
    for r in sorted(failed_results, key=lambda x: x["spec"].id):
        spec = r["spec"]
        tr = r["test_result"]
        lines.append(f"### {spec.id} ({spec.agent}, do kho: {spec.difficulty})")
        lines.append("")
        lines.append(f"- **Input**: {spec.input}")
        lines.append(f"- **Expected output**: {spec.expected_output or '(khong co)'}")
        lines.append("")
        for md in tr.metrics_data or []:
            status = "PASS" if md.success else "FAIL"
            lines.append(f"  - [{status}] **{md.name}** = {md.score:.3f} (nguong {md.threshold})")
            if md.reason:
                lines.append(f"    - Ly do: {md.reason}")
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chay DeepEval evaluate() va xuat bao cao Markdown")
    parser.add_argument("--agent", choices=["rag", "tool", "all"], default="all")
    parser.add_argument("--source", choices=["handwritten", "synthetic", "all"], default="handwritten")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    specs: List[TestCaseSpec] = []
    if args.source in ("handwritten", "all"):
        specs += load_testcase_specs(HANDWRITTEN_CASES_PATH)
    if args.source in ("synthetic", "all"):
        from config import SYNTH_CASES_PATH

        if SYNTH_CASES_PATH.exists():
            specs += load_testcase_specs(SYNTH_CASES_PATH)

    if args.agent != "all":
        specs = [s for s in specs if s.agent == args.agent]

    if not specs:
        print("Khong co test case nao khop dieu kien. Dung lai.")
        sys.exit(1)

    print(f"Chuan bi cham {len(specs)} case ({args.agent}, source={args.source})...")
    all_results = run_evaluation(specs)

    md_content = render_markdown(all_results)

    output_path = Path(args.output) if args.output else REPORTS_DIR / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(md_content, encoding="utf-8")
    print(f"\nDa xuat bao cao: {output_path}")

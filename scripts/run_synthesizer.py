"""
run_synthesizer.py
--------------------
Dung deepeval.synthesizer.Synthesizer de sinh them Golden tu tai lieu
trong data/kb/*.md (chi phu hop cho RAG agent, vi can context lay tu van ban).

Luu y quan trong (theo tai lieu DeepEval 4.3.7):
  - Synthesizer KHONG sinh actual_output (actual_output phai do agent that
    sinh ra luc evaluate), chi sinh input + expected_output + context.
  - Mac dinh Synthesizer dung model GPT cua OpenAI lam judge -> BAT BUOC
    co OPENAI_API_KEY (xem config.require_openai_key()).
  - Can them additional_metadata (agent, tags, difficulty, source="synthetic")
    sau khi sinh, vi Synthesizer khong tu dien cac truong nghiep vu nay.

Chay: python scripts/run_synthesizer.py --num-goldens 10
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import KB_DIR, SYNTH_CASES_PATH, SYNTHESIZER_MODEL, require_openai_key  # noqa: E402
from schema import TestCaseSpec, save_testcase_specs  # noqa: E402


def generate_synthetic_cases(num_goldens_per_doc: int = 5) -> List[TestCaseSpec]:
    require_openai_key()

    # Import tre (lazy) de file nay khong bat buoc deepeval[synthesizer]
    # extras phai duoc cai neu nguoi dung chi chay phan Reporter.
    from deepeval.synthesizer import Synthesizer
    from deepeval.synthesizer.config import StylingConfig

    styling_config = StylingConfig(
        input_format="Cau hoi ky thuat bang tieng Viet, giong mot ky su dien tu hoi dong nghiep.",
        expected_output_format="Cau tra loi ky thuat ngan gon, chinh xac, dung so lieu/thong so neu co trong ngu canh.",
        task="Tra loi cau hoi ky thuat dien tu (vi dieu khien, mach dien) dua tren tai lieu noi bo.",
        scenario="Ky su dien tu tra cuu tai lieu ky thuat noi bo truoc khi thiet ke mach.",
    )

    synthesizer = Synthesizer(model=SYNTHESIZER_MODEL, styling_config=styling_config)

    doc_paths = [str(p) for p in sorted(KB_DIR.glob("*.md"))]
    if not doc_paths:
        raise RuntimeError(f"Khong tim thay tai lieu .md nao trong {KB_DIR}")

    print(f"Dang sinh ~{num_goldens_per_doc} golden/tai lieu tu {len(doc_paths)} file...")
    goldens = synthesizer.generate_goldens_from_docs(
        document_paths=doc_paths,
        include_expected_output=True,
    )

    specs: List[TestCaseSpec] = []
    for i, g in enumerate(goldens, start=1):
        specs.append(
            TestCaseSpec(
                id=f"SYN-RAG-{i:03d}",
                agent="rag",
                input=g.input,
                expected_output=g.expected_output,
                context=g.context or [],
                tags=["synthetic"],
                difficulty="medium",  # Synthesizer khong tra ve do kho -> gan mac dinh, can nguoi xem lai
                source="synthetic",
                notes="Sinh tu dong boi DeepEval Synthesizer - CAN NGUOI KIEM TRA LAI truoc khi dung chinh thuc.",
            )
        )
    return specs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sinh test case bang DeepEval Synthesizer")
    parser.add_argument("--num-goldens", type=int, default=5, help="So golden sinh tren moi tai lieu (xap xi)")
    args = parser.parse_args()

    specs = generate_synthetic_cases(num_goldens_per_doc=args.num_goldens)
    save_testcase_specs(specs, SYNTH_CASES_PATH)
    print(f"\nDa sinh {len(specs)} case, luu vao {SYNTH_CASES_PATH}")
    print("=> VUI LONG MO FILE VA KIEM TRA LAI THU CONG truoc khi gop vao bo test chinh thuc,")
    print("   vi Synthesizer co the sinh cau hoi khong tu nhien hoac expected_output chua chinh xac 100%.")

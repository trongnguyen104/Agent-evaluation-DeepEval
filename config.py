"""
config.py
---------
Diem nap cau hinh duy nhat cho toan bo repo: doc file .env, kiem tra API key,
va cung cap cac hang so dung chung (duong dan, nguong metric, ten model).

Moi script/agent/test trong repo PHAI import tu day, khong tu doc os.environ
rai rac de tranh sai sot khi doi key hoac doi nguong.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# --- Nap .env tu thu muc goc repo (khong ghi de bien da co san trong shell) ---
ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=ROOT_DIR / ".env", override=False)

# --- Duong dan du lieu dung chung ---
DATA_DIR = ROOT_DIR / "data"
TESTCASES_DIR = DATA_DIR / "testcases"
SYNTH_DIR = DATA_DIR / "synth"
KB_DIR = DATA_DIR / "kb"
REPORTS_DIR = ROOT_DIR / "reports"

HANDWRITTEN_CASES_PATH = TESTCASES_DIR / "handwritten_cases.json"
SYNTH_CASES_PATH = SYNTH_DIR / "synthetic_goldens.json"
BASELINE_SCORES_PATH = REPORTS_DIR / "baseline" / "manual_scores_20cases.json"

# --- API keys (chi doc, khong in ra log de tranh lo key) ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CONFIDENT_API_KEY = os.getenv("CONFIDENT_API_KEY", "")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")

# --- Model dung cho judge (metrics) va synthesizer ---
JUDGE_MODEL = os.getenv("DEEPEVAL_JUDGE_MODEL", "gpt-4.1")
SYNTHESIZER_MODEL = os.getenv("DEEPEVAL_SYNTHESIZER_MODEL", "gpt-4.1")

# --- Nguong pass mac dinh cho metric (co the override tung metric trong code) ---
METRIC_THRESHOLD = float(os.getenv("METRIC_THRESHOLD", "0.7"))


def require_openai_key() -> None:
    """Goi o dau script can judge-LLM hoac Synthesizer. Bao loi ro rang thay vi
    de DeepEval tu nem exception kho hieu khi thieu OPENAI_API_KEY."""
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "Thieu OPENAI_API_KEY. Hay copy .env.example -> .env va dien key "
            "(can cho DeepEval judge-LLM va Synthesizer)."
        )


def mask(key: str, show: int = 4) -> str:
    """Che key khi can in ra man hinh/log de kiem tra da nap dung chua."""
    if not key:
        return "(trong)"
    return key[:show] + "..." + key[-show:] if len(key) > show * 2 else "***"


if __name__ == "__main__":
    # Chay truc tiep: python config.py -> kiem tra nhanh xem .env da nap chua
    print(f"ROOT_DIR            = {ROOT_DIR}")
    print(f"OPENAI_API_KEY      = {mask(OPENAI_API_KEY)}")
    print(f"ANTHROPIC_API_KEY   = {mask(ANTHROPIC_API_KEY)}")
    print(f"CONFIDENT_API_KEY   = {mask(CONFIDENT_API_KEY)}")
    print(f"JUDGE_MODEL         = {JUDGE_MODEL}")
    print(f"METRIC_THRESHOLD    = {METRIC_THRESHOLD}")

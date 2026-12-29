"""
offline_stub_model.py
------------------------
Mot "model gia" (stub) ke thua deepeval.models.DeepEvalBaseLLM, KHONG goi
mang, dung lam tham so `model=` cho cac metric DeepEval khi ta CHI can phan
tinh diem deterministic (vi du ToolCorrectnessMetric.measure() voi
include_reason=False, chi so sanh tools_called vs expected_tools bang code
thuan Python, khong goi LLM trong luc cham).

LY DO CAN FILE NAY (da kiem chung thuc te, xem tests/test_agents.py docstring):
Moi metric cua deepeval==4.3.7, KE CA metric deterministic nhu
ToolCorrectnessMetric, deu goi initialize_model() ngay trong __init__(),
nen BAT BUOC phai co 1 model object hop le (du metric do khong thuc su goi
model.generate() khi cham). Neu khong truyen model rieng, DeepEval se co
dung OPENAI_API_KEY tu moi truong -> loi neu thieu key.

GIOI HAN QUAN TRONG: KHONG dung stub nay cho cac metric CAN judge-LLM that
(AnswerRelevancy, Faithfulness, GEval...) vi generate() o day tra ve chuoi
co dinh vo nghia, se cho ra diem SAI/VO NGHIA cho cac metric do. Stub nay
CHI an toan voi cac metric ma phan cham diem cot loi la deterministic
(hien tai: ToolCorrectnessMetric voi include_reason=False).
"""
from __future__ import annotations

from deepeval.models import DeepEvalBaseLLM


class OfflineStubModel(DeepEvalBaseLLM):
    """Model gia, khong goi mang. CHI dung cho metric deterministic
    (xem canh bao o dau file)."""

    def get_model_name(self) -> str:
        return "offline-stub-model (khong goi mang, chi dung cho metric deterministic)"

    def load_model(self):
        return self

    def generate(self, prompt: str, schema=None):
        # Khong bao gio nen thuc su duoc goi boi ToolCorrectnessMetric khi
        # include_reason=False, nhung van tra ve gia tri "an toan" (khong
        # crash) phong truong hop thu vien thay doi hanh vi o phien ban sau.
        if schema is not None:
            try:
                return schema()
            except Exception:  # noqa: BLE001
                return None
        return "(offline_stub_model: khong co judge-LLM that, khong nen doc gia tri nay)"

    async def a_generate(self, prompt: str, schema=None):
        return self.generate(prompt, schema)


if __name__ == "__main__":
    m = OfflineStubModel()
    print("Model name:", m.get_model_name())
    print("generate():", m.generate("test"))

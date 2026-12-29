# DeepEval Agent Evaluation Pipeline

Pipeline danh gia 2 AI agent mau (RAG hoi-dap tai lieu + Tool-calling) bang
[DeepEval](https://deepeval.com) `4.3.7`, gom: agent mau, bo test case viet tay
+ sinh tu dong (Synthesizer), bo metric chuan, va Reporter xuat Markdown.

## 1. Cau truc thu muc

```
.
├── .env.example              # Mau bien moi truong - copy thanh .env
├── config.py                 # Nap .env, hang so dung chung (duong dan, nguong metric)
├── schema.py                 # TestCaseSpec <-> deepeval.dataset.Golden
├── metrics_config.py         # Dinh nghia bo metric cho RAG agent va Tool agent
├── offline_stub_model.py     # Model gia (khong goi mang) cho metric deterministic
│
├── agents/
│   ├── rag_agent/
│   │   ├── retriever.py      # TF-IDF retriever tren data/kb/*.md
│   │   └── agent.py          # RAG agent (retrieve + generate bang Claude)
│   └── tool_agent/
│       ├── tools.py          # 3 tool: get_weather, calculate, lookup_order
│       └── agent.py          # Tool agent (rule-based hoac LLM native tool-use)
│
├── data/
│   ├── kb/                   # Tai lieu ky thuat nguon cho RAG (markdown)
│   ├── testcases/
│   │   ├── handwritten_cases.json   # 30 case viet tay
│   │   └── run_results.json         # Ket qua chay agent tren 30 case
│   └── synth/
│       └── synthetic_goldens.json   # Case sinh tu DeepEval Synthesizer
│
├── scripts/
│   ├── make_handwritten_cases.py    # Sinh 30 case viet tay
│   ├── run_synthesizer.py           # Sinh them case bang DeepEval Synthesizer
│   ├── run_agents_on_cases.py       # Chay agent tren cac case, luu actual_output
│   ├── make_baseline_template.py    # Sinh khung JSON de cham tay baseline
│   ├── run_reporter.py              # Reporter DAY DU (can OPENAI_API_KEY that)
│   └── run_reporter_baseline.py     # Reporter OFFLINE (khong can API key nao)
│
├── tests/
│   └── test_agents.py        # Test pytest + assert_test (can OPENAI_API_KEY)
│
└── reports/
    ├── baseline/
    │   └── manual_scores_20cases.json   # Diem cham TAY 20/30 case (da dien)
    └── report_*.md            # Bao cao Markdown (sinh tu scripts/run_reporter*.py)
```

## 2. Cai dat

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Mo .env va dien OPENAI_API_KEY (bat buoc cho judge-LLM/Synthesizer),
# ANTHROPIC_API_KEY (tuy chon, de RAG/Tool agent dung Claude that thay vi fallback)
```

Kiem tra da nap dung `.env` chua:
```bash
python3 config.py
```

## 3. CAN luu y truoc khi chay (da kiem chung thuc te, khong suy doan)

- **Moi metric cua DeepEval 4.3.7, KE CA metric deterministic nhu
  `ToolCorrectnessMetric`, deu goi `initialize_model()` ngay trong
  `__init__()`.** Nghia la chi khoi tao 1 metric thoi (chua cham diem) da
  can mot model object hop le. Neu khong co `OPENAI_API_KEY`, viec khoi tao
  se nem `DeepEvalError`. Da verify bang traceback that, khong phai suy doan
  tu tai lieu.
- Vi vay:
  - `scripts/run_reporter.py`, `tests/test_agents.py` → **BAT BUOC co
    `OPENAI_API_KEY` that** (goi judge-LLM qua OpenAI API that su).
  - `scripts/run_reporter_baseline.py` → **khong can key nao**, vi dung
    `offline_stub_model.OfflineStubModel` (model gia khong goi mang) lam
    `model=` cho `ToolCorrectnessMetric(include_reason=False, ...)`. Cach
    nay AN TOAN cho metric nay vi phan tinh diem cot loi (so khop ten tool)
    la code thuan Python, khong thuc su goi `model.generate()`. **KHONG**
    dung stub nay cho AnswerRelevancy/Faithfulness/GEval/ContextualPrecision
    hay bat ky metric nao can judge-LLM that - diem se vo nghia.
- `RagAgent` va `ToolAgent` **khong bat buoc** `ANTHROPIC_API_KEY`:
  - Khong co key → `RagAgent` tra ve nguyen van chunk retrieval (che do
    "fallback/extractive", khong tong hop lai bang LLM); `ToolAgent` dung
    router rule-based (regex + tu khoa, khong goi LLM).
  - Co key → `RagAgent` goi Claude de tong hop cau tra loi tu context;
    `ToolAgent` dung Claude native tool-use that.
- DeepEval co gui telemetry ngam ve `us.i.posthog.com`; neu may khong co
  mang ra ngoai, se thay 1 dong canh bao `PostHog error uploading` o stderr -
  **vo hai, khong anh huong ket qua**, co the bo qua.

## 4. Quy trinh chay (theo dung thu tu)

### Buoc 1 - Sinh 30 test case viet tay
```bash
python3 scripts/make_handwritten_cases.py
```
Sinh `data/testcases/handwritten_cases.json`: 15 case RAG (dua tren
`data/kb/*.md`) + 15 case Tool (weather/calculate/lookup_order), deu ca 3
muc do kho (easy/medium/hard), co ca edge-case (chia cho 0, thanh pho khong
co du lieu, ma don hang khong ton tai, thieu tham so...).

### Buoc 2 - (Tuy chon) Sinh them case bang Synthesizer
```bash
# CAN OPENAI_API_KEY that
python3 scripts/run_synthesizer.py --num-goldens 5
```
Sinh `data/synth/synthetic_goldens.json` tu tai lieu trong `data/kb/*.md`.
**Luu y**: Synthesizer chi sinh `input + expected_output + context`, KHONG
sinh `actual_output` (do la viec cua agent that). File sinh ra can nguoi
xem lai truoc khi dung chinh thuc (da ghi `source="synthetic"` va canh bao
trong `notes` de de phan biet voi case viet tay).

### Buoc 3 - Chay agent tren bo test case
```bash
python3 scripts/run_agents_on_cases.py --source handwritten
# hoac --source synthetic / --source all
```
Chay dung agent (RAG hoac Tool) cho tung case, luu ket qua (actual_output,
retrieval_context, tools_called) vao `data/testcases/run_results.json`.

### Buoc 4a - Chay test pytest chinh thuc (can OPENAI_API_KEY that)
```bash
export OPENAI_API_KEY=sk-...
pytest tests/test_agents.py -v
# hoac dung CLI cua DeepEval (co log/report rieng):
deepeval test run tests/test_agents.py
```

### Buoc 4b - Xuat Reporter day du (can OPENAI_API_KEY that)
```bash
python3 scripts/run_reporter.py --agent all --source handwritten
```
Xuat `reports/report_YYYYMMDD_HHMMSS.md` gom: tong quan theo agent/do kho,
diem trung binh theo tung metric (7 metric: AnswerRelevancy, Faithfulness,
ContextualRelevancy/Precision/Recall cho RAG; ToolCorrectness, GEval-Correctness
cho Tool), bang chi tiet moi case x moi metric, va chi tiet cac case FAIL
kem ly do tu judge-LLM.

### Buoc 4c - Xuat Reporter offline (khong can key nao)
```bash
python3 scripts/run_reporter_baseline.py
```
Dung ngay ca khi chua co `OPENAI_API_KEY`: tong hop diem **cham tay** 20/30
case (da chua san trong `reports/baseline/manual_scores_20cases.json`) +
ket qua `ToolCorrectnessMetric` deterministic, kem bang **doi chieu** nguoi
cham vs metric tu dong de kiem tra do tin cay cua metric.

### Buoc 5 - (Tuy chon) Tao lai baseline cham tay tu dau
```bash
python3 scripts/make_baseline_template.py --run-agent
# -> sinh khung JSON voi actual_output THAT (goi agent that), con
#    human_pass/human_score/human_notes de trong (null) de dien tay.
# Sau khi dien xong, chay lai Buoc 4c de tong hop.
```

## 5. Ket qua baseline hien tai (da cham tay, xem reports/baseline/)

Tren 20/30 case (8 RAG + 12 Tool, uu tien lay het cac edge-case):
- **17/20 pass (85.0%)**, diem trung binh **0.843**
- RAG: 6/8 pass (75.0%), diem TB 0.706 - **thap hon Tool vi moi truong chay
  thu KHONG co `ANTHROPIC_API_KEY`**, nen RAG agent chay o che do fallback
  (tra ve nguyen van chunk retrieval thay vi cau tra loi duoc LLM tong hop
  lai ngan gon). Thong tin tra ve van DUNG (khong bia dat), chi khong "di
  thang vao trong tam" nhu mot cau tra loi da duoc tong hop.
- Tool: 11/12 pass (91.7%), diem TB 0.933.
- **Qua trinh cham tay da phat hien 2 bug that** trong `ToolAgent` (router
  rule-based), ca 2 da duoc sua va verify lai khong gay regression:
  1. Regex tinh toan bat thieu dau `-` dau bieu thuc am, thieu dau `(` mo
     dau, va khong xu ly dung truong hop "chia cho 0" (dang chu, khong co
     ky hieu `/`).
  2. Tham so `city` cho tool `get_weather` bi dinh them tu hoi ("Can Tho
     hom" thay vi "Can Tho") khi ten thanh pho khong nam trong whitelist
     da biet truoc - sua bang co che loai bo "stop-word" o cuoi cum thay vi
     chi loai cum co dinh.
- Bang "doi chieu nguoi cham vs ToolCorrectnessMetric" cho thay ty le khop
  11/12 (91.7%); case khong khop (TOOL-004) la vi `ToolCorrectnessMetric`
  mac dinh **chi** kiem tra ten tool co goi dung khong, KHONG kiem tra
  `input_parameters` - nen metric nay khong phat hien duoc bug sai tham so
  o tren. Day la vi du cu the cho thay vi sao van can nguoi cham tay, chua
  the thay the hoan toan bang metric tu dong.

## 6. Cac quyet dinh thiet ke dang luu y

- **`Golden` (deepeval.dataset.Golden) khong co san field `tags`/`difficulty`.**
  Du lieu nay duoc luu trong `additional_metadata` (xem `schema.py`) de
  khong pha schema goc cua DeepEval, van tuong thich voi moi ham nhan
  `Golden` chuan.
- **RAG agent dung TF-IDF (scikit-learn)**, khong dung vector DB/embedding
  API ngoai, de chay offline hoan toan o buoc retrieval; chi phan generate
  (tong hop cau tra loi) moi can `ANTHROPIC_API_KEY`.
- **Tool `calculate` dung AST parser rieng (`ast.parse` + whitelist
  operator)**, KHONG dung `eval()` tho, de tranh remote code execution tu
  input nguoi dung.
- **`ToolAgent` co 2 che do**: rule-based (mac dinh, khong can API key, du
  dung cho CI/demo nhanh) va LLM native tool-use that qua Claude (can
  `ANTHROPIC_API_KEY`, chinh xac hon voi cau hoi phuc tap/khong theo mau
  co dinh).

## 7. Han che da biet (chua xu ly, de ngo y)

- Router rule-based cua `ToolAgent` dua tren regex/tu khoa tieng Viet khong
  dau - khong the dam bao đung 100% voi moi cach dien dat, dac biet voi ten
  rieng khong nam trong danh sach da biet truoc (`_KNOWN_CITIES_NO_ACCENT`).
  Day la ly do nen uu tien che do LLM native tool-use (`ANTHROPIC_API_KEY`)
  cho moi truong production that.
- `scripts/run_reporter.py` (ban day du) **chua duoc chay thanh cong voi
  judge-LLM that** trong qua trinh phat trien o day, vi moi truong sandbox
  khong duoc phep goi mang ra `api.openai.com`. Da verify cau truc code
  chay dung toi dung buoc goi mang (fail voi `openai.APIConnectionError`,
  khong phai loi code). Can chay thu lai o moi truong co mang that truoc
  khi dua vao CI chinh thuc.
- Synthesizer (`scripts/run_synthesizer.py`) da viet dung API nhung **chua
  chay thu that** (cung vi ly do khong co mang/API key trong moi truong
  phat trien). Can nguoi dung tu chay va kiem tra chat luong case sinh ra
  truoc khi dung.

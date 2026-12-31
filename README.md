# Đánh giá AI Agent bằng DeepEval

Dự án chấm chất lượng hai AI Agent mẫu bằng [DeepEval](https://deepeval.com) `4.3.7`:

- **RAG agent**: tìm đoạn liên quan trong tài liệu kỹ thuật rồi trả lời.
- **Tool agent**: chọn một trong ba công cụ (thời tiết, tính toán, tra đơn hàng)
  rồi trả lời theo kết quả.

Hai agent chạy trên cùng một bộ 30 ca kiểm thử. Khi sửa agent, chạy lại bộ ca này
để biết agent tốt lên hay kém đi.

## Chạy nhanh

Cần Python 3.10 trở lên. Các lệnh trong mục này không cần API key.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

python agents/rag_agent/agent.py          # hỏi thử RAG agent
python agents/tool_agent/agent.py         # hỏi thử Tool agent
python -m pytest tests/test_linh_adapter.py   # test offline
python scripts/run_reporter_baseline.py   # xuất báo cáo từ điểm chấm tay
```

Báo cáo nằm ở `reports/report_*.md`.

Nếu Windows báo `UnicodeEncodeError`, chạy `$env:PYTHONUTF8 = "1"` trong
PowerShell rồi thử lại.

## Kiến trúc

```mermaid
flowchart LR
    cases["Bộ đề<br/>TestCaseSpec"] -->|"chỉ gửi input"| adapter["BaseAgentAdapter"]
    adapter -->|"ask(input)"| agents["RagAgent / ToolAgent"]
    agents -->|"kết quả riêng"| adapter
    adapter -->|"AgentResult"| runner["MetricRunner<br/>DeepEval + model chấm"]
    cases -->|"đáp án mẫu"| runner
    runner -->|"điểm + lý do"| reporter["Reporter<br/>Markdown"]
    runner -.-> history["Lịch sử"]
    history -.-> ui["Streamlit"]
    agents -.->|"từng bước chạy"| langfuse["Langfuse"]
```

Đây là kiến trúc đích. Hiện tại trên `main`:

- Đã có: bộ đề, hai agent, `BaseAgentAdapter`, Reporter.
- Chưa có: `MetricRunner`, Langfuse, lịch sử, Streamlit. Trong lúc chờ,
  `scripts/run_reporter.py` tự gọi agent và DeepEval, chưa đi qua adapter.

Langfuse chỉ dùng để xem agent chạy sai ở bước nào, không tham gia chấm điểm.

## Quy ước đầu vào, đầu ra

**Đầu vào** là một `TestCaseSpec` (`schema.py`). Adapter chỉ gửi `input` cho
agent. `expected_output`, `expected_tools` và `context` chỉ dùng để chấm, không
bao giờ gửi cho agent.

**Đầu ra** là một `AgentResult` (`evaluation/adapters/base.py`), chung cho cả
hai agent:

| Trường | Ý nghĩa | RAG agent | Tool agent |
|---|---|---|---|
| `id` | Mã ca, để ghép kết quả với đúng ca trong bộ đề | Lấy từ ca đầu vào | Lấy từ ca đầu vào |
| `agent` | Loại agent đã chạy ca này, để chọn đúng bộ metric | `"rag"` | `"tool"` |
| `actual_output` | Câu trả lời thật của agent, dùng để chấm | Câu trả lời | Câu trả lời |
| `retrieval_context` | Các đoạn tài liệu agent tự tìm được, khác với `context` là đoạn mẫu trong bộ đề | Các đoạn tìm được, giữ thứ tự xếp hạng | `[]` |
| `tools_called` | Các công cụ agent đã gọi: tên, tham số và kết quả trả về | `[]` | Danh sách `{name, input_parameters, output}`, giữ thứ tự gọi |
| `meta` | Cách agent tạo ra câu trả lời: có dùng LLM hay không. Không dùng để chấm | `{"used_llm": bool}` | `{"routing_mode": "rule" hoặc "llm"}` |
| `error` | Tên loại lỗi kỹ thuật, để tách ca hỏng khỏi ca trả lời sai | `None` nếu chạy xong | `None` nếu chạy xong |

Ví dụ với ca `TOOL-001`:

```json
{
  "id": "TOOL-001",
  "agent": "tool",
  "actual_output": "Thoi tiet tai Ha Noi: 22°C, Nhieu, co mua nho.",
  "retrieval_context": [],
  "tools_called": [
    {
      "name": "get_weather",
      "input_parameters": {"city": "Ha Noi"},
      "output": {
        "ok": true,
        "data": {"city": "Ha Noi", "temp_c": 22, "condition": "Nhieu, co mua nho"},
        "source": "mock"
      }
    }
  ],
  "meta": {"routing_mode": "rule"},
  "error": null
}
```

**Lỗi** chia hai loại:

- Lỗi kỹ thuật (agent ném exception, ví dụ hết thời gian chờ): `error` là tên
  loại lỗi, `actual_output` là `None`, còn `retrieval_context`, `tools_called` và
  `meta` để trống. Ca này không được chấm điểm và các ca sau vẫn chạy tiếp.
- Lỗi nghiệp vụ (tool trả về `ok: false`, ví dụ chia cho 0): `error` vẫn là
  `None`, ca này được chấm bình thường.

## Bộ ca kiểm thử

`data/testcases/handwritten_cases.json` có 30 ca viết tay:

| Nhóm | Số ca | Nội dung |
|---|---|---|
| RAG | 15 | ESP32 (GPIO, ADC), STM32 (UART, DMA), tụ lọc nguồn |
| Tool | 15 | Thời tiết, tính toán, tra đơn hàng, mỗi loại 5 ca |

Bộ ca có cả trường hợp khó: chia cho 0, thành phố không có dữ liệu, đơn hàng
không tồn tại, thiếu mã đơn hàng. Dữ liệu thời tiết và đơn hàng là giả lập.

## Cách chấm

| Agent | Metric | Trả lời câu hỏi |
|---|---|---|
| RAG | AnswerRelevancy | Câu trả lời có đúng trọng tâm không? |
| RAG | Faithfulness | Có bám sát đoạn tìm được, không bịa không? |
| RAG | ContextualRelevancy | Các đoạn tìm được có liên quan không? |
| RAG | ContextualPrecision | Đoạn đúng có được xếp trên không? |
| RAG | ContextualRecall | Các đoạn tìm được có đủ thông tin không? |
| Tool | ToolCorrectness | Có gọi đúng công cụ không? |
| Tool | G-Eval Correctness | Nội dung có khớp đáp án mẫu không? |

Một ca đạt khi mọi metric đều đạt ngưỡng, mặc định là `0.7`
(`METRIC_THRESHOLD`). Danh sách metric nằm ở `metrics_config.py`.

`ToolCorrectness` chỉ so **tên** công cụ, không so tham số. Vì vậy cần xem cùng
G-Eval và điểm người chấm.

## Chạy với API key

Chép `.env.example` thành `.env` rồi điền key. Không commit file `.env`.

| Biến | Dùng để | Khi để trống |
|---|---|---|
| `OPENAI_API_KEY` | Chấm bằng LLM, sinh ca tự động | Hai việc này không chạy được |
| `ANTHROPIC_API_KEY` | Agent gọi Claude | Agent chạy chế độ đơn giản, xem bên dưới |
| `OPENWEATHER_API_KEY` | Lấy thời tiết thật | Dùng dữ liệu giả lập |
| `CONFIDENT_API_KEY` | Lưu kết quả lên Confident AI | Bỏ qua |

Kiểm tra `.env` đã được đọc chưa (key được che khi in ra):

```bash
python config.py
```

**Chế độ đơn giản, không có LLM:** RAG agent trả nguyên đoạn đứng đầu. Tool agent
chọn công cụ theo từ khóa và biểu thức chính quy.

### Các lệnh

| Lệnh | Việc | Cần `OPENAI_API_KEY` |
|---|---|---|
| `python scripts/run_reporter.py --agent all` | Chạy agent, chấm và xuất báo cáo. `--agent` nhận `rag`, `tool`, `all` | Có |
| `python -m pytest tests/test_agents.py` | Chấm từng ca bằng pytest | Có |
| `python scripts/run_synthesizer.py` | Sinh thêm ca RAG từ `data/kb/` | Có |
| `python scripts/run_reporter_baseline.py` | Báo cáo từ điểm chấm tay và ToolCorrectness | Không |
| `python scripts/run_agents_on_cases.py --output ket_qua.json` | Chạy agent, lưu câu trả lời | Không |
| `python scripts/make_baseline_template.py --run-agent --output mau_cham.json` | Tạo mẫu chấm tay mới | Không |

Ca sinh tự động được lưu ở `data/synth/synthetic_goldens.json` và cần người xem
lại trước khi dùng.

> **Cẩn thận ghi đè:** nếu bỏ `--output`, `run_agents_on_cases.py` ghi đè
> `data/testcases/run_results.json`, còn `make_baseline_template.py` ghi đè file
> điểm đã chấm tay.

## Kết quả chấm tay

Chấm trên câu trả lời của agent khi chưa có LLM, 20 trong 30 ca:

| Agent | Số ca đã chấm | Đạt | Điểm trung bình |
|---|---|---|---|
| RAG | 8/15 | 6 | 0.706 |
| Tool | 12/15 | 11 | 0.933 |
| **Tổng** | **20/30** | **17** | **0.843** |

- RAG điểm thấp hơn vì agent trả nguyên cả đoạn dài thay vì trả lời ngắn gọn.
- `TOOL-004` được chấm trên câu trả lời cũ, khi agent đọc nhầm "Can Tho" thành
  "Can Tho hom". Lỗi này đã sửa nhưng điểm chưa được chấm lại.

Dữ liệu nằm ở `reports/baseline/manual_scores_20cases.json`.

## Test và CI

CI chạy khi mở pull request và khi có thay đổi trên `main`. CI cài lại thư viện
trên Python 3.11 rồi chạy `tests/test_linh_adapter.py`, không cần API key.

CI kiểm tra phần kết nối, **không** chấm chất lượng agent. `tests/test_agents.py`
gọi LLM thật nên không chạy trong CI.

## Cấu trúc thư mục

```
agents/
  rag_agent/          RAG agent và bộ tìm tài liệu TF-IDF
  tool_agent/         Tool agent và ba công cụ
data/
  kb/                 tài liệu nguồn cho RAG agent
  testcases/          30 ca viết tay và câu trả lời đã lưu
evaluation/adapters/  BaseAgentAdapter, AgentResult
reports/baseline/     điểm chấm tay
scripts/              sinh ca, chạy agent, xuất báo cáo
tests/                test offline và test cần API key
config.py             đọc .env, đường dẫn, ngưỡng
metrics_config.py     danh sách metric của từng agent
offline_stub_model.py model giả, để chạy ToolCorrectness không cần key
schema.py             TestCaseSpec và chuyển đổi sang Golden của DeepEval
```

## Ghi chú kỹ thuật

- **TF-IDF thay cho vector database:** tài liệu còn ít nên cách này đủ dùng, chạy
  offline và không cần embedding API.
- **`calculate` không dùng `eval()`:** biểu thức được đọc bằng `ast` và chỉ cho
  phép một số phép toán, để không chạy mã lạ từ người dùng.
- **`Golden` của DeepEval không có trường `tags`, `difficulty`:** hai thông tin này
  được lưu trong `additional_metadata`.
- **Metric nào của DeepEval cũng cần model khi khởi tạo**, kể cả
  `ToolCorrectnessMetric`. Vì vậy báo cáo offline dùng `OfflineStubModel`. Không
  dùng model giả này cho metric cần LLM chấm, điểm sẽ vô nghĩa.
- **DeepEval gửi dữ liệu sử dụng ẩn danh.** Đặt `DEEPEVAL_TELEMETRY_OPT_OUT=YES` để
  tắt.

## Hạn chế hiện tại

- Agent chưa chạy với LLM thật. Model `claude-sonnet-4-5` trong code đã
  [ngừng hoạt động từ 30/11/2026](https://platform.claude.com/docs/en/about-claude/model-deprecations),
  cần đổi model trước khi dùng `ANTHROPIC_API_KEY`.
- Khi không có LLM, Tool agent chỉ nhận từ khóa **không dấu** cho thời tiết và
  tính toán, ví dụ "Thoi tiet o Ha Noi".
- `run_reporter.py` và `run_synthesizer.py` chưa được chạy trọn vẹn với OpenAI.
- Tùy chọn `--num-goldens` của `run_synthesizer.py` chưa có tác dụng.

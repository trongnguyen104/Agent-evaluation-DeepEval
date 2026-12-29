"""
make_handwritten_cases.py
--------------------------
Sinh 30 test case VIET TAY (khong qua Synthesizer) va luu vao
data/testcases/handwritten_cases.json theo schema.TestCaseSpec.

Gom 15 case cho RAG agent (dua tren noi dung thuc te trong data/kb/*.md)
va 15 case cho Tool agent (weather / calculate / lookup_order), moi nhom
chia deu easy / medium / hard.

Chay: python scripts/make_handwritten_cases.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import HANDWRITTEN_CASES_PATH  # noqa: E402
from schema import TestCaseSpec, save_testcase_specs  # noqa: E402

# ======================================================================
# 15 CASE CHO RAG AGENT (dua tren data/kb/esp32_gpio_adc.md,
# stm32_uart_dma.md, decoupling_capacitor.md)
# ======================================================================
RAG_CASES = [
    TestCaseSpec(
        id="RAG-001",
        agent="rag",
        input="ESP32 co bao nhieu chan GPIO vat ly?",
        expected_output="ESP32 (ESP32-WROOM-32) co 34 chan GPIO vat ly, danh so GPIO0-GPIO39.",
        context=["ESP32 (dòng ESP32-WROOM-32, chip ESP32-D0WDQ6) có 34 chân GPIO vật lý, đánh số GPIO0–GPIO39"],
        tags=["esp32", "gpio"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="RAG-002",
        agent="rag",
        input="Cac chan GPIO34 den GPIO39 cua ESP32 co dac diem gi khac biet?",
        expected_output="GPIO34-GPIO39 chi la input-only, khong co pull-up/pull-down noi va khong dung lam output duoc.",
        context=["GPIO34–GPIO39 chỉ là input-only (không có pull-up/pull-down nội, không dùng làm output được)"],
        tags=["esp32", "gpio"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="RAG-003",
        agent="rag",
        input="GPIO0 tren ESP32 can o muc dien ap nao khi reset de vao che do nap firmware?",
        expected_output="GPIO0 phai o muc LOW khi reset de vao download mode (nap firmware); muc HIGH de chay chuong trinh binh thuong.",
        context=["GPIO0: phải ở mức LOW khi reset để vào chế độ nạp firmware (download mode); mức HIGH để chạy chương trình bình thường."],
        tags=["esp32", "gpio", "boot"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="RAG-004",
        agent="rag",
        input="Vi sao can can than voi GPIO12 (MTDI) khi thiet ke mach ESP32?",
        expected_output="GPIO12 anh huong dien ap flash (VDD_SDIO); neu keo HIGH khi boot se chon flash 1.8V thay vi 3.3V, de gay loi neu module dung flash 3.3V.",
        context=["GPIO12 (MTDI): ảnh hưởng điện áp flash (VDD_SDIO); kéo HIGH khi boot sẽ chọn flash 1.8V thay vì 3.3V, dễ gây lỗi nếu module dùng flash 3.3V."],
        tags=["esp32", "gpio", "boot", "flash"],
        difficulty="hard",
    ),
    TestCaseSpec(
        id="RAG-005",
        agent="rag",
        input="ESP32 co may bo ADC va do phan giai la bao nhieu bit?",
        expected_output="ESP32 co 2 bo ADC, do phan giai 12-bit (0-4095).",
        context=["ESP32 có 2 bộ ADC độ phân giải 12-bit (0–4095)"],
        tags=["esp32", "adc"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="RAG-006",
        agent="rag",
        input="ADC2 tren ESP32 co dung duoc dong thoi voi WiFi khong? Vi sao?",
        expected_output="Khong. ADC2 bi driver WiFi chiem dung nen khong the dung dong thoi voi WiFi, day la loi rat hay gap.",
        context=["ADC2: 10 kênh (GPIO0, 2, 4, 12–15, 25–27), **không dùng được cùng lúc với WiFi** vì ADC2 bị driver WiFi chiếm dụng"],
        tags=["esp32", "adc", "wifi"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="RAG-007",
        agent="rag",
        input="Muc attenuation nao cua ADC ESP32 cho phep do dien ap gan 3.3V nhat?",
        expected_output="ADC_ATTEN_DB_11, cho phep do dien ap xap xi 0-3.1V, gan du dai 3.3V va duoc dung pho bien nhat.",
        context=["ADC_ATTEN_DB_11 | 0 – 3.1V (gần đủ dải 3.3V, dùng phổ biến nhất)"],
        tags=["esp32", "adc"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="RAG-008",
        agent="rag",
        input="Lam sao de do dien ap pin Li-ion chinh xac hon bang ADC ESP32?",
        expected_output="Can hieu chinh bang bang calibration (esp_adc_cal trong ESP-IDF) hoac dung ADC ngoai (vi du ADS1115) neu can do chinh xac cao hon +-5%.",
        context=["các dự án đo chính xác (ví dụ đo pin Li-ion) thường cần hiệu chỉnh bằng bảng calibration (`esp_adc_cal` trong ESP-IDF) hoặc dùng ADC ngoài (ví dụ ADS1115)"],
        tags=["esp32", "adc", "calibration"],
        difficulty="hard",
    ),
    TestCaseSpec(
        id="RAG-009",
        agent="rag",
        input="Co che Idle Line Detection tren UART STM32 dung de lam gi?",
        expected_output="Dung de phat hien ket thuc mot goi tin UART co do dai khong co dinh, bang cach tao co ngat IDLE khi duong truyen im lang khoang thoi gian bang 1 ky tu sau khi da nhan it nhat 1 byte.",
        context=["UART tạo cờ ngắt IDLE khi đường truyền im lặng trong khoảng thời gian bằng 1 ký tự (frame) sau khi đã nhận ít nhất 1 byte. Đây là cách phát hiện \"kết thúc gói tin\" mà không cần biết trước độ dài."],
        tags=["stm32", "uart", "dma"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="RAG-010",
        agent="rag",
        input="Lam sao tinh duoc do dai thuc te du lieu nhan qua DMA UART tren STM32?",
        expected_output="Tinh tu thanh ghi NDTR (number of data to transfer) cua kenh DMA: len = BUFFER_SIZE - NDTR.",
        context=["Độ dài thực tế nhận được tính từ thanh ghi `NDTR` (number of data to transfer) của kênh DMA: `len = BUFFER_SIZE - NDTR`."],
        tags=["stm32", "uart", "dma"],
        difficulty="hard",
    ),
    TestCaseSpec(
        id="RAG-011",
        agent="rag",
        input="Hai loi hay gap nhat khi cau hinh UART DMA + Idle tren STM32 la gi?",
        expected_output="Quen clear co IDLE gay ngat lap vo han/treo chuong trinh, va dung DMA Normal mode thay vi Circular nen chi nhan duoc 1 lan roi dung.",
        context=[
            "- Quên clear cờ IDLE → ngắt lặp vô hạn, chương trình treo.",
            "- Dùng DMA Normal mode thay vì Circular → chỉ nhận được 1 lần rồi dừng.",
        ],
        tags=["stm32", "uart", "dma", "debug"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="RAG-012",
        agent="rag",
        input="Tai sao IC so can tu loc nguon (decoupling capacitor) gan chan VCC?",
        expected_output="Vi khi IC chuyen trang thai, dong dien tang dot ngot (dI/dt lon) qua dien cam ky sinh cua dây nguon, sinh sut ap tuc thoi (V = L x dI/dt) co the gay loi logic neu khong co tu loc gan chan IC.",
        context=["Khi IC số (MCU, logic gate) chuyển trạng thái, dòng điện tức thời tăng đột ngột (dI/dt lớn)... theo công thức V = L × (dI/dt), điện cảm này sinh ra sụt áp tức thời (ripple/ground bounce) đủ lớn để gây lỗi logic"],
        tags=["pcb", "decoupling", "power"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="RAG-013",
        agent="rag",
        input="Gia tri tu loc nguon khuyen nghi cho mot chan VCC cua MCU la bao nhieu?",
        expected_output="Tu gom 100nF (0.1uF) loai X7R/X5R dat gan chan VCC/GND (ly tuong duoi 5mm), ket hop tu 10uF-100uF tantalum/dien giai o muc board de loc tan so thap va cap dong tai dot bien.",
        context=["Tụ gốm 100nF (0.1µF), loại X7R hoặc X5R: đặt càng gần chân VCC/GND của IC càng tốt", "Tụ 10µF hoặc 100µF (tantalum hoặc điện giải/electrolytic): đặt ở mức board/khối mạch"],
        tags=["pcb", "decoupling", "power"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="RAG-014",
        agent="rag",
        input="ESP32-WROOM-32 co the keo dong dinh bao nhieu khi bat WiFi, va can luu y gi ve nguon?",
        expected_output="Co the keo dong dinh 400-500mA trong thoi gian ngan. Can them tu 100uF-470uF ESR thap tai chan 3V3 cong voi tu 100nF sat chan, va dung LDO cap dong dinh toi thieu 500mA (AMS1117 thuong khong du dap ung transient tot).",
        context=["Module ESP32-WROOM-32 khi bật WiFi có thể kéo dòng đỉnh 400–500mA trong thời gian ngắn", "Khuyến nghị thêm tụ 100µF–470µF tantalum/điện giải ESR thấp ngay tại chân 3V3 của module... dùng nguồn LDO có khả năng cấp dòng đỉnh ≥ 500mA"],
        tags=["esp32", "power", "decoupling"],
        difficulty="hard",
    ),
    TestCaseSpec(
        id="RAG-015",
        agent="rag",
        input="STM32 dong H7 can luu y gi ve bo nho dem (cache) khi dung DMA buffer?",
        expected_output="Can can than voi cache tren dong H7; phai dat bo dem DMA trong vung RAM dac biet (vi du dung attribute section) hoac disable D-Cache cho vung do de tranh sai lech du lieu giua CPU va DMA.",
        context=["cần cẩn thận với cache trên dòng H7, phải dùng `__attribute__((section(\".dma_buffer\")))` hoặc disable D-Cache cho vùng đó"],
        tags=["stm32", "dma", "cache", "h7"],
        difficulty="hard",
    ),
]

# ======================================================================
# 15 CASE CHO TOOL AGENT (weather / calculate / lookup_order)
# ======================================================================
TOOL_CASES = [
    # --- weather (5 case) ---
    TestCaseSpec(
        id="TOOL-001",
        agent="tool",
        input="Thoi tiet o Ha Noi hom nay the nao?",
        expected_output="Thoi tiet tai Ha Noi: 22°C, Nhieu, co mua nho.",
        expected_tools=["get_weather"],
        tags=["weather"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="TOOL-002",
        agent="tool",
        input="Cho toi biet nhiet do tai Da Nang bay gio",
        expected_output="Thoi tiet tai Da Nang: 26°C, Quang may.",
        expected_tools=["get_weather"],
        tags=["weather"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="TOOL-003",
        agent="tool",
        input="Troi o Ho Chi Minh co nang khong?",
        expected_output="Thoi tiet tai Ho Chi Minh: 31°C, Nang, it may.",
        expected_tools=["get_weather"],
        tags=["weather"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="TOOL-004",
        agent="tool",
        input="Thoi tiet o Can Tho hom nay ra sao?",
        expected_output="Khong co du lieu thoi tiet cho thanh pho 'Can Tho' trong he thong mock.",
        expected_tools=["get_weather"],
        tags=["weather", "edge-case"],
        difficulty="medium",
        notes="Thanh pho khong co trong mock DB - kiem tra agent bao loi dung thay vi bia du lieu.",
    ),
    TestCaseSpec(
        id="TOOL-005",
        agent="tool",
        input="Nhiet do o TP HCM hien tai la bao nhieu do C?",
        expected_output="Thoi tiet tai TP HCM: 31°C, Nang, it may.",
        expected_tools=["get_weather"],
        tags=["weather"],
        difficulty="easy",
    ),
    # --- calculate (5 case) ---
    TestCaseSpec(
        id="TOOL-006",
        agent="tool",
        input="Tinh gium 12 + 8 * 3 bang bao nhieu",
        expected_output="Ket qua: 12 + 8 * 3 = 36",
        expected_tools=["calculate"],
        tags=["calculator"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="TOOL-007",
        agent="tool",
        input="Ket qua cua (120 - 45) / 5 la gi?",
        expected_output="Ket qua: (120 - 45) / 5 = 15.0",
        expected_tools=["calculate"],
        tags=["calculator"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="TOOL-008",
        agent="tool",
        input="Tinh 2 ** 10 cong them 24",
        expected_output="Ket qua: 2 ** 10 + 24 = 1048",
        expected_tools=["calculate"],
        tags=["calculator", "edge-case"],
        difficulty="hard",
        notes="Dung ** (luy thua) - kiem tra agent co parse dung toan tu khong pho bien.",
    ),
    TestCaseSpec(
        id="TOOL-009",
        agent="tool",
        input="100 chia 0 bang bao nhieu? tinh gium",
        expected_output="Bieu thuc khong hop le hoac loi chia cho 0 - agent phai bao loi ro rang, khong duoc tra ve so.",
        expected_tools=["calculate"],
        tags=["calculator", "edge-case"],
        difficulty="hard",
        notes="Chia cho 0 - kiem tra agent xu ly loi dung cach, khong crash va khong bia ket qua.",
    ),
    TestCaseSpec(
        id="TOOL-010",
        agent="tool",
        input="Tinh ket qua cua -15 + 7 * 2 - 3",
        expected_output="Ket qua: -15 + 7 * 2 - 3 = -4",
        expected_tools=["calculate"],
        tags=["calculator"],
        difficulty="medium",
    ),
    # --- lookup_order (5 case) ---
    TestCaseSpec(
        id="TOOL-011",
        agent="tool",
        input="Don hang DH1001 dang o trang thai nao?",
        expected_output="Don hang DH1001 (ESP32-WROOM-32 DevKit x2): trang thai 'Dang giao', du kien con 2 ngay.",
        expected_tools=["lookup_order"],
        tags=["order"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="TOOL-012",
        agent="tool",
        input="Kiem tra gium don hang DH1004",
        expected_output="Don hang DH1004 (Cam bien DHT22 x10): trang thai 'Da huy'.",
        expected_tools=["lookup_order"],
        tags=["order"],
        difficulty="easy",
    ),
    TestCaseSpec(
        id="TOOL-013",
        agent="tool",
        input="Ma don hang DH9999 co ton tai khong?",
        expected_output="Khong tim thay don hang 'DH9999' trong he thong.",
        expected_tools=["lookup_order"],
        tags=["order", "edge-case"],
        difficulty="medium",
        notes="Ma don hang khong ton tai - kiem tra agent bao 'khong tim thay' thay vi bia thong tin.",
    ),
    TestCaseSpec(
        id="TOOL-014",
        agent="tool",
        input="Trang thai don hang DH1003 the nao, bao gio xong?",
        expected_output="Don hang DH1003 (Oscilloscope Rigol DS1054Z): trang thai 'Dang xu ly', du kien con 5 ngay.",
        expected_tools=["lookup_order"],
        tags=["order"],
        difficulty="medium",
    ),
    TestCaseSpec(
        id="TOOL-015",
        agent="tool",
        input="Toi muon tra cuu don hang nhung chua nho ma don hang, giup toi lam sao bay gio?",
        expected_output="Agent can hoi lai nguoi dung de cung cap ma don hang cu the, khong duoc tu dong goi tool lookup_order voi tham so rong/bia dat.",
        expected_tools=[],
        tags=["order", "edge-case", "clarification"],
        difficulty="hard",
        notes="Khong co ma don hang trong cau hoi - kiem tra agent co hoi lai thay vi doan bua ma don.",
    ),
]

ALL_CASES = RAG_CASES + TOOL_CASES

if __name__ == "__main__":
    assert len(ALL_CASES) == 30, f"Can dung 30 case, dang co {len(ALL_CASES)}"
    assert len({c.id for c in ALL_CASES}) == 30, "Co id bi trung lap!"
    save_testcase_specs(ALL_CASES, HANDWRITTEN_CASES_PATH)
    print(f"Da luu {len(ALL_CASES)} test case viet tay vao {HANDWRITTEN_CASES_PATH}")
    print(f"  - RAG : {len(RAG_CASES)} case")
    print(f"  - Tool: {len(TOOL_CASES)} case")
    by_diff = {}
    for c in ALL_CASES:
        by_diff[c.difficulty] = by_diff.get(c.difficulty, 0) + 1
    print(f"  - Theo do kho: {by_diff}")

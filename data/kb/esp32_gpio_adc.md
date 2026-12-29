# ESP32 — GPIO và ADC (ghi chú kỹ thuật)

## GPIO
ESP32 (dòng ESP32-WROOM-32, chip ESP32-D0WDQ6) có 34 chân GPIO vật lý, đánh số GPIO0–GPIO39,
nhưng GPIO34–GPIO39 chỉ là input-only (không có pull-up/pull-down nội, không dùng làm output được).

Các chân sau là "strapping pin", cần cẩn thận khi thiết kế mạch vì chúng ảnh hưởng chế độ boot:
- GPIO0: phải ở mức LOW khi reset để vào chế độ nạp firmware (download mode); mức HIGH để chạy chương trình bình thường.
- GPIO2: phải để trống hoặc kéo xuống LOW khi boot ở một số chế độ.
- GPIO12 (MTDI): ảnh hưởng điện áp flash (VDD_SDIO); kéo HIGH khi boot sẽ chọn flash 1.8V thay vì 3.3V, dễ gây lỗi nếu module dùng flash 3.3V.
- GPIO15 (MTDO): phải LOW để tắt log debug qua UART khi boot.

Dòng điện tối đa mỗi chân GPIO là 40mA (nên giới hạn thực tế dùng ở mức 12–20mA để an toàn và kéo dài tuổi thọ).

## ADC
ESP32 có 2 bộ ADC độ phân giải 12-bit (0–4095):
- ADC1: 8 kênh (GPIO32–GPIO39), dùng được đồng thời với WiFi.
- ADC2: 10 kênh (GPIO0, 2, 4, 12–15, 25–27), **không dùng được cùng lúc với WiFi** vì ADC2 bị driver WiFi chiếm dụng — đây là lỗi rất hay gặp khi dự án vừa đọc cảm biến vừa bật WiFi.

Điện áp đo tối đa phụ thuộc cấu hình suy giảm (attenuation):
| Attenuation | Điện áp đo được (xấp xỉ) |
|---|---|
| ADC_ATTEN_DB_0 | 0 – 0.8V |
| ADC_ATTEN_DB_2_5 | 0 – 1.1V |
| ADC_ATTEN_DB_6 | 0 – 1.35V |
| ADC_ATTEN_DB_11 | 0 – 3.1V (gần đủ dải 3.3V, dùng phổ biến nhất) |

Lưu ý: ADC của ESP32 có độ phi tuyến đáng kể ở hai đầu dải đo, nên các dự án đo chính xác (ví dụ đo pin Li-ion) thường cần hiệu chỉnh bằng bảng calibration (`esp_adc_cal` trong ESP-IDF) hoặc dùng ADC ngoài (ví dụ ADS1115) nếu cần độ chính xác cao hơn ±5%.

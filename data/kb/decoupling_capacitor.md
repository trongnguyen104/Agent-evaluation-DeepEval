# Tụ lọc nguồn (Decoupling Capacitor) cho IC số

## Nguyên lý
Khi IC số (MCU, logic gate) chuyển trạng thái, dòng điện tức thời tăng đột ngột (dI/dt lớn)
trong thời gian rất ngắn (ns). Dây nguồn trên PCB có điện cảm ký sinh (thường 1–20 nH/cm),
theo công thức V = L × (dI/dt), điện cảm này sinh ra sụt áp tức thời (ripple/ground bounce)
đủ lớn để gây lỗi logic nếu không có tụ lọc gần chân nguồn IC.

## Giá trị tụ khuyến nghị
Thực hành phổ biến (không phải quy định cứng, phụ thuộc datasheet từng IC):
- Tụ gốm 100nF (0.1µF), loại X7R hoặc X5R: đặt càng gần chân VCC/GND của IC càng tốt
  (lý tưởng < 5mm), dùng để lọc nhiễu tần số cao.
- Tụ 10µF hoặc 100µF (tantalum hoặc điện giải/electrolytic): đặt ở mức board/khối mạch,
  lọc nhiễu tần số thấp và cấp dòng cho các đợt tải đột biến lớn hơn.
- Với MCU nhiều chân VCC (ví dụ STM32 có nhiều cặp VDD/VSS), **mỗi cặp chân nguồn cần
  một tụ 100nF riêng**, không dùng chung 1 tụ cho nhiều chân.

## Via và layout
- Via nối tụ xuống GND/power plane nên ngắn và to (nhiều via song song nếu có thể) để giảm
  điện cảm của chính via đó.
- Đặt tụ giữa IC và nguồn cấp (không đặt lệch về phía ngược lại) để dòng nạp/xả tụ đi qua
  quãng đường ngắn nhất tới chân IC.

## ESP32 cụ thể
Module ESP32-WROOM-32 khi bật WiFi có thể kéo dòng đỉnh 400–500mA trong thời gian ngắn
(vài trăm µs). Nếu dùng nguồn LDO dòng ra thấp hoặc dây nguồn dài/mảnh, điện áp VCC có thể
sụt dưới 3.0V gây brown-out reset. Khuyến nghị thêm tụ 100µF–470µF tantalum/điện giải ESR thấp
ngay tại chân 3V3 của module, cộng với tụ 100nF sát chân, và dùng nguồn LDO có khả năng cấp
dòng đỉnh ≥ 500mA (ví dụ AMS1117 thường KHÔNG đủ đáp ứng transient tốt, nên cân nhắc LDO
tốt hơn như NCP1117 hoặc buck converter).

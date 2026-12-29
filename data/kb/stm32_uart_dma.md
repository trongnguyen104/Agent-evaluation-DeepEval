# STM32 — UART nhận dữ liệu độ dài thay đổi bằng DMA (ghi chú kỹ thuật)

## Vấn đề thường gặp
Khi nhận dữ liệu UART có độ dài không cố định (ví dụ chuỗi lệnh AT, NMEA GPS), cách dùng
ngắt (interrupt) từng byte `HAL_UART_Receive_IT` tốn CPU và dễ miss byte ở baudrate cao.
Giải pháp chuẩn trên STM32 (dòng F4, F1, G4...) là **DMA + Idle Line Detection**.

## Cơ chế Idle Line
UART tạo cờ ngắt IDLE khi đường truyền im lặng trong khoảng thời gian bằng 1 ký tự
(frame) sau khi đã nhận ít nhất 1 byte. Đây là cách phát hiện "kết thúc gói tin"
mà không cần biết trước độ dài.

Các bước cấu hình với HAL (STM32CubeIDE):
1. Bật DMA cho USARTx_RX, chế độ **Circular**.
2. Gọi `HAL_UART_Receive_DMA(&huart1, rx_buffer, BUFFER_SIZE)` một lần khi khởi tạo.
3. Bật ngắt IDLE: `__HAL_UART_ENABLE_IT(&huart1, UART_IT_IDLE)`.
4. Trong `HAL_UART_IRQHandler` hoặc override `USARTx_IRQHandler`, kiểm tra cờ IDLE:
   ```c
   if (__HAL_UART_GET_FLAG(&huart1, UART_FLAG_IDLE) != RESET) {
       __HAL_UART_CLEAR_IDLEFLAG(&huart1);
       HAL_UART_DMAStop(&huart1);
       uint16_t len = BUFFER_SIZE - __HAL_DMA_GET_COUNTER(huart1.hdmarx);
       // xu ly rx_buffer voi do dai = len
       HAL_UART_Receive_DMA(&huart1, rx_buffer, BUFFER_SIZE); // khoi dong lai
   }
   ```
5. Độ dài thực tế nhận được tính từ thanh ghi `NDTR` (number of data to transfer)
   của kênh DMA: `len = BUFFER_SIZE - NDTR`.

## Lỗi hay gặp
- Quên clear cờ IDLE → ngắt lặp vô hạn, chương trình treo.
- Dùng DMA Normal mode thay vì Circular → chỉ nhận được 1 lần rồi dừng.
- Baudrate sai do thạch anh (HSE) không khớp cấu hình clock tree trong CubeMX,
  gây lỗi parity/frame dù code đúng.
- Buffer DMA đặt trong vùng RAM không được CPU truy cập đồng thời an toàn (cần
  cẩn thận với cache trên dòng H7, phải dùng `__attribute__((section(".dma_buffer")))`
  hoặc disable D-Cache cho vùng đó).

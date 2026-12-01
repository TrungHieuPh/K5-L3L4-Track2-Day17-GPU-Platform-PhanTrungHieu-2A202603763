## 1. Matrix: So sánh các phương thức thực thi

- W1: Threads / Processes / Async = 0.98× / 2.76× / 1.02×.
- W2: Threads / Processes / Async = 7.51× / 2.06× / 1.00×.
- W3: Threads / Processes / Async = 8.85× / 5.59× / 9.11×.

## 2. Scaling và định luật Amdahl

- W1 processes:
  - S(1) = 1.00
  - S(2) = 1.69
  - S(4) = 2.63
  - S(8) = 2.91

Nhận xét: Hiệu quả tăng tốc giảm dần khi số process tăng. Cần giải thích phần công việc tuần tự và chi phí phối hợp giữa các process.

## 3. Sharding

- Tổng số kiện: 6.000.
- Kiện xử lý đúng một lần: Có.
- Kiện bị trùng hoặc mất: Không.
- Imbalance: 1.03×.

## 4. Autoscaling

| Policy | p95 wait | Worker-seconds |
|---|---:|---:|
| CPU | 186 giây | 271 |
| Queue | 16 giây | 585 |

Nhận xét:
- Queue policy giảm thời gian chờ đáng kể.
- Queue policy sử dụng nhiều worker-seconds hơn.
- CPU policy tiết kiệm tài nguyên hơn nhưng phản ứng không tốt với lượng công việc đang chờ.

## 5. Nguồn dữ liệu và giới hạn

Lần chạy này sử dụng fixture S1 (`fixtures/s1_example.json`) với cold start 20 giây, không phải số đo GPU thực tế của cá nhân.
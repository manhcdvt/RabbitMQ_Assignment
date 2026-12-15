# Bài tập Kiến trúc phần mềm: Mẫu Publisher–Subscriber với RabbitMQ

Bài tập cài đặt mô hình **Publisher–Subscriber** bằng **RabbitMQ** và **Python (`pika`)** cho bài toán thông báo đăng ký môn học của sinh viên.

## 1. Cấu trúc chương trình

| File | Vai trò | Mô tả |
| :--- | :--- | :--- |
| `dang_ky.py` | **Publisher** | Gửi thông báo sự kiện khi sinh viên đăng ký môn lên Exchange `dang_ky_exchange` (kiểu `fanout`); hỗ trợ gửi lại thông báo cũ. Mỗi thông báo gồm: `ma_sv`, `ma_mon`, `so_tin_chi`, `ma_thong_bao`. |
| `email_sub.py` | **Subscriber 1** | Nhận thông báo từ hàng đợi `queue_email` và in xác nhận gửi email cho sinh viên. |
| `hoc_phi.py` | **Subscriber 2** | Nhận thông báo từ hàng đợi `queue_hoc_phi`, tính học phí (`số tín chỉ × đơn giá`), hỗ trợ hàng đợi bền vững (`durable`), `manual ack` và chống cộng trùng (`Idempotent`). |
| `thoi_khoa_bieu.py` | **Subscriber 3** | Nhận thông báo từ hàng đợi `queue_tkb`, thêm môn học và in danh sách môn hiện tại của sinh viên. |
| `thong_ke_si_so.py` | **Subscriber 4** | Chương trình mở rộng (Câu 4): nhận thông báo từ `queue_thong_ke_si_so` và thống kê sĩ số từng môn mà không cần sửa `dang_ky.py`. |

## 2. Cách chạy chương trình

1. Khởi chạy **RabbitMQ** qua Docker:
   ```bash
   docker run -d --name rabbit -p 5672:5672 -p 15672:15672 rabbitmq:4-management
   ```
   *(Web UI quản lý: `http://localhost:15672`, tài khoản `guest` / `guest`)*

2. Cài đặt thư viện Python:
   ```bash
   pip install -r requirements.txt
   ```

3. Mở các cửa sổ Terminal riêng biệt để chạy các Subscriber và Publisher:
   ```bash
   python email_sub.py
   python hoc_phi.py
   python thoi_khoa_bieu.py
   python dang_ky.py
   ```

---

## 3. Báo cáo trả lời 5 câu hỏi

### Câu 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Trả lời:**  
**Có.** Khi chương trình Đăng ký gửi 1 thông báo đăng ký môn học (`SV001` đăng ký môn `KTPM01`, 3 tín chỉ, mã thông báo `TB-002-4454`), cả 3 chương trình **Email**, **Học phí** và **Thời khóa biểu** đều nhận được thông báo đồng thời. Nguyên nhân là chương trình Đăng ký gửi sự kiện lên **Exchange kiểu `fanout`** (`dang_ky_exchange`), còn mỗi subscriber tạo một hàng đợi riêng (`queue_email`, `queue_hoc_phi`, `queue_tkb`) gắn (`bind`) vào exchange đó, nên RabbitMQ tự động sao chép message tới tất cả các hàng đợi.

![Câu 1 - Cả 3 chương trình cùng nhận được thông báo](images/cau1.png)

---

### Câu 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

**Trả lời:**  
Khi cả 3 chương trình cùng kết nối và đọc chung một hàng đợi (`queue_chung`), mỗi thông báo đăng ký **chỉ được giao cho duy nhất 1 trong 3 chương trình** theo cơ chế chia lượt (*round-robin*). Trên thực nghiệm khi gửi 5 thông báo (`TB-004` đến `TB-008`): Học phí chỉ nhận `TB-004` và `TB-007`, Thời khóa biểu chỉ nhận `TB-005` và `TB-008`, còn Email chỉ nhận `TB-006`; dẫn đến mỗi lần đăng ký đều bị xử lý thiếu nghiệp vụ.

**Vì sao:** Trong RabbitMQ, nhiều consumer cùng đọc một queue là mô hình chia tải công việc (*Competing Consumers / Work Queue*) — mỗi message trong một hàng đợi chỉ được phát cho một consumer duy nhất xử lý rồi bị xóa khỏi hàng đợi.

![Câu 2 - Cả 3 chương trình đọc chung một hàng đợi](images/cau2.jpg)

---

### Câu 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

**Trả lời:**  
- Nếu chương trình Học phí dùng hàng đợi tạm (`exclusive` / `auto-delete`) hoặc hàng đợi chưa được gắn (`bind`) vào exchange trước lúc gửi, thì khi tắt Học phí hàng đợi sẽ bị xóa nên **5 thông báo bị mất**.
- **Cách sửa để nhận đủ cả 5 thông báo:**
  1. Khai báo hàng đợi có tên cố định (`queue_hoc_phi`) với thuộc tính bền vững **`durable=True`** (không tự xóa khi ngắt kết nối).
  2. Bên Đăng ký gửi message với chế độ lưu trữ bền vững **`persistent`** (`delivery_mode=2`).
  3. Bên Học phí tắt `auto_ack` và dùng xác nhận thủ công (**`manual ack`** — gọi `basic_ack` sau khi cộng tiền xong).

Sau khi sửa, tắt Học phí rồi đăng ký 5 môn (`TB-009` đến `TB-013`) và bật lại, Học phí nhận đủ cả 5 thông báo và cộng chính xác tổng tiền `8,500,000 VNĐ`.

![Câu 3 - Tắt Học phí gửi 5 môn rồi bật lại vẫn nhận đủ](images/cau3.png)

---

### Câu 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Trả lời:**  
**Không phải sửa chương trình Đăng ký.** Nhờ ưu điểm giảm phụ thuộc (*loose coupling*) của mẫu kiến trúc Publisher–Subscriber, chương trình Đăng ký chỉ gửi sự kiện lên Exchange `dang_ky_exchange` của Broker mà không cần biết danh sách các bên nhận. Ta chỉ cần viết thêm chương trình `thong_ke_si_so.py` tạo một hàng đợi riêng (`queue_thong_ke_si_so`) và `bind` vào exchange hiện có là chương trình mới tự động nhận được các thông báo đăng ký (`TB-014`, `TB-015`) để đếm sĩ số từng môn.

![Câu 4 - Thêm chương trình Thống kê sĩ số không cần sửa Đăng ký](images/cau4.png)

---

### Câu 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

**Trả lời:**  
- **Khi chưa xử lý chống trùng: Có**, học phí sẽ bị cộng 2 lần do thông báo lặp vẫn được đẩy vào hàng đợi và subscriber cứ nhận được message là cộng tiền.
- **Cách sửa:** Thiết kế subscriber đảm bảo tính **Idempotent (lũy đẳng)** dựa trên `mã riêng của thông báo` (`ma_thong_bao`). Chương trình Học phí lưu lại tập hợp các `ma_thong_bao` đã xử lý; khi nhận thông báo mới, chương trình kiểm tra mã này trước — nếu mã đã tồn tại (như thông báo `TB-015-C88E` của `SV002` bị gửi lặp lại lần 2) thì bỏ qua bước cộng tiền, giữ nguyên tổng tiền `1,500,000 VNĐ` và chỉ gửi `ack` để xóa bản tin trùng khỏi hàng đợi.

![Câu 5 - Chống cộng trùng học phí khi gửi lặp thông báo](images/cau5.png)

# Hướng dẫn chạy thực nghiệm & chụp màn hình 5 câu hỏi (Slide 10)

Thư mục dự án: `D:\TaiLieuHocUET\HK1-năm 3\Kiến trúc phần mềm\pubsub-rabbitmq`  
Giao diện Web quản lý RabbitMQ: http://localhost:15672 (Tài khoản: `guest` / Mật khẩu: `guest`)

Trước khi chạy ở mỗi cửa sổ PowerShell / Terminal, hãy di chuyển vào thư mục dự án:

```powershell
cd "D:\TaiLieuHocUET\HK1-năm 3\Kiến trúc phần mềm\pubsub-rabbitmq"
```

---

## Câu 1: Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

1. Mở **3 cửa sổ Terminal**, mỗi cửa sổ chạy 1 chương trình nhận:
   - Terminal 1: `python3.14 email_sub.py`
   - Terminal 2: `python3.14 hoc_phi.py`
   - Terminal 3: `python3.14 thoi_khoa_bieu.py`
2. Mở **Terminal thứ 4**, chạy chương trình gửi:
   - Terminal 4: `python3.14 dang_ky.py`
   - Bấm **`1`** -> Enter liên tiếp để gửi 1 môn đăng ký mới.
3. **Chụp màn hình:** Xếp 4 cửa sổ cạnh nhau để thấy 1 lần gửi ở `dang_ky.py` thì cả 3 bên `Email`, `Học phí`, `Thời khóa biểu` đều in ra thông báo cùng một `Mã TB`.

**Đoạn trả lời ngắn nộp bài:**
> **Có.** Khi đăng ký 1 môn, cả 3 chương trình Email, Học phí và Thời khóa biểu đều nhận được thông báo đồng thời. Lý do là chương trình Đăng ký gửi sự kiện lên **Exchange kiểu `fanout`** (`dang_ky_exchange`), và mỗi chương trình nhận đều tạo một hàng đợi (`queue`) riêng gắn (`bind`) vào exchange này, nên RabbitMQ tự động sao chép thông báo sang cả 3 hàng đợi.

---

## Câu 2: Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

1. Ở 3 cửa sổ subscriber, nhấn `Ctrl+C` để dừng, sau đó chạy lại kèm cờ `--chung` (để cả 3 cùng đọc chung `queue_chung`):
   - Terminal 1: `python3.14 email_sub.py --chung`
   - Terminal 2: `python3.14 hoc_phi.py --chung`
   - Terminal 3: `python3.14 thoi_khoa_bieu.py --chung`
2. Sang Terminal 4 (`dang_ky.py`), chọn **`1`** khoảng **3 lần** để gửi 3 môn khác nhau (ví dụ `KTPM01`, `CSDL02`, `MMT03`).
3. **Chụp màn hình:** Bạn sẽ thấy 3 thông báo bị **chia lẻ** cho 3 cửa sổ (cửa sổ 1 chỉ nhận môn 1, cửa sổ 2 chỉ nhận môn 2, cửa sổ 3 chỉ nhận môn 3).
4. *(Chụp xong nhớ nhấn `Ctrl+C` tắt chế độ `--chung` đi).*

**Đoạn trả lời ngắn nộp bài:**
> Mỗi thông báo **chỉ được giao cho 1 trong 3 chương trình** theo kiểu chia lượt (*round-robin*), khiến hai chương trình còn lại bị mất thông báo đó (ví dụ: gửi được email nhưng không cộng học phí và không xếp thời khóa biểu). **Vì sao:** Trong RabbitMQ, nhiều consumer cùng đọc chung một hàng đợi là mô hình *Competing Consumers* (chia tải công việc): mỗi message trong một queue chỉ được phát cho duy nhất một consumer xử lý rồi xóa khỏi queue. Muốn cả 3 cùng nhận đủ thì mỗi chương trình phải có một queue riêng gắn vào exchange.

---

## Câu 3: Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

### Cách thực nghiệm (Bản đã sửa chuẩn không mất tin):
1. Chạy `python3.14 hoc_phi.py` một lần để RabbitMQ tạo sẵn hàng đợi bền vững `queue_hoc_phi` (`durable=True`), sau đó nhấn **`Ctrl+C` tắt Học phí đi**.
2. Qua Terminal `dang_ky.py`, bấm **`2`** (*Đăng ký nhanh 5 môn liên tiếp*).
   - *(Mẹo ăn điểm)*: Bạn có thể mở trình duyệt vào `http://localhost:15672/#/queues` (user `guest` / pass `guest`), sẽ thấy `queue_hoc_phi` đang lưu giữ **`Ready: 5`** tin nhắn chờ sẵn!
3. Bật lại `python3.14 hoc_phi.py` -> Ngay lập tức cả 5 môn đổ về và cộng đủ tổng tiền! **Chụp màn hình** kết quả này.
   - *(Tuỳ chọn: Nếu muốn xem cảnh bị mất tin trước khi sửa, chạy `python3.14 hoc_phi.py --queue-tam`, nhấn `Ctrl+C` tắt đi, gửi 5 môn rồi bật lại sẽ không nhận được môn nào vì queue tạm đã tự xóa khi ngắt kết nối).*

**Đoạn trả lời ngắn nộp bài:**
> - Nếu dùng hàng đợi tạm (`exclusive=True` / `auto-delete`) hoặc hàng đợi chưa từng được gắn (`bind`) vào exchange trước lúc gửi, thì khi tắt Học phí hàng đợi bị xóa nên **5 thông báo sẽ bị mất**. Ngược lại, nếu hàng đợi đã được tạo cố định thì Học phí **nhận đủ cả 5 thông báo** khi bật lại.
> - **Cách sửa để không bị mất:** (1) Đặt tên cố định cho hàng đợi của Học phí (`queue_hoc_phi`) và bật **`durable=True`** (không auto-delete); (2) Bên Đăng ký gửi message với chế độ bền vững **`persistent`** (`delivery_mode=2`); (3) Bên Học phí tắt `auto_ack` và dùng **`manual ack`** (`basic_ack` sau khi đã cộng tiền xong).

---

## Câu 4: Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

1. **Giữ nguyên** `dang_ky.py` đang chạy (không sửa bất kỳ dòng code nào).
2. Mở thêm **Terminal thứ 5**, chạy chương trình mới:
   - `python3.14 thong_ke_si_so.py`
   - *(Đảm bảo `email_sub.py`, `hoc_phi.py`, `thoi_khoa_bieu.py` cũng đang bật ở chế độ bình thường).*
3. Qua `dang_ky.py`, bấm **`1`** để đăng ký thêm 1–2 môn.
4. **Chụp màn hình:** Cả 4 chương trình nhận (bao gồm `Thống kê sĩ số từng môn`) đều nhận được thông báo và cập nhật sĩ số ngay lập tức mà `dang_ky.py` không hề bị chỉnh sửa.

**Đoạn trả lời ngắn nộp bài:**
> **Không phải sửa chương trình Đăng ký.** Nhờ ưu điểm giảm phụ thuộc (*loose coupling*) của kiến trúc Publisher–Subscriber, chương trình Đăng ký chỉ làm việc với Exchange `dang_ky_exchange` chứ không biết danh sách bên nhận. Khi thêm chương trình *Thống kê sĩ số từng môn*, chương trình mới chỉ cần tự tạo hàng đợi riêng (`queue_thong_ke_si_so`) và `bind` vào exchange là tự động nhận được mọi thông báo đăng ký mới.

---

## Câu 5: Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

1. Để thấy rõ sự khác biệt:
   - **Nếu chưa sửa:** Chạy `python3.14 hoc_phi.py --chua-chong-trung`. Bên `dang_ky.py` bấm **`1`** gửi 1 môn, rồi bấm **`3`** (*Gửi lại thông báo cũ*) -> Học phí bị cộng tiền **2 lần**!
   - **Sau khi sửa (mặc định):** Nhấn `Ctrl+C` rồi chạy `python3.14 hoc_phi.py`. Bên `dang_ky.py` bấm **`1`** gửi 1 môn mới, rồi bấm **`3`** gửi lại chính thông báo vừa rồi (cùng `ma_thong_bao`).
2. **Chụp màn hình:** Terminal `dang_ky.py` gửi 2 lần cùng một `Mã TB`, còn terminal `hoc_phi.py` chỉ cộng tiền ở lần 1; ở lần 2 in ra `[HỌC PHÍ - BỎ QUA TRÙNG] Mã TB ... đã xử lý trước đó! Không cộng lại. Tổng tiền giữ nguyên`.

**Đoạn trả lời ngắn nộp bài:**
> - **Khi chưa xử lý chống trùng: Có**, học phí bị cộng 2 lần do thông báo lặp được đẩy tới hàng đợi và chương trình cứ nhận là cộng tiền.
> - **Cách sửa:** Thiết kế subscriber có tính **Idempotent (lũy đẳng)** dựa trên `mã riêng của thông báo` (`ma_thong_bao`). Chương trình Học phí lưu lại tập hợp các `ma_thong_bao` đã xử lý; mỗi khi nhận message mới, chương trình kiểm tra mã này trước — nếu đã tồn tại thì bỏ qua bước cộng tiền và chỉ gửi `ack` để xóa message trùng khỏi hàng đợi.

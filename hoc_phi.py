import json
import sys
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
import pika

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCHANGE_NAME = "dang_ky_exchange"
DON_GIA_TIN_CHI = 500_000  # 500,000 VNĐ / 1 tín chỉ


def main():
    # Các chế độ chạy để thử nghiệm từng câu hỏi:
    # - Mặc định: queue riêng bền vững (durable) + chống cộng trùng (idempotent) + manual ack
    # - --chung: dùng chung 'queue_chung' (thử nghiệm Câu 2)
    # - --queue-tam: dùng hàng đợi tạm tự xóa khi tắt app (minh họa mất tin ở Câu 3 trước khi sửa)
    # - --chua-chong-trung: chưa kiểm tra mã thông báo trùng (minh họa bị cộng 2 lần ở Câu 5 trước khi sửa)
    dung_chung = "--chung" in sys.argv
    dung_queue_tam = "--queue-tam" in sys.argv
    chong_trung = "--chua-chong-trung" not in sys.argv

    connection = pika.BlockingConnection(pika.ConnectionParameters(host="localhost"))
    channel = connection.channel()
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="fanout", durable=True)

    if dung_queue_tam:
        # Hàng đợi tạm (exclusive=True): tắt chương trình là RabbitMQ xóa luôn hàng đợi -> MẤT TIN
        kq = channel.queue_declare(queue="", exclusive=True)
        queue_name = kq.method.queue
    else:
        # Hàng đợi có tên cố định và durable=True: tắt chương trình vẫn giữ lại message chờ bật lại
        queue_name = "queue_chung" if dung_chung else "queue_hoc_phi"
        channel.queue_declare(queue=queue_name, durable=True)

    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    tong_tien_theo_sv = {}
    ma_tb_da_xu_ly = set()  # Tập hợp lưu các mã thông báo đã xử lý để đảm bảo Idempotent

    print("=" * 66)
    print(" SUBSCRIBER 2: DỊCH VỤ HỌC PHÍ")
    print(f" Đơn giá: {DON_GIA_TIN_CHI:,} VNĐ / tín chỉ")
    print(f" Hàng đợi đang nghe: '{queue_name}' (durable={not dung_queue_tam})")
    print(f" Chống cộng trùng (Idempotent): {'BẬT (Đã sửa)' if chong_trung else 'TẮT (Chưa sửa)'}")
    if dung_chung:
        print(" [CHẾ ĐỘ CÂU 2] Đang đọc CHUNG hàng đợi với các chương trình khác!")
    if dung_queue_tam:
        print(" [CHẾ ĐỘ CÂU 3 - TRƯỚC KHI SỬA] Dùng queue tạm: tắt đi sẽ mất thông báo!")
    print(" Nhấn Ctrl+C để dừng.")
    print("=" * 66)

    def xu_ly_thong_bao(ch, method, properties, body):
        tb = json.loads(body.decode("utf-8"))
        ma_tb = tb["ma_thong_bao"]
        ma_sv = tb["ma_sv"]
        ma_mon = tb["ma_mon"]
        so_tc = int(tb["so_tin_chi"])

        # Kiểm tra trùng mã thông báo (Câu 5 - Idempotent Subscriber)
        if chong_trung and ma_tb in ma_tb_da_xu_ly:
            tong_hien_tai = tong_tien_theo_sv.get(ma_sv, 0)
            print(
                f"[HỌC PHÍ - BỎ QUA TRÙNG] Mã TB {ma_tb} đã xử lý trước đó! "
                f"Không cộng lại. Tổng tiền SV {ma_sv} giữ nguyên: {tong_hien_tai:,} VNĐ"
            )
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        ma_tb_da_xu_ly.add(ma_tb)
        tien_mon = so_tc * DON_GIA_TIN_CHI
        tong_tien_theo_sv[ma_sv] = tong_tien_theo_sv.get(ma_sv, 0) + tien_mon

        print(
            f"[HỌC PHÍ] SV {ma_sv} đăng ký {ma_mon} ({so_tc} TC) "
            f"+{tien_mon:,} VNĐ => TỔNG TIỀN: {tong_tien_theo_sv[ma_sv]:,} VNĐ "
            f"| Mã TB: {ma_tb}"
        )
        # Báo đã xử lý xong (manual ack)
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=queue_name, on_message_callback=xu_ly_thong_bao, auto_ack=False)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\nĐã tắt chương trình Học phí.")
        connection.close()


if __name__ == "__main__":
    main()

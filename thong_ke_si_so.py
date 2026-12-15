import json
import sys
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
import pika

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCHANGE_NAME = "dang_ky_exchange"
QUEUE_NAME = "queue_thong_ke_si_so"


def main():
    connection = pika.BlockingConnection(pika.ConnectionParameters(host="localhost"))
    channel = connection.channel()

    # Chỉ cần kết nối vào đúng Exchange hiện có, KHÔNG CẦN SỬA dang_ky.py (Câu 4)
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="fanout", durable=True)
    channel.queue_declare(queue=QUEUE_NAME, durable=True)
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME)

    si_so_theo_mon = {}  # { ma_mon: set(ma_sv) }
    ma_tb_da_xu_ly = set()

    print("=" * 62)
    print(" SUBSCRIBER 4 (MỚI - CÂU 4): THỐNG KÊ SĨ SỐ TỪNG MÔN")
    print(f" Đang lắng nghe hàng đợi riêng: '{QUEUE_NAME}'")
    print(" (Thêm chương trình này mà KHÔNG CẦN SỬA dang_ky.py)")
    print(" Nhấn Ctrl+C để dừng.")
    print("=" * 62)

    def xu_ly_thong_bao(ch, method, properties, body):
        tb = json.loads(body.decode("utf-8"))
        ma_tb = tb["ma_thong_bao"]
        ma_sv = tb["ma_sv"]
        ma_mon = tb["ma_mon"]

        if ma_tb not in ma_tb_da_xu_ly:
            ma_tb_da_xu_ly.add(ma_tb)
            si_so_theo_mon.setdefault(ma_mon, set()).add(ma_sv)

        bang_si_so = {mon: len(ds_sv) for mon, ds_sv in si_so_theo_mon.items()}
        print(
            f"[THỐNG KÊ SĨ SỐ] Nhận đăng ký {ma_mon} từ {ma_sv} "
            f"=> Sĩ số hiện tại: {bang_si_so} | Mã TB: {ma_tb}"
        )
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=xu_ly_thong_bao, auto_ack=False)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\nĐã tắt chương trình Thống kê sĩ số.")
        connection.close()


if __name__ == "__main__":
    main()

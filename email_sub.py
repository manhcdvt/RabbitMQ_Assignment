import json
import sys
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
import pika

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCHANGE_NAME = "dang_ky_exchange"


def main():
    # Mặc định dùng hàng đợi riêng 'queue_email'
    # Nếu chạy kèm tham số --chung (test Câu 2) thì dùng chung 'queue_chung'
    dung_chung = "--chung" in sys.argv
    queue_name = "queue_chung" if dung_chung else "queue_email"

    connection = pika.BlockingConnection(pika.ConnectionParameters(host="localhost"))
    channel = connection.channel()

    # Khai báo exchange fanout và hàng đợi durable (bền vững)
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="fanout", durable=True)
    channel.queue_declare(queue=queue_name, durable=True)
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    print("=" * 62)
    print(" SUBSCRIBER 1: DỊCH VỤ EMAIL")
    print(f" Đang lắng nghe hàng đợi: '{queue_name}'")
    if dung_chung:
        print(" [CHẾ ĐỘ CÂU 2] Đang đọc CHUNG một hàng đợi với các chương trình khác!")
    print(" Nhấn Ctrl+C để dừng.")
    print("=" * 62)

    def xu_ly_thong_bao(ch, method, properties, body):
        tb = json.loads(body.decode("utf-8"))
        print(
            f"[EMAIL] Đã gửi email cho SV {tb['ma_sv']} "
            f"(Môn: {tb['ma_mon']}, {tb['so_tin_chi']} tín chỉ) "
            f"| Mã TB: {tb['ma_thong_bao']}"
        )
        # Báo ack thủ công (manual ack) sau khi xử lý xong
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=queue_name, on_message_callback=xu_ly_thong_bao, auto_ack=False)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\nĐã tắt chương trình Email.")
        connection.close()


if __name__ == "__main__":
    main()

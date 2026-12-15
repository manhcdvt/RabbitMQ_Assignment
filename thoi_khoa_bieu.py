import json
import sys
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
import pika

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCHANGE_NAME = "dang_ky_exchange"


def main():
    dung_chung = "--chung" in sys.argv
    queue_name = "queue_chung" if dung_chung else "queue_tkb"

    connection = pika.BlockingConnection(pika.ConnectionParameters(host="localhost"))
    channel = connection.channel()

    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="fanout", durable=True)
    channel.queue_declare(queue=queue_name, durable=True)
    channel.queue_bind(exchange=EXCHANGE_NAME, queue=queue_name)

    tkb_theo_sv = {}
    ma_tb_da_xu_ly = set()

    print("=" * 62)
    print(" SUBSCRIBER 3: DỊCH VỤ THỜI KHÓA BIỂU")
    print(f" Đang lắng nghe hàng đợi: '{queue_name}'")
    if dung_chung:
        print(" [CHẾ ĐỘ CÂU 2] Đang đọc CHUNG một hàng đợi với các chương trình khác!")
    print(" Nhấn Ctrl+C để dừng.")
    print("=" * 62)

    def xu_ly_thong_bao(ch, method, properties, body):
        tb = json.loads(body.decode("utf-8"))
        ma_tb = tb["ma_thong_bao"]
        ma_sv = tb["ma_sv"]
        ma_mon = tb["ma_mon"]

        if ma_tb not in ma_tb_da_xu_ly:
            ma_tb_da_xu_ly.add(ma_tb)
            tkb_theo_sv.setdefault(ma_sv, [])
            if ma_mon not in tkb_theo_sv[ma_sv]:
                tkb_theo_sv[ma_sv].append(ma_mon)

        print(
            f"[THỜI KHÓA BIỂU] SV {ma_sv} thêm môn {ma_mon} "
            f"=> Danh sách môn hiện tại: {tkb_theo_sv.get(ma_sv, [])} "
            f"| Mã TB: {ma_tb}"
        )
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=queue_name, on_message_callback=xu_ly_thong_bao, auto_ack=False)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\nĐã tắt chương trình Thời khóa biểu.")
        connection.close()


if __name__ == "__main__":
    main()

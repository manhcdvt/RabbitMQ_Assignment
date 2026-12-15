import json
import os
import sys
import uuid
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)
import pika

# Đảm bảo hiển thị tiếng Việt có dấu trên Windows Terminal / PowerShell
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCHANGE_NAME = "dang_ky_exchange"
HISTORY_FILE = os.path.join(os.path.dirname(__file__), "lich_su_thong_bao.json")


def doc_lich_su():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def luu_lich_su(ds):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(ds, f, ensure_ascii=False, indent=2)


def gui_thong_bao(channel, thong_bao):
    noi_dung_json = json.dumps(thong_bao, ensure_ascii=False)
    # Gửi sự kiện lên Exchange kiểu fanout
    # delivery_mode=2 (Persistent): lưu message xuống đĩa để không bị mất (Slide 11)
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key="",
        body=noi_dung_json.encode("utf-8"),
        properties=pika.BasicProperties(
            delivery_mode=pika.DeliveryMode.Persistent,
            content_type="application/json",
        ),
    )
    print(
        f"  -> [ĐÃ GỬI] Mã TB: {thong_bao['ma_thong_bao']} | "
        f"SV: {thong_bao['ma_sv']} | Môn: {thong_bao['ma_mon']} | "
        f"Số TC: {thong_bao['so_tin_chi']}"
    )


def main():
    # 1. Kết nối tới RabbitMQ Broker trên localhost (heartbeat=0 để không bị ngắt khi dừng chờ nhập phím lâu)
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host="localhost", heartbeat=0)
    )
    channel = connection.channel()

    # 2. Khai báo Exchange kiểu fanout (chép message tới MỌI queue đang gắn với nó)
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="fanout", durable=True)

    lich_su = doc_lich_su()
    print("=" * 62)
    print(" CHƯƠNG TRÌNH ĐĂNG KÝ MÔN HỌC (PUBLISHER)")
    print(f" Đã kết nối RabbitMQ -> Exchange: '{EXCHANGE_NAME}' (fanout)")
    print("=" * 62)

    try:
        while True:
            print("\nChọn thao tác:")
            print("  1. Đăng ký 1 môn mới (dùng cho Câu 1, 2, 4)")
            print("  2. Đăng ký nhanh 5 môn liên tiếp (dùng cho Câu 3)")
            print("  3. Gửi lại một thông báo cũ (dùng cho Câu 5 - gửi trùng 2 lần)")
            print("  0. Thoát")
            chon = input("Nhập lựa chọn (0-3): ").strip()

            if chon == "1":
                ma_sv = input("  Mã sinh viên [mặc định SV001]: ").strip() or "SV001"
                ma_mon = input("  Mã môn học [mặc định KTPM01]: ").strip() or "KTPM01"
                tc_str = input("  Số tín chỉ [mặc định 3]: ").strip() or "3"
                so_tin_chi = int(tc_str)

                ma_tb = f"TB-{len(lich_su) + 1:03d}-{uuid.uuid4().hex[:4].upper()}"
                tb = {
                    "ma_thong_bao": ma_tb,
                    "ma_sv": ma_sv,
                    "ma_mon": ma_mon,
                    "so_tin_chi": so_tin_chi,
                }
                gui_thong_bao(channel, tb)
                lich_su.append(tb)
                luu_lich_su(lich_su)

            elif chon == "2":
                ma_sv = input("  Mã sinh viên [mặc định SV001]: ").strip() or "SV001"
                ds_mon_mau = [
                    ("KTPM01", 3),
                    ("CSDL02", 4),
                    ("MMT03", 3),
                    ("CTDL04", 4),
                    ("TTNT05", 3),
                ]
                print(f"\nĐang gửi liên tiếp 5 môn cho {ma_sv}...")
                for ma_mon, so_tc in ds_mon_mau:
                    ma_tb = f"TB-{len(lich_su) + 1:03d}-{uuid.uuid4().hex[:4].upper()}"
                    tb = {
                        "ma_thong_bao": ma_tb,
                        "ma_sv": ma_sv,
                        "ma_mon": ma_mon,
                        "so_tin_chi": so_tc,
                    }
                    gui_thong_bao(channel, tb)
                    lich_su.append(tb)
                luu_lich_su(lich_su)
                print("Đã gửi đủ 5 thông báo!")

            elif chon == "3":
                if not lich_su:
                    print("  Chưa có thông báo cũ nào! Hãy chọn 1 để gửi ít nhất 1 môn trước.")
                    continue
                print("\nDanh sách thông báo đã gửi gần đây:")
                hien_thi = lich_su[-10:]
                for idx, item in enumerate(hien_thi, start=1):
                    print(
                        f"  [{idx}] Mã TB: {item['ma_thong_bao']} | "
                        f"SV: {item['ma_sv']} | Môn: {item['ma_mon']} ({item['so_tin_chi']} TC)"
                    )
                chon_cu = input(
                    f"Chọn số thứ tự muốn gửi lại [mặc định {len(hien_thi)} - tin mới nhất]: "
                ).strip()
                vt = int(chon_cu) - 1 if chon_cu else len(hien_thi) - 1
                if 0 <= vt < len(hien_thi):
                    tb_cu = hien_thi[vt]
                    print("  Đang gửi lại thông báo cũ (GIỮ NGUYÊN mã thông báo)...")
                    gui_thong_bao(channel, tb_cu)
                else:
                    print("  Số thứ tự không hợp lệ!")

            elif chon == "0":
                break
            else:
                print("  Lựa chọn không hợp lệ, vui lòng nhập 0, 1, 2 hoặc 3.")
    finally:
        if connection.is_open:
            connection.close()
        print("Đã đóng kết nối RabbitMQ.")


if __name__ == "__main__":
    main()

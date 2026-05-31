# MyFS - Hệ Thống File Bảo Mật

## Giới thiệu

MyFS là hệ thống file bảo mật được xây dựng bằng Python, dùng trong đồ án môn An Toàn Thông Tin & Phòng Hacker.

Hệ thống vận hành dựa trên cơ chế **phân mảnh thông tin** giữa 2 thiết bị vật lý:
- **MyFS.DRI** — Lưu trên Cloud Disk (ổ cứng chính)
- **Meta.KEY** — Lưu trên Removable Disk (USB/ổ rời)

## Tính năng chính

| # | Tính năng | Mô tả |
|---|-----------|-------|
| B1 | Tạo Volume | Tạo file MyFS.DRI + Meta.KEY |
| B2 | Mật khẩu Volume | Thiết lập/đổi/kiểm tra mật khẩu (PBKDF2-SHA256) |
| B3 | Liệt kê file | Hiển thị danh sách tập tin |
| B4 | Mật khẩu file | Đặt/đổi mật khẩu riêng từng file |
| B5 | Mã hóa ngẫu nhiên | AES-256-CBC + Random Padding |
| B6 | Import/Export | Chép file vào/ra MyFS |
| B7 | Xóa/Phục hồi | Soft-delete + Wipe (ghi đè 0x00) |
| B8 | Mật khẩu động | SHA-256(key + ngày) → 6 ký tự hex |
| B9 | PC Binding | Hash phần cứng, chỉ chạy trên máy tạo |
| B10 | Anti-tamper | Phát hiện sửa đổi, tự khôi phục |

## Bắt đầu nhanh

```bash
# 1. Cài đặt môi trường
cd Source
bash setup_env.sh
source .venv/bin/activate

# 2. Mount removable disk
sudo mount /dev/sdb1 /media/removable_disk

# 3. Build
python build.py

# 4. Chạy
python myfs_cli.py
```

## Tài liệu

- [Thiết kế chi tiết](ThietKeFS/Thiết%20kế%20MYFS.md)
- [Hướng dẫn sử dụng & Test Cases](Report/HUONG_DAN_SU_DUNG.md)

## Công nghệ sử dụng

- **Ngôn ngữ:** Python 3.10+
- **Mã hóa:** AES-256-CBC (thư viện `cryptography`)
- **Băm:** PBKDF2-HMAC-SHA256, SHA-256 (thư viện `hashlib`)
- **Cấu trúc dữ liệu:** `struct` (đóng gói nhị phân)

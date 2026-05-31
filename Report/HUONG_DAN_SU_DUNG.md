# Hướng Dẫn Sử Dụng & Test Cases - Hệ Thống File MyFS

## Mục lục
1. [Giới thiệu](#1-giới-thiệu)
2. [Cài đặt & Thiết lập](#2-cài-đặt--thiết-lập)
3. [Hướng dẫn sử dụng](#3-hướng-dẫn-sử-dụng)
4. [Test Cases](#4-test-cases)
5. [Xử lý lỗi thường gặp](#5-xử-lý-lỗi-thường-gặp)

---

## 1. Giới thiệu

### 1.1. Tổng quan
MyFS là hệ thống file bảo mật được xây dựng bằng Python, gồm 2 thành phần vật lý:

| Thành phần | Vị trí | Mô tả |
|-----------|--------|-------|
| **MyFS.DRI** | Cloud Disk (ổ cứng chính) | Chứa Data Area, FAT, Volume Header, Plain Metadata (file > 100MB) |
| **Meta.KEY** | Removable Disk (USB/ổ rời) | Chứa Encrypted Metadata (file ≤ 100MB), Dynamic Key |

### 1.2. Các tính năng chính

| Mã | Tính năng | Mô tả |
|----|-----------|-------|
| B1 | Tạo/Định dạng volume | Tạo file MyFS.DRI và Meta.KEY mới |
| B2 | Mật khẩu volume | Thiết lập, đổi, kiểm tra mật khẩu truy cập |
| B3 | Liệt kê file | Hiển thị danh sách tập tin trong volume |
| B4 | Mật khẩu file | Đặt/đổi mật khẩu riêng cho từng file |
| B5 | Mã hóa ngẫu nhiên | Cùng file + password → bản mã khác nhau mỗi lần |
| B6 | Import/Export | Chép file vào/ra MyFS |
| B7 | Xóa/Phục hồi | Xóa thường (phục hồi được) và xóa vĩnh viễn |
| B8 | Mật khẩu động | Mã thay đổi theo ngày (6 ký tự hex) |
| B9 | PC Binding | Volume chỉ mở được trên máy đã tạo nó |
| B10 | Anti-tamper | Phát hiện chương trình bị sửa đổi, tự khôi phục |

### 1.3. Kiến trúc bảo mật

```
┌──────────────────────────────────────────────────────────┐
│                    CLOUD DISK                             │
│  ┌──────────────────────────────────────────────────┐    │
│  │                  MyFS.DRI                         │    │
│  │  ┌────────────┬──────────┬──────┬─────────────┐  │    │
│  │  │ Volume     │ Plain    │ FAT  │ Data Area   │  │    │
│  │  │ Header     │ Metadata │      │ (Blocks)    │  │    │
│  │  │ (PC Hash,  │ (>100MB) │      │             │  │    │
│  │  │  PW Hash)  │          │      │             │  │    │
│  │  └────────────┴──────────┴──────┴─────────────┘  │    │
│  └──────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│                  REMOVABLE DISK                           │
│  ┌──────────────────────────────────────────────────┐    │
│  │                  Meta.KEY                         │    │
│  │  ┌────────────┬──────────────────┬────────────┐  │    │
│  │  │ Key Header │ Encrypted        │ Dynamic    │  │    │
│  │  │ (Salt, IV) │ Metadata (≤100MB)│ Key        │  │    │
│  │  └────────────┴──────────────────┴────────────┘  │    │
│  └──────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────┘
```

---

## 2. Cài đặt & Thiết lập

### 2.1. Yêu cầu hệ thống
- **Hệ điều hành:** Linux (Ubuntu 20.04+)
- **Python:** 3.8 trở lên
- **Removable Disk:** USB hoặc ổ cứng rời (được mount tại `/media/removable_disk`)

### 2.2. Cài đặt

```bash
# Bước 1: Mở terminal và di chuyển đến thư mục Source
cd /home/client/Desktop/MyFS/Source

# Bước 2: Chạy script cài đặt môi trường
bash setup_env.sh

# Bước 3: Kích hoạt virtual environment
source .venv/bin/activate

# Bước 4: Mount removable disk (cần sudo)
sudo mount /dev/sdb1 /media/removable_disk

# Bước 5: Build chương trình
python build.py

# Bước 6: Chạy chương trình
python myfs_cli.py
```

### 2.3. Cấu trúc thư mục

```
MyFS/
├── Source/                       # Mã nguồn
│   ├── .venv/                   # Python virtual environment
│   ├── myfs_backup/             # Bản backup sạch (anti-tamper)
│   ├── myfs_config.py           # Hằng số, cấu hình
│   ├── myfs_structures.py       # Cấu trúc dữ liệu nhị phân
│   ├── myfs_crypto.py           # Mã hóa AES-256-CBC, PBKDF2
│   ├── myfs_fat.py              # Quản lý bảng FAT
│   ├── myfs_operations.py       # Import/Export/Delete/Recover
│   ├── myfs_auth.py             # Xác thực mật khẩu, PC binding
│   ├── myfs_antitamper.py       # Tự bảo vệ chương trình
│   ├── myfs_cli.py              # Giao diện dòng lệnh
│   ├── build.py                 # Script build chính
│   ├── setup_env.sh             # Script cài đặt môi trường
│   ├── requirements.txt         # Danh sách thư viện
│   ├── myfs_integrity.hash      # Hash kiểm tra toàn vẹn
│   └── MyFS.DRI                 # File volume (sau khi tạo)
├── Report/                      # Báo cáo
│   └── HUONG_DAN_SU_DUNG.md    # File này
├── ThietKeFS/                   # Tài liệu thiết kế
└── README.md                    # Giới thiệu dự án
```

---

## 3. Hướng dẫn sử dụng

### 3.1. Tạo Volume mới (B1)

1. Chạy `python myfs_cli.py`
2. Chọn **1. Tạo / Định dạng Volume mới**
3. Nhập thông tin:
   - Đường dẫn MyFS.DRI (Enter = mặc định)
   - Đường dẫn Meta.KEY (Enter = `/media/removable_disk/Meta.KEY`)
   - Dung lượng (MB), mặc định 500MB
   - Mật khẩu volume (nhập 2 lần)
4. Ghi nhớ **mã động** hiển thị sau khi tạo

### 3.2. Mở Volume (B2, B8, B9)

Khi mở volume, hệ thống kiểm tra 3 lớp bảo mật:
1. **PC Binding (B9):** Máy tính có phải máy đã tạo volume không?
2. **Mật khẩu Volume (B2):** Nhập mật khẩu đã đặt khi tạo
3. **Mật khẩu Động (B8):** Nhập mã 6 ký tự hex (thay đổi mỗi ngày)

> **Lưu ý:** Để xem mã động, sau khi vào volume chọn **9. Xem mã động hôm nay**

### 3.3. Import file (B6)

1. Trong menu quản lý, chọn **2. Import tập tin vào MyFS**
2. Nhập đường dẫn file nguồn
3. Nếu file ≤ 100MB: nhập mật khẩu file (sẽ được mã hóa AES-256-CBC)
4. Nếu file > 100MB: lưu plaintext (không cần mật khẩu file)

### 3.4. Export file (B6)

1. Chọn **3. Export tập tin từ MyFS**
2. Xem danh sách file, nhập tên file cần xuất
3. Nếu file mã hóa: nhập mật khẩu file
4. Chọn đường dẫn đích (Enter = vị trí gốc khi import)

### 3.5. Đổi mật khẩu file (B4)

1. Chọn **4. Đặt/Đổi mật khẩu tập tin**
2. Nhập tên file, mật khẩu cũ, mật khẩu mới
3. Hệ thống sẽ: giải mã → tạo IV mới → mã hóa lại (B5)

### 3.6. Xóa file (B7)

**Xóa thường (có thể phục hồi):**
- Chọn **5. Xóa tập tin (thường)**
- Chỉ đánh dấu StatusFlag = DELETED, dữ liệu vẫn còn

**Xóa vĩnh viễn (wipe):**
- Chọn **6. Xóa tập tin (vĩnh viễn)**
- Ghi đè toàn bộ data blocks bằng 0x00
- Giải phóng FAT entries
- **KHÔNG THỂ phục hồi!**

### 3.7. Phục hồi file đã xóa (A3)

1. Chọn **7. Phục hồi tập tin đã xóa**
2. Xem danh sách file đã xóa thường
3. Nhập tên file cần phục hồi
4. Chỉ phục hồi được file xóa thường, không phục hồi file đã wipe

---

## 4. Test Cases

### Chuẩn bị test

```bash
# Kích hoạt môi trường
cd /home/client/Desktop/MyFS/Source
source .venv/bin/activate

# Đảm bảo removable disk đã mount
sudo mount /dev/sdb1 /media/removable_disk

# Build chương trình
python build.py

# Tạo file test
echo "Đây là nội dung file test nhỏ" > /tmp/test_small.txt
dd if=/dev/urandom of=/tmp/test_large.bin bs=1M count=150 2>/dev/null
```

---

### TC01: Tạo Volume mới (B1)

**Mục đích:** Kiểm tra tạo volume MyFS.DRI và Meta.KEY

**Các bước thực hiện:**
1. Chạy `python myfs_cli.py`
2. Chọn 1 (Tạo Volume mới)
3. Nhập đường dẫn mặc định (Enter)
4. Nhập dung lượng: 100 (MB)
5. Nhập mật khẩu: `abc123`

**Kết quả mong đợi:**
- ✅ File `MyFS.DRI` được tạo (~100MB + header)
- ✅ File `/media/removable_disk/Meta.KEY` được tạo
- ✅ Hiển thị mã động 6 ký tự
- ✅ Hiển thị thông tin volume

**Kiểm tra:**
```bash
ls -lh ../MyFS.DRI
ls -lh /media/removable_disk/Meta.KEY
```

---

### TC02: Đặt/Đổi mật khẩu Volume (B2)

**Mục đích:** Kiểm tra thiết lập và đổi mật khẩu

**Các bước:**
1. Mở volume với mật khẩu `abc123`
2. Chọn 8 (Đổi mật khẩu Volume)
3. Nhập mật khẩu cũ: `abc123`
4. Nhập mật khẩu mới: `newpass456`
5. Đóng volume (0)
6. Thử mở lại với `abc123` → thất bại
7. Mở lại với `newpass456` → thành công

**Kết quả mong đợi:**
- ✅ Mật khẩu cũ bị từ chối
- ✅ Mật khẩu mới hoạt động
- ✅ Metadata được mã hóa lại với khóa mới

---

### TC03: Liệt kê file (B3)

**Mục đích:** Kiểm tra hiển thị danh sách file

**Các bước:**
1. Mở volume
2. Chọn 1 (Liệt kê file)
3. Kiểm tra danh sách hiển thị đúng

**Kết quả mong đợi:**
- ✅ Volume trống → thông báo "chưa có tập tin"
- ✅ Sau import → hiển thị đúng tên, kích thước, trạng thái

---

### TC04: Đặt/Đổi mật khẩu file (B4)

**Mục đích:** Kiểm tra mã hóa lại file khi đổi password

**Các bước:**
1. Import file test (mật khẩu file: `file123`)
2. Chọn 4 (Đặt/Đổi mật khẩu)
3. Nhập mật khẩu cũ: `file123`, mới: `file456`
4. Export file với mật khẩu `file123` → thất bại
5. Export file với mật khẩu `file456` → thành công

**Kết quả mong đợi:**
- ✅ Mật khẩu cũ bị từ chối khi export
- ✅ Mật khẩu mới giải mã đúng
- ✅ IV mới được sinh (bản mã khác hoàn toàn)

---

### TC05: Mã hóa ngẫu nhiên (B5)

**Mục đích:** Cùng file và password → bản mã khác nhau mỗi lần

**Các bước (sử dụng CLI):**
1. Import một file test nhỏ (VD: `test.txt`) với mật khẩu `abc123`
2. Chọn menu **3. Export tập tin**, nhập tên `test.txt`, chọn **y** khi được hỏi "Xuất bản mã (Raw Ciphertext)". Lưu file xuất ra thành `raw1.bin`.
3. Chọn menu **4. Đổi mật khẩu tập tin**, đổi mật khẩu `test.txt` từ `abc123` thành `abc123` (hoặc mật khẩu mới). Hệ thống sẽ sinh IV mới và mã hóa lại với random padding mới.
4. Lặp lại bước 2, xuất bản mã (Raw Ciphertext) và lưu thành `raw2.bin`.
5. So sánh kích thước và nội dung của `raw1.bin` và `raw2.bin` (ví dụ dùng lệnh `ls -l` và `cmp` trên Linux).

**Hoặc kiểm tra bằng script:**
```python
# Chạy trong thư mục Source (đã activate venv)
from myfs_crypto import encrypt_aes256_cbc, derive_key, generate_iv

data = b"Test data for encryption"
key = derive_key("password", b"0123456789abcdef")
iv = generate_iv()

enc1 = encrypt_aes256_cbc(data, key, iv)
enc2 = encrypt_aes256_cbc(data, key, iv)

print(f"Bản mã 1: {len(enc1)} bytes - {enc1[:20].hex()}...")
print(f"Bản mã 2: {len(enc2)} bytes - {enc2[:20].hex()}...")
print(f"Giống nhau: {enc1 == enc2}")  # Phải là False
```

**Kết quả mong đợi:**
- ✅ Hai bản mã có nội dung khác nhau
- ✅ Hai bản mã có chiều dài khác nhau (do random padding)
- ✅ Cả hai đều giải mã ra cùng plaintext gốc

---

### TC06: Import/Export file (B6)

**Mục đích:** Kiểm tra import file vào và export ra khớp hoàn toàn

**Các bước:**
1. Tạo file test: `echo "Hello MyFS" > /tmp/test_import.txt`
2. Mở volume, chọn 2 (Import)
3. Nhập đường dẫn: `/tmp/test_import.txt`
4. Nhập mật khẩu file: `test123`
5. Chọn 3 (Export)
6. Nhập tên file: `test_import.txt`
7. Nhập mật khẩu file: `test123`
8. Xuất ra: `/tmp/test_export.txt`

**Kiểm tra:**
```bash
md5sum /tmp/test_import.txt /tmp/test_export.txt
diff /tmp/test_import.txt /tmp/test_export.txt
```

**Kết quả mong đợi:**
- ✅ MD5/SHA256 hash giống nhau
- ✅ `diff` không có output (file hoàn toàn giống)

---

### TC07: Xóa thường & Phục hồi (B7, A3)

**Mục đích:** Kiểm tra xóa thường và phục hồi

**Các bước:**
1. Import file `test1.txt`
2. Liệt kê → file hiển thị ACTIVE
3. Chọn 5 (Xóa thường) → nhập tên `test1.txt`
4. Liệt kê → file hiển thị DELETED
5. Chọn 7 (Phục hồi) → nhập `test1.txt`
6. Liệt kê → file hiển thị ACTIVE
7. Export file → kiểm tra nội dung đúng

**Kết quả mong đợi:**
- ✅ File chuyển sang DELETED khi xóa thường
- ✅ File chuyển lại ACTIVE khi phục hồi
- ✅ Nội dung file không bị mất

---

### TC08: Xóa vĩnh viễn (B7)

**Mục đích:** Kiểm tra xóa vĩnh viễn không thể phục hồi

**Các bước:**
1. Import file `test2.txt`
2. Chọn 6 (Xóa vĩnh viễn) → nhập `XOA` xác nhận
3. Chọn 7 (Phục hồi) → nhập `test2.txt`

**Kết quả mong đợi:**
- ✅ Data blocks bị ghi đè bằng 0x00
- ✅ FAT entries được giải phóng
- ✅ Phục hồi thất bại: "đã bị xóa vĩnh viễn"

---

### TC09: Mật khẩu động (B8)

**Mục đích:** Kiểm tra mã động thay đổi theo ngày

**Các bước:**
1. Mở volume, vào menu quản lý
2. Chọn 9 (Xem mã động hôm nay)
3. Ghi nhớ mã hiển thị
4. Đóng volume
5. Mở lại, nhập đúng mã → thành công
6. Mở lại, nhập sai mã → thất bại

**Kiểm tra mã thay đổi theo ngày:**
```python
from myfs_crypto import generate_dynamic_code
import datetime

key = b'\x01' * 32  # Test key

# Mã hôm nay
code_today = generate_dynamic_code(key)
print(f"Mã hôm nay: {code_today}")

# Mô phỏng ngày mai (thay đổi)
# (Trong thực tế, chạy vào ngày khác sẽ cho mã khác)
```

**Kết quả mong đợi:**
- ✅ Mã đúng → vào được volume
- ✅ Mã sai → bị từ chối
- ✅ Mã thay đổi mỗi ngày

---

### TC10: PC Binding (B9)

**Mục đích:** Kiểm tra volume chỉ mở được trên máy đã tạo

**Các bước:**
1. Tạo volume trên máy A
2. Copy MyFS.DRI và Meta.KEY sang máy B
3. Thử mở trên máy B → bị từ chối

**Mô phỏng trên cùng máy:**
```python
from myfs_crypto import get_pc_binding_hash, verify_pc_binding

# Hash máy hiện tại
current_hash = get_pc_binding_hash()
print(f"PC Hash: {current_hash.hex()}")

# Kiểm tra khớp
print(f"Máy hiện tại: {verify_pc_binding(current_hash)}")  # True

# Giả lập máy khác
fake_hash = b'\x00' * 32
print(f"Máy khác: {verify_pc_binding(fake_hash)}")  # False
```

**Kết quả mong đợi:**
- ✅ Trên máy gốc: mở thành công
- ✅ Trên máy khác: "Máy tính này không được phép truy cập"

---

### TC11: Anti-tamper (B10)

**Mục đích:** Phát hiện chương trình bị sửa đổi

**Các bước:**
1. Build chương trình: `python build.py`
2. Chạy bình thường → OK
3. Sửa đổi 1 file bất kỳ (ví dụ thêm 1 dòng comment vào `myfs_config.py`)
4. Chạy lại `python myfs_cli.py`
5. Chương trình phát hiện bất thường
6. Tự khôi phục từ backup

**Kiểm tra:**
```bash
# Sửa file
echo "# tampered" >> myfs_config.py

# Chạy lại
python myfs_cli.py
# → Phát hiện bất thường, tự khôi phục

# Kiểm tra file đã được khôi phục
tail -1 myfs_config.py  # Không còn "# tampered"
```

**Kết quả mong đợi:**
- ✅ Phát hiện file bị thay đổi
- ✅ Thông báo tên file bị sửa
- ✅ Tự khôi phục từ backup (nếu có)

---

### TC12: Import file > 100MB (B6)

**Mục đích:** Kiểm tra file lớn lưu plaintext, metadata trong DRI

**Các bước:**
1. Tạo file test > 100MB: `dd if=/dev/urandom of=/tmp/test_large.bin bs=1M count=150`
2. Import file → không yêu cầu mật khẩu file
3. Liệt kê → hiển thị loại "Thường"
4. Export → không cần mật khẩu file

**Kết quả mong đợi:**
- ✅ Import thành công không cần mật khẩu file
- ✅ Metadata lưu plaintext trong MyFS.DRI
- ✅ Export khớp checksum với file gốc

---

### TC13: Import file ≤ 100MB (B6)

**Mục đích:** Kiểm tra file nhỏ được mã hóa, metadata trong Meta.KEY

**Các bước:**
1. Tạo file test < 100MB: `echo "Secret data" > /tmp/test_secret.txt`
2. Import file → yêu cầu đặt mật khẩu file
3. Liệt kê → hiển thị loại "Mã hóa"
4. Export không có mật khẩu → thất bại
5. Export với đúng mật khẩu → thành công

**Kết quả mong đợi:**
- ✅ Yêu cầu mật khẩu file khi import
- ✅ Dữ liệu mã hóa AES-256-CBC trong Data Area
- ✅ Metadata mã hóa trong Meta.KEY
- ✅ Export chỉ thành công khi có đúng mật khẩu

---

### Bảng tổng hợp Test Cases

| Test | Chức năng | Mô tả | Trạng thái |
|------|-----------|-------|-----------|
| TC01 | B1 | Tạo volume mới | ⬜ Chưa test |
| TC02 | B2 | Đặt/đổi mật khẩu volume | ⬜ Chưa test |
| TC03 | B3 | Liệt kê file | ⬜ Chưa test |
| TC04 | B4 | Đặt/đổi mật khẩu file | ⬜ Chưa test |
| TC05 | B5 | Mã hóa ngẫu nhiên | ⬜ Chưa test |
| TC06 | B6 | Import/Export file | ⬜ Chưa test |
| TC07 | B7+A3 | Xóa thường + phục hồi | ⬜ Chưa test |
| TC08 | B7 | Xóa vĩnh viễn | ⬜ Chưa test |
| TC09 | B8 | Mật khẩu động | ⬜ Chưa test |
| TC10 | B9 | PC Binding | ⬜ Chưa test |
| TC11 | B10 | Anti-tamper | ⬜ Chưa test |
| TC12 | B6 | Import file > 100MB | ⬜ Chưa test |
| TC13 | B6 | Import file ≤ 100MB (mã hóa) | ⬜ Chưa test |

---

## 5. Xử lý lỗi thường gặp

### Lỗi: "Không tìm thấy file Meta.KEY trên removable disk"
**Nguyên nhân:** Removable disk chưa được mount  
**Giải pháp:**
```bash
sudo mount /dev/sdb1 /media/removable_disk
```

### Lỗi: "Máy tính này không được phép truy cập volume này"
**Nguyên nhân:** Volume được tạo trên máy khác (PC Binding)  
**Giải pháp:** Phải sử dụng đúng máy đã tạo volume

### Lỗi: "Phát hiện chương trình bị sửa đổi bất thường"
**Nguyên nhân:** File chương trình bị thay đổi  
**Giải pháp:** Chạy `python build.py` để rebuild và cập nhật hash

### Lỗi: "Giải mã thất bại"
**Nguyên nhân:** Sai mật khẩu file  
**Giải pháp:** Nhập đúng mật khẩu đã đặt khi import

### Lỗi: "Không đủ không gian trống trong volume"
**Nguyên nhân:** Data Area đã đầy  
**Giải pháp:** Xóa bớt file hoặc tạo volume mới với dung lượng lớn hơn

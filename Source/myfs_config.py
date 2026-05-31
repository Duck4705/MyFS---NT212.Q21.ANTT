# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Configuration - Hằng số và cấu hình hệ thống           ║
║  Định nghĩa tất cả hằng số, kích thước, đường dẫn mặc định   ║
╚══════════════════════════════════════════════════════════════╝
"""

import os

# ============================================================
# MAGIC NUMBERS - Chuỗi nhận diện định dạng file
# ============================================================
MAGIC_DRI = b"MYFS"       # Magic number cho file MyFS.DRI
MAGIC_KEY = b"MKEY"       # Magic number cho file Meta.KEY

# ============================================================
# KÍCH THƯỚC BLOCK VÀ VOLUME
# ============================================================
BLOCK_SIZE = 4096          # Kích thước 1 block dữ liệu: 4KB
DEFAULT_TOTAL_BLOCKS = 128000  # Mặc định ~500MB (128000 * 4KB)
MAX_FILES = 100            # Số lượng file tối đa trong volume
MAX_FILE_SIZE = 4 * 1024 * 1024 * 1024  # 4GB - dung lượng tối đa mỗi file
IMPORTANT_FILE_THRESHOLD = 100 * 1024 * 1024  # 100MB - ngưỡng file quan trọng

# ============================================================
# GIÁ TRỊ BẢNG FAT - Trạng thái của từng block
# ============================================================
FAT_FREE = 0x00000000     # Block trống, chưa có dữ liệu
FAT_EOF  = 0xFFFFFFFF     # Block cuối cùng của file (End of File)
FAT_BAD  = 0xFFFFFFFE     # Block bị hỏng, không được ghi đè

# ============================================================
# CỜ TRẠNG THÁI FILE (Status Flag)
# ============================================================
STATUS_ACTIVE  = 0x01     # File đang tồn tại và hoạt động
STATUS_DELETED = 0x02     # File đã bị xóa thường (có thể phục hồi)
STATUS_WIPED   = 0x03     # File đã bị xóa vĩnh viễn (không phục hồi)

# ============================================================
# KÍCH THƯỚC CÁC TRƯỜNG DỮ LIỆU (bytes)
# ============================================================
SIZE_FILENAME      = 256    # Tên file: 256 bytes
SIZE_ORIGINAL_PATH = 512    # Đường dẫn gốc: 512 bytes
SIZE_ATTRIBUTES    = 4      # Thuộc tính file: 4 bytes (uint32)
SIZE_FILE_SIZE     = 8      # Kích thước file: 8 bytes (uint64)
SIZE_START_BLOCK   = 4      # Block bắt đầu: 4 bytes (uint32)
SIZE_STATUS_FLAG   = 1      # Cờ trạng thái: 1 byte (uint8)
SIZE_IV            = 16     # Initialization Vector: 16 bytes
SIZE_SALT          = 16     # Salt: 16 bytes
SIZE_HASH          = 32     # SHA-256 hash: 32 bytes
SIZE_MAGIC         = 4      # Magic number: 4 bytes
SIZE_BLOCK_SIZE    = 4      # Block size field: 4 bytes
SIZE_TOTAL_BLOCKS  = 4      # Total blocks field: 4 bytes

# ============================================================
# KÍCH THƯỚC CÁC CẤU TRÚC DỮ LIỆU (tính toán)
# ============================================================

# Volume Header (Superblock) trong MyFS.DRI: 76 bytes
VOLUME_HEADER_SIZE = (
    SIZE_MAGIC +            # Magic_DRI: 4B
    SIZE_BLOCK_SIZE +       # Block_Size: 4B
    SIZE_TOTAL_BLOCKS +     # Total_Blocks: 4B
    SIZE_HASH +             # PC_Binding_Hash: 32B
    SIZE_HASH               # Password_Hash: 32B
)  # = 76 bytes

# Plain Metadata Entry (file > 100MB) trong MyFS.DRI: 785 bytes
PLAIN_META_ENTRY_SIZE = (
    SIZE_FILENAME +         # File_Name: 256B
    SIZE_ORIGINAL_PATH +    # Original_Path: 512B
    SIZE_ATTRIBUTES +       # File_Attributes: 4B
    SIZE_FILE_SIZE +        # File_Size: 8B
    SIZE_START_BLOCK +      # Start_Block: 4B
    SIZE_STATUS_FLAG        # Status_Flag: 1B
)  # = 785 bytes

# Plain Metadata Table: 100 entries
PLAIN_META_TABLE_SIZE = PLAIN_META_ENTRY_SIZE * MAX_FILES  # = 78,500 bytes

# Key Header trong Meta.KEY: 36 bytes
KEY_HEADER_SIZE = (
    SIZE_MAGIC +            # Magic_Key: 4B
    SIZE_SALT +             # Global_Salt: 16B
    SIZE_IV                 # Master_IV: 16B
)  # = 36 bytes

# Encrypted Metadata Entry (file ≤ 100MB) trước mã hóa: 833 bytes
ENCRYPTED_META_ENTRY_SIZE = (
    SIZE_FILENAME +         # File_Name: 256B
    SIZE_ORIGINAL_PATH +    # Original_Path: 512B
    SIZE_ATTRIBUTES +       # File_Attributes: 4B
    SIZE_FILE_SIZE +        # File_Size: 8B
    SIZE_START_BLOCK +      # Start_Block: 4B
    SIZE_IV +               # Encryption_IV: 16B
    SIZE_HASH +             # File_Hash: 32B
    SIZE_STATUS_FLAG        # Status_Flag: 1B
)  # = 833 bytes

# Encrypted Metadata Table (trước mã hóa): 100 entries
ENCRYPTED_META_TABLE_SIZE = ENCRYPTED_META_ENTRY_SIZE * MAX_FILES  # = 83,300 bytes

# ============================================================
# VỊ TRÍ (OFFSET) CÁC PHÂN VÙNG TRONG MyFS.DRI
# ============================================================
# Phân vùng 1: Volume Header
DRI_VOLUME_HEADER_OFFSET = 0

# Phân vùng 2: Plain Metadata Table (ngay sau Volume Header)
DRI_PLAIN_META_OFFSET = VOLUME_HEADER_SIZE  # = 76

# Phân vùng 3: FAT (ngay sau Plain Metadata Table)
# Kích thước FAT = Total_Blocks * 4 bytes (mỗi entry là uint32)
DRI_FAT_OFFSET = DRI_PLAIN_META_OFFSET + PLAIN_META_TABLE_SIZE  # = 78,576

# Phân vùng 4: Data Area (ngay sau FAT)
# Vị trí Data Area phụ thuộc vào Total_Blocks, sẽ tính khi tạo volume
def get_data_area_offset(total_blocks):
    """Tính vị trí bắt đầu của Data Area dựa trên tổng số blocks."""
    fat_size = total_blocks * 4  # Mỗi entry FAT là 4 bytes (uint32)
    return DRI_FAT_OFFSET + fat_size

# ============================================================
# ĐƯỜNG DẪN MẶC ĐỊNH
# ============================================================
# Đường dẫn mặc định cho file MyFS.DRI (Cloud disk)
DEFAULT_DRI_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "MyFS.DRI")

# Đường dẫn mặc định cho file Meta.KEY (Removable disk)
DEFAULT_KEY_PATH = "/media/removable_disk/Meta.KEY"

# Đường dẫn file cấu hình lưu hash kiểm tra toàn vẹn
INTEGRITY_HASH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "myfs_integrity.hash")

# Đường dẫn thư mục backup
BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "myfs_backup")

# ============================================================
# CẤU HÌNH MÃ HÓA
# ============================================================
PBKDF2_ITERATIONS = 100000    # Số vòng lặp PBKDF2 (chống brute-force)
AES_KEY_SIZE = 32             # AES-256: khóa 32 bytes
AES_BLOCK_SIZE = 16           # AES block size: 16 bytes
RANDOM_PADDING_MIN = 16       # Random padding tối thiểu: 16 bytes
RANDOM_PADDING_MAX = 256      # Random padding tối đa: 256 bytes

# ============================================================
# CẤU HÌNH MẬT KHẨU ĐỘNG
# ============================================================
DYNAMIC_PASSWORD_LENGTH = 6   # Độ dài mã động: 6 ký tự

# ============================================================
# THÔNG BÁO LỖI
# ============================================================
ERR_VOLUME_NOT_FOUND = "Không tìm thấy file volume MyFS.DRI"
ERR_KEY_NOT_FOUND = "Không tìm thấy file Meta.KEY trên removable disk"
ERR_WRONG_PASSWORD = "Mật khẩu không chính xác"
ERR_WRONG_DYNAMIC = "Mã động không chính xác"
ERR_PC_BINDING = "Máy tính này không được phép truy cập volume này"
ERR_FILE_NOT_FOUND = "Không tìm thấy tập tin trong MyFS"
ERR_FILE_EXISTS = "Tập tin đã tồn tại trong MyFS"
ERR_VOLUME_FULL = "Volume đã đầy, không thể thêm file mới"
ERR_NO_SPACE = "Không đủ không gian trống trong volume"
ERR_MAX_FILES = "Đã đạt giới hạn tối đa 100 tập tin"
ERR_FILE_TOO_LARGE = "Kích thước file vượt quá 4GB"
ERR_TAMPERED = "Phát hiện chương trình bị sửa đổi bất thường!"
ERR_MAGIC_INVALID = "File không phải định dạng MyFS hợp lệ"

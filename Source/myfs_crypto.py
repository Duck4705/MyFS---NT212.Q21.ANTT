# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Crypto - Module mã hóa và bảo mật                    ║
║  AES-256-CBC, PBKDF2-HMAC-SHA256, SHA-256                   ║
║  Mật khẩu động, PC Binding Hash                             ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import hashlib
import uuid
import platform
import subprocess
import datetime
import struct

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding as sym_padding
from cryptography.hazmat.backends import default_backend

from myfs_config import *


# ============================================================
# HÀM SINH SỐ NGẪU NHIÊN
# ============================================================

def generate_salt():
    """
    Sinh chuỗi Salt ngẫu nhiên 16 bytes.
    Dùng cho PBKDF2 khi băm mật khẩu.
    """
    return os.urandom(SIZE_SALT)


def generate_iv():
    """
    Sinh Initialization Vector (IV) ngẫu nhiên 16 bytes.
    Dùng cho mã hóa AES-256-CBC.
    Mỗi lần mã hóa phải sinh IV mới để đảm bảo bản mã khác nhau.
    """
    return os.urandom(SIZE_IV)


def generate_random_padding():
    """
    Sinh đoạn byte ngẫu nhiên với chiều dài ngẫu nhiên.
    Nối vào cuối plaintext trước khi mã hóa để:
    - Thay đổi chiều dài bản mã mỗi lần
    - Thay đổi cấu trúc block
    Trả về: (padding_bytes, padding_length)
    """
    # Chiều dài ngẫu nhiên từ RANDOM_PADDING_MIN đến RANDOM_PADDING_MAX
    pad_len = int.from_bytes(os.urandom(2), 'big') % (RANDOM_PADDING_MAX - RANDOM_PADDING_MIN + 1) + RANDOM_PADDING_MIN
    padding = os.urandom(pad_len)
    return padding, pad_len


def generate_dynamic_key():
    """
    Sinh khóa động ngẫu nhiên 32 bytes.
    Khóa này được lưu trong Meta.KEY và dùng để tạo mật khẩu động.
    """
    return os.urandom(32)


# ============================================================
# HÀM BĂM (HASH)
# ============================================================

def hash_sha256(data):
    """
    Tính SHA-256 hash của dữ liệu.
    Trả về: 32 bytes hash value.
    
    Args:
        data (bytes): Dữ liệu cần băm
    Returns:
        bytes: 32 bytes SHA-256 hash
    """
    return hashlib.sha256(data).digest()


def hash_password(password, salt):
    """
    Băm mật khẩu bằng PBKDF2-HMAC-SHA256.
    Dùng để lưu và kiểm tra mật khẩu volume (không lưu plaintext).
    
    Args:
        password (str): Mật khẩu người dùng nhập
        salt (bytes): Salt ngẫu nhiên 16 bytes
    Returns:
        bytes: 32 bytes hash value
    """
    return hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        PBKDF2_ITERATIONS,
        dklen=SIZE_HASH
    )


def derive_key(password, salt):
    """
    Dẫn xuất khóa AES-256 từ mật khẩu bằng PBKDF2.
    Dùng để tạo khóa mã hóa/giải mã nội dung file.
    
    Args:
        password (str): Mật khẩu file
        salt (bytes): Salt (thường dùng Global_Salt hoặc kết hợp)
    Returns:
        bytes: 32 bytes AES-256 key
    """
    return hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        PBKDF2_ITERATIONS,
        dklen=AES_KEY_SIZE
    )


# ============================================================
# MÃ HÓA / GIẢI MÃ AES-256-CBC
# ============================================================

def encrypt_aes256_cbc(plaintext, key, iv):
    """
    Mã hóa dữ liệu bằng AES-256-CBC với random padding.
    
    Quy trình:
    1. Sinh random padding (chiều dài ngẫu nhiên)
    2. Nối random padding vào cuối plaintext
    3. Thêm PKCS7 padding (để AES block alignment)
    4. Mã hóa bằng AES-256-CBC với IV cho trước
    
    Args:
        plaintext (bytes): Dữ liệu gốc cần mã hóa
        key (bytes): Khóa AES-256 (32 bytes)
        iv (bytes): Initialization Vector (16 bytes)
    Returns:
        bytes: Dữ liệu đã mã hóa (ciphertext)
    """
    # Bước 1: Sinh random padding
    rand_padding, rand_pad_len = generate_random_padding()
    
    # Bước 2: Nối random padding vào cuối plaintext
    # Lưu chiều dài random padding ở 4 bytes cuối (trước PKCS7 padding)
    # để biết cần cắt bao nhiêu khi giải mã
    data_with_padding = plaintext + rand_padding + struct.pack('<I', rand_pad_len)
    
    # Bước 3: Thêm PKCS7 padding cho AES block alignment (16 bytes)
    padder = sym_padding.PKCS7(128).padder()
    padded_data = padder.update(data_with_padding) + padder.finalize()
    
    # Bước 4: Mã hóa AES-256-CBC
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()
    
    return ciphertext


def decrypt_aes256_cbc(ciphertext, key, iv, original_size):
    """
    Giải mã dữ liệu AES-256-CBC và loại bỏ random padding.
    
    Quy trình:
    1. Giải mã AES-256-CBC
    2. Loại bỏ PKCS7 padding
    3. Đọc chiều dài random padding từ 4 bytes cuối
    4. Cắt bỏ random padding và 4 bytes length
    5. Trả về plaintext gốc (dựa vào original_size)
    
    Args:
        ciphertext (bytes): Dữ liệu đã mã hóa
        key (bytes): Khóa AES-256 (32 bytes)
        iv (bytes): Initialization Vector (16 bytes)
        original_size (int): Kích thước file gốc (để cắt chính xác)
    Returns:
        bytes: Dữ liệu gốc (plaintext)
    """
    # Bước 1: Giải mã AES-256-CBC
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(ciphertext) + decryptor.finalize()
    
    # Bước 2: Loại bỏ PKCS7 padding
    unpadder = sym_padding.PKCS7(128).unpadder()
    data_with_padding = unpadder.update(padded_data) + unpadder.finalize()
    
    # Bước 3: Trả về đúng original_size bytes đầu tiên
    return data_with_padding[:original_size]


def encrypt_metadata_table(metadata_bytes, key, iv):
    """
    Mã hóa toàn bộ bảng Encrypted Metadata Table.
    Dùng cho Meta.KEY - mã hóa phần metadata của file quan trọng.
    
    Args:
        metadata_bytes (bytes): Dữ liệu metadata table (chưa mã hóa)
        key (bytes): Khóa AES-256 dẫn xuất từ mật khẩu volume
        iv (bytes): Master_IV từ Key Header
    Returns:
        bytes: Metadata table đã mã hóa
    """
    # PKCS7 padding cho AES block alignment
    padder = sym_padding.PKCS7(128).padder()
    padded_data = padder.update(metadata_bytes) + padder.finalize()
    
    # Mã hóa AES-256-CBC
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    return encryptor.update(padded_data) + encryptor.finalize()


def decrypt_metadata_table(ciphertext, key, iv):
    """
    Giải mã bảng Encrypted Metadata Table.
    
    Args:
        ciphertext (bytes): Metadata table đã mã hóa
        key (bytes): Khóa AES-256 dẫn xuất từ mật khẩu volume
        iv (bytes): Master_IV từ Key Header
    Returns:
        bytes: Metadata table đã giải mã
    """
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(ciphertext) + decryptor.finalize()
    
    # Loại bỏ PKCS7 padding
    unpadder = sym_padding.PKCS7(128).unpadder()
    return unpadder.update(padded_data) + unpadder.finalize()


# ============================================================
# MẬT KHẨU ĐỘNG (Dynamic Password)
# ============================================================

def generate_dynamic_code(dynamic_key):
    """
    Tạo mã động dựa trên ngày hiện tại.
    
    Công thức: SHA-256(dynamic_key + YYYYMMDD)
    Lấy 6 ký tự hex đầu tiên làm mã động.
    
    Mã này thay đổi mỗi ngày, đơn giản hơn TOTP chuẩn
    nhưng vẫn đáp ứng yêu cầu mật khẩu thay đổi theo thời gian.
    
    Args:
        dynamic_key (bytes): Khóa động 32 bytes (lưu trong Meta.KEY)
    Returns:
        str: Mã động 6 ký tự (hex)
    """
    # Lấy ngày hiện tại theo định dạng YYYYMMDD
    today = datetime.datetime.now().strftime('%Y%m%d')
    
    # Tính SHA-256(dynamic_key + YYYYMMDD)
    combined = dynamic_key + today.encode('utf-8')
    hash_value = hashlib.sha256(combined).hexdigest()
    
    # Lấy 6 ký tự đầu làm mã động
    return hash_value[:DYNAMIC_PASSWORD_LENGTH]


def verify_dynamic_code(dynamic_key, user_input):
    """
    Kiểm tra mã động người dùng nhập.
    
    Args:
        dynamic_key (bytes): Khóa động 32 bytes
        user_input (str): Mã động người dùng nhập
    Returns:
        bool: True nếu mã đúng
    """
    expected = generate_dynamic_code(dynamic_key)
    return user_input.lower() == expected.lower()


# ============================================================
# PC BINDING - Ràng buộc thiết bị
# ============================================================

def get_pc_binding_hash():
    """
    Tạo hash định danh phần cứng máy tính.
    
    Thu thập thông tin:
    - MAC Address (địa chỉ mạng)
    - CPU Info (thông tin bộ xử lý)
    - Motherboard Serial (nếu có)
    
    Sau đó băm SHA-256 toàn bộ để tạo hash 32 bytes.
    Hash này lưu trong Volume Header để kiểm tra khi chạy.
    
    Returns:
        bytes: 32 bytes SHA-256 hash định danh máy tính
    """
    info_parts = []
    
    # Lấy MAC Address
    try:
        mac = uuid.getnode()
        info_parts.append(f"MAC:{mac}")
    except Exception:
        info_parts.append("MAC:unknown")
    
    # Lấy CPU Info
    try:
        if os.path.exists('/proc/cpuinfo'):
            with open('/proc/cpuinfo', 'r') as f:
                for line in f:
                    if 'model name' in line:
                        info_parts.append(f"CPU:{line.strip()}")
                        break
        else:
            info_parts.append(f"CPU:{platform.processor()}")
    except Exception:
        info_parts.append(f"CPU:{platform.processor()}")
    
    # Lấy Motherboard Serial (Linux)
    try:
        result = subprocess.run(
            ['cat', '/sys/class/dmi/id/board_serial'],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            info_parts.append(f"MB:{result.stdout.strip()}")
    except Exception:
        pass
    
    # Lấy Machine ID (Linux - unique per installation)
    try:
        if os.path.exists('/etc/machine-id'):
            with open('/etc/machine-id', 'r') as f:
                machine_id = f.read().strip()
                info_parts.append(f"MID:{machine_id}")
    except Exception:
        pass
    
    # Ghép tất cả thông tin và băm SHA-256
    combined = '|'.join(info_parts)
    return hash_sha256(combined.encode('utf-8'))


def verify_pc_binding(stored_hash):
    """
    Kiểm tra máy tính hiện tại có khớp với hash đã lưu không.
    
    Args:
        stored_hash (bytes): Hash 32 bytes từ Volume Header
    Returns:
        bool: True nếu máy tính hiện tại khớp
    """
    current_hash = get_pc_binding_hash()
    return current_hash == stored_hash


# ============================================================
# HÀM KIỂM TRA FILE HASH (cho toàn vẹn dữ liệu)
# ============================================================

def compute_file_hash(file_path):
    """
    Tính SHA-256 hash của một file trên đĩa.
    Đọc theo từng chunk để hỗ trợ file lớn.
    
    Args:
        file_path (str): Đường dẫn file
    Returns:
        bytes: 32 bytes SHA-256 hash
    """
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            sha256.update(chunk)
    return sha256.digest()


def compute_data_hash(data):
    """
    Tính SHA-256 hash của dữ liệu trong bộ nhớ.
    
    Args:
        data (bytes): Dữ liệu cần băm
    Returns:
        bytes: 32 bytes SHA-256 hash
    """
    return hashlib.sha256(data).digest()

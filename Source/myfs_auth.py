# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Auth - Module xác thực và kiểm soát truy cập         ║
║  Mật khẩu volume, mật khẩu động, PC binding                ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys

from myfs_config import *
from myfs_structures import VolumeHeader, KeyHeader, DynamicKeyStore, EncryptedMetadataEntry
from myfs_crypto import (
    hash_password, derive_key, verify_pc_binding,
    generate_dynamic_code, verify_dynamic_code,
    encrypt_metadata_table, decrypt_metadata_table,
    generate_salt, generate_iv, generate_dynamic_key,
    get_pc_binding_hash
)


def read_volume_header(dri_path):
    """
    Đọc Volume Header từ file MyFS.DRI.
    
    Args:
        dri_path (str): Đường dẫn file MyFS.DRI
    Returns:
        VolumeHeader: Đối tượng Volume Header
    Raises:
        FileNotFoundError: Nếu file không tồn tại
        ValueError: Nếu magic number không hợp lệ
    """
    if not os.path.exists(dri_path):
        raise FileNotFoundError(ERR_VOLUME_NOT_FOUND)
    
    with open(dri_path, 'rb') as f:
        data = f.read(VolumeHeader.SIZE)
    
    header = VolumeHeader.unpack(data)
    if not header.validate_magic():
        raise ValueError(ERR_MAGIC_INVALID)
    
    return header


def write_volume_header(dri_path, header):
    """
    Ghi Volume Header vào file MyFS.DRI (ghi đè phần header).
    
    Args:
        dri_path (str): Đường dẫn file MyFS.DRI
        header (VolumeHeader): Đối tượng Volume Header
    """
    with open(dri_path, 'r+b') as f:
        f.seek(DRI_VOLUME_HEADER_OFFSET)
        f.write(header.pack())


def read_key_header(key_path):
    """
    Đọc Key Header từ file Meta.KEY.
    
    Args:
        key_path (str): Đường dẫn file Meta.KEY
    Returns:
        KeyHeader: Đối tượng Key Header
    """
    if not os.path.exists(key_path):
        raise FileNotFoundError(ERR_KEY_NOT_FOUND)
    
    with open(key_path, 'rb') as f:
        data = f.read(KeyHeader.SIZE)
    
    header = KeyHeader.unpack(data)
    if not header.validate_magic():
        raise ValueError("File Meta.KEY không hợp lệ!")
    
    return header


def read_dynamic_key(key_path):
    """
    Đọc Dynamic Key từ cuối file Meta.KEY.
    Dynamic Key nằm sau Encrypted Metadata Table.
    
    Args:
        key_path (str): Đường dẫn file Meta.KEY
    Returns:
        bytes: Dynamic key 32 bytes
    """
    if not os.path.exists(key_path):
        raise FileNotFoundError(ERR_KEY_NOT_FOUND)
    
    with open(key_path, 'rb') as f:
        # Dynamic Key nằm ở cuối file
        f.seek(-DynamicKeyStore.SIZE, 2)  # Seek từ cuối file
        data = f.read(DynamicKeyStore.SIZE)
    
    store = DynamicKeyStore.unpack(data)
    return store.dynamic_key


# ============================================================
# XÁC THỰC MẬT KHẨU VOLUME (B2)
# ============================================================

def verify_volume_password(dri_path, key_path, password):
    """
    Kiểm tra mật khẩu truy cập volume MyFS.
    
    Quy trình:
    1. Đọc Global_Salt từ Key Header
    2. Tính PBKDF2(password, salt)
    3. So sánh với Password_Hash trong Volume Header
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        password (str): Mật khẩu người dùng nhập
    Returns:
        bool: True nếu mật khẩu đúng
    """
    header = read_volume_header(dri_path)
    key_header = read_key_header(key_path)
    
    # Tính hash mật khẩu với Global_Salt
    computed_hash = hash_password(password, key_header.global_salt)
    
    return computed_hash == header.password_hash


def set_volume_password(dri_path, key_path, new_password):
    """
    Thiết lập mật khẩu cho volume (lần đầu hoặc đặt lại).
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        new_password (str): Mật khẩu mới
    """
    key_header = read_key_header(key_path)
    header = read_volume_header(dri_path)
    
    # Tính hash mật khẩu mới
    header.password_hash = hash_password(new_password, key_header.global_salt)
    
    # Ghi lại Volume Header
    write_volume_header(dri_path, header)


def change_volume_password(dri_path, key_path, old_password, new_password):
    """
    Đổi mật khẩu volume MyFS.
    
    Quy trình:
    1. Xác thực mật khẩu cũ
    2. Giải mã metadata table bằng khóa cũ
    3. Tính khóa mới từ mật khẩu mới
    4. Mã hóa lại metadata table bằng khóa mới
    5. Cập nhật Password_Hash trong Volume Header
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        old_password (str): Mật khẩu cũ
        new_password (str): Mật khẩu mới
    Returns:
        bool: True nếu đổi thành công
    Raises:
        ValueError: Nếu mật khẩu cũ không đúng
    """
    # Kiểm tra mật khẩu cũ
    if not verify_volume_password(dri_path, key_path, old_password):
        raise ValueError(ERR_WRONG_PASSWORD)
    
    key_header = read_key_header(key_path)
    
    # Đọc và giải mã metadata table bằng khóa cũ
    old_key = derive_key(old_password, key_header.global_salt)
    
    with open(key_path, 'rb') as f:
        f.seek(KeyHeader.SIZE)
        # Đọc toàn bộ encrypted metadata (kích thước = file_size - header - dynamic_key)
        file_size = os.path.getsize(key_path)
        enc_meta_size = file_size - KeyHeader.SIZE - DynamicKeyStore.SIZE
        encrypted_meta = f.read(enc_meta_size)
    
    # Giải mã metadata table
    decrypted_meta = decrypt_metadata_table(encrypted_meta, old_key, key_header.master_iv)
    
    # Tạo Master_IV mới
    new_master_iv = generate_iv()
    
    # Tính khóa mới
    new_key = derive_key(new_password, key_header.global_salt)
    
    # Mã hóa lại metadata table
    new_encrypted_meta = encrypt_metadata_table(decrypted_meta, new_key, new_master_iv)
    
    # Cập nhật Key Header với Master_IV mới
    key_header.master_iv = new_master_iv
    
    # Đọc dynamic key
    dynamic_key = read_dynamic_key(key_path)
    
    # Ghi lại toàn bộ Meta.KEY
    with open(key_path, 'wb') as f:
        f.write(key_header.pack())
        f.write(new_encrypted_meta)
        f.write(DynamicKeyStore(dynamic_key).pack())
    
    # Cập nhật Password_Hash trong Volume Header
    header = read_volume_header(dri_path)
    header.password_hash = hash_password(new_password, key_header.global_salt)
    write_volume_header(dri_path, header)
    
    return True


# ============================================================
# XÁC THỰC MẬT KHẨU ĐỘNG (B8)
# ============================================================

def check_dynamic_password(key_path):
    """
    Kiểm tra mật khẩu động khi khởi chạy.
    
    Quy trình:
    1. Đọc Dynamic Key từ Meta.KEY
    2. Tính mã động = SHA-256(dynamic_key + YYYYMMDD)[:6]
    3. Yêu cầu người dùng nhập mã
    4. So sánh
    
    Args:
        key_path (str): Đường dẫn Meta.KEY
    Returns:
        bool: True nếu người dùng nhập đúng mã động
    """
    dynamic_key = read_dynamic_key(key_path)
    expected_code = generate_dynamic_code(dynamic_key)
    
    print(f"\n🔐 Nhập mã động hôm nay (6 ký tự): ", end='')
    user_input = input().strip()
    
    if verify_dynamic_code(dynamic_key, user_input):
        print("✅ Mã động chính xác!")
        return True
    else:
        print(f"❌ Mã động không chính xác!")
        return False


def show_dynamic_code(key_path):
    """
    Hiển thị mã động hôm nay (dùng cho mục đích debug/hướng dẫn).
    
    Args:
        key_path (str): Đường dẫn Meta.KEY
    Returns:
        str: Mã động 6 ký tự
    """
    dynamic_key = read_dynamic_key(key_path)
    code = generate_dynamic_code(dynamic_key)
    return code


# ============================================================
# KIỂM TRA PC BINDING (B9)
# ============================================================

def check_pc_binding(dri_path):
    """
    Kiểm tra máy đang chạy có phải máy đã tạo MyFS.DRI không.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
    Returns:
        bool: True nếu máy hiện tại khớp
    """
    header = read_volume_header(dri_path)
    return verify_pc_binding(header.pc_binding_hash)


# ============================================================
# XÁC THỰC TOÀN DIỆN (khi mở volume)
# ============================================================

def full_authentication(dri_path, key_path, password, skip_dynamic=False):
    """
    Thực hiện xác thực toàn diện khi mở volume.
    
    Quy trình:
    1. Kiểm tra file tồn tại
    2. Kiểm tra PC Binding (B9)
    3. Kiểm tra mật khẩu volume (B2)
    4. Kiểm tra mật khẩu động (B8)
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        password (str): Mật khẩu volume
        skip_dynamic (bool): Bỏ qua kiểm tra mật khẩu động (cho test)
    Returns:
        tuple: (success: bool, message: str)
    """
    # Bước 1: Kiểm tra file tồn tại
    if not os.path.exists(dri_path):
        return False, ERR_VOLUME_NOT_FOUND
    
    if not os.path.exists(key_path):
        return False, ERR_KEY_NOT_FOUND
    
    # Bước 2: Kiểm tra PC Binding
    if not check_pc_binding(dri_path):
        return False, ERR_PC_BINDING
    
    # Bước 3: Kiểm tra mật khẩu volume
    if not verify_volume_password(dri_path, key_path, password):
        return False, ERR_WRONG_PASSWORD
    
    # Bước 4: Kiểm tra mật khẩu động (có thể bỏ qua)
    if not skip_dynamic:
        dynamic_key = read_dynamic_key(key_path)
        expected_code = generate_dynamic_code(dynamic_key)
        
        print(f"\n🔐 Nhập mã động hôm nay (6 ký tự): ", end='')
        user_input = input().strip()
        
        if not verify_dynamic_code(dynamic_key, user_input):
            return False, ERR_WRONG_DYNAMIC
    
    return True, "Xác thực thành công!"

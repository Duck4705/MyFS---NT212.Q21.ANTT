# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Anti-Tamper - Tự bảo vệ và tự khôi phục chương trình ║
║  Kiểm tra tính toàn vẹn file thực thi (B10)                ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
import shutil
import hashlib
import json

from myfs_config import INTEGRITY_HASH_FILE, BACKUP_DIR, ERR_TAMPERED


def get_program_files():
    """
    Lấy danh sách tất cả file Python của chương trình.
    Dùng để tính hash tổng thể kiểm tra toàn vẹn.
    
    Returns:
        list: Danh sách đường dẫn tuyệt đối của các file .py
    """
    # Thư mục chứa chương trình
    program_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Danh sách các file chương trình cần kiểm tra
    program_files = [
        'myfs_config.py',
        'myfs_structures.py',
        'myfs_crypto.py',
        'myfs_fat.py',
        'myfs_operations.py',
        'myfs_auth.py',
        'myfs_antitamper.py',
        'myfs_cli.py',
        'build.py',
    ]
    
    result = []
    for fname in program_files:
        fpath = os.path.join(program_dir, fname)
        if os.path.exists(fpath):
            result.append(fpath)
    
    return result


def compute_program_hash():
    """
    Tính SHA-256 hash tổng hợp của toàn bộ file chương trình.
    
    Quy trình:
    1. Liệt kê tất cả file .py của chương trình
    2. Sắp xếp theo tên (đảm bảo thứ tự nhất quán)
    3. Nối nội dung tất cả file
    4. Tính SHA-256 của tổng thể
    
    Returns:
        str: Hash hex string (64 ký tự)
    """
    files = get_program_files()
    files.sort()  # Sắp xếp để đảm bảo thứ tự nhất quán
    
    sha256 = hashlib.sha256()
    for fpath in files:
        with open(fpath, 'rb') as f:
            sha256.update(f.read())
    
    return sha256.hexdigest()


def save_integrity_hash():
    """
    Lưu hash chuẩn của chương trình vào file cấu hình.
    Gọi sau khi build hoặc khi cần cập nhật hash.
    
    File cấu hình: myfs_integrity.hash (JSON format)
    """
    program_hash = compute_program_hash()
    files = get_program_files()
    
    # Tính hash từng file riêng lẻ (để debug)
    file_hashes = {}
    for fpath in sorted(files):
        with open(fpath, 'rb') as f:
            file_hashes[os.path.basename(fpath)] = hashlib.sha256(f.read()).hexdigest()
    
    integrity_data = {
        'program_hash': program_hash,
        'file_hashes': file_hashes,
        'file_count': len(files),
    }
    
    with open(INTEGRITY_HASH_FILE, 'w') as f:
        json.dump(integrity_data, f, indent=2)
    
    print(f"✅ Đã lưu hash toàn vẹn: {program_hash[:16]}...")
    return program_hash


def verify_integrity():
    """
    Kiểm tra tính toàn vẹn của chương trình khi khởi chạy.
    
    Quy trình:
    1. Đọc hash chuẩn từ file cấu hình
    2. Tính lại hash hiện tại
    3. So sánh: nếu khác nhau → chương trình bị sửa đổi
    
    Returns:
        tuple: (is_valid: bool, message: str)
    """
    # Kiểm tra file hash tồn tại
    if not os.path.exists(INTEGRITY_HASH_FILE):
        return True, "Chưa có file hash kiểm tra (bỏ qua kiểm tra lần đầu)"
    
    # Đọc hash chuẩn
    try:
        with open(INTEGRITY_HASH_FILE, 'r') as f:
            integrity_data = json.load(f)
        stored_hash = integrity_data['program_hash']
    except Exception as e:
        return False, f"Không thể đọc file hash: {e}"
    
    # Tính hash hiện tại
    current_hash = compute_program_hash()
    
    if current_hash == stored_hash:
        return True, "Chương trình toàn vẹn ✅"
    else:
        # Tìm file bị thay đổi
        changed_files = []
        if 'file_hashes' in integrity_data:
            files = get_program_files()
            for fpath in files:
                fname = os.path.basename(fpath)
                if fname in integrity_data['file_hashes']:
                    with open(fpath, 'rb') as f:
                        current = hashlib.sha256(f.read()).hexdigest()
                    if current != integrity_data['file_hashes'][fname]:
                        changed_files.append(fname)
        
        msg = f"{ERR_TAMPERED}\n"
        if changed_files:
            msg += f"  Các file bị thay đổi: {', '.join(changed_files)}"
        
        return False, msg


def create_backup():
    """
    Tạo bản backup sạch của toàn bộ chương trình.
    Backup được lưu trong thư mục myfs_backup/.
    
    Returns:
        str: Đường dẫn thư mục backup
    """
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
    
    files = get_program_files()
    
    for fpath in files:
        fname = os.path.basename(fpath)
        backup_path = os.path.join(BACKUP_DIR, fname)
        shutil.copy2(fpath, backup_path)
    
    print(f"✅ Đã tạo backup tại: {BACKUP_DIR}")
    print(f"   Số file backup: {len(files)}")
    
    return BACKUP_DIR


def restore_from_backup():
    """
    Khôi phục chương trình từ bản backup sạch.
    
    Quy trình:
    1. Kiểm tra backup tồn tại
    2. Copy đè các file từ backup
    3. Cập nhật lại hash
    
    Returns:
        bool: True nếu khôi phục thành công
    """
    if not os.path.exists(BACKUP_DIR):
        print("❌ Không tìm thấy thư mục backup!")
        return False
    
    program_dir = os.path.dirname(os.path.abspath(__file__))
    restored_count = 0
    
    for fname in os.listdir(BACKUP_DIR):
        if fname.endswith('.py'):
            backup_path = os.path.join(BACKUP_DIR, fname)
            target_path = os.path.join(program_dir, fname)
            shutil.copy2(backup_path, target_path)
            restored_count += 1
    
    print(f"✅ Đã khôi phục {restored_count} file từ backup")
    
    # Cập nhật hash sau khôi phục
    save_integrity_hash()
    
    return True


def anti_tamper_check():
    """
    Kiểm tra toàn diện anti-tamper khi khởi chạy.
    
    Nếu phát hiện bất thường:
    1. Thông báo lỗi
    2. Thử khôi phục từ backup
    3. Nếu không có backup → dừng chương trình
    
    Returns:
        bool: True nếu chương trình toàn vẹn hoặc đã khôi phục thành công
    """
    is_valid, message = verify_integrity()
    
    if is_valid:
        return True
    
    print(f"\n⚠️ {message}")
    print("\n🔄 Đang thử khôi phục từ backup...")
    
    if restore_from_backup():
        print("✅ Khôi phục thành công! Vui lòng chạy lại chương trình.")
        return False  # Yêu cầu chạy lại
    else:
        print("❌ Không thể khôi phục! Chương trình sẽ dừng.")
        return False

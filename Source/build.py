# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Build Script - Script build chính                     ║
║  Kiểm tra môi trường, tính hash, tạo backup                ║
║  và hướng dẫn tạo volume lần đầu                            ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys

# Đảm bảo chạy trong thư mục Source
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)

# Thêm thư mục Source vào path
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def check_environment():
    """
    Kiểm tra môi trường trước khi build.
    
    Kiểm tra:
    1. Python version >= 3.8
    2. Virtual environment đang active
    3. Thư viện bảo mật đã cài đặt
    4. Tất cả file chương trình tồn tại
    """
    print("🔍 Kiểm tra môi trường...")
    errors = []
    
    # Kiểm tra Python version
    if sys.version_info < (3, 8):
        errors.append(f"  ❌ Python >= 3.8 yêu cầu (hiện tại: {sys.version})")
    else:
        print(f"  ✅ Python: {sys.version.split()[0]}")
    
    # Kiểm tra venv
    venv_path = os.path.join(SCRIPT_DIR, '.venv')
    if os.path.exists(venv_path):
        print(f"  ✅ Virtual environment: {venv_path}")
    else:
        errors.append(f"  ❌ Virtual environment không tồn tại: {venv_path}")
        errors.append(f"     Chạy: bash setup_env.sh")
    
    # Kiểm tra thư viện
    try:
        import cryptography
        print(f"  ✅ cryptography: {cryptography.__version__}")
    except ImportError:
        errors.append("  ❌ Thư viện cryptography chưa được cài đặt")
    
    try:
        import Crypto
        print(f"  ✅ pycryptodome: OK")
    except ImportError:
        errors.append("  ❌ Thư viện pycryptodome chưa được cài đặt")
    
    # Kiểm tra file chương trình
    required_files = [
        'myfs_config.py',
        'myfs_structures.py',
        'myfs_crypto.py',
        'myfs_fat.py',
        'myfs_operations.py',
        'myfs_auth.py',
        'myfs_antitamper.py',
        'myfs_cli.py',
    ]
    
    missing = []
    for fname in required_files:
        fpath = os.path.join(SCRIPT_DIR, fname)
        if os.path.exists(fpath):
            size = os.path.getsize(fpath)
            print(f"  ✅ {fname}: {size:,} bytes")
        else:
            missing.append(fname)
            errors.append(f"  ❌ File thiếu: {fname}")
    
    if errors:
        print("\n⚠️ CÁC LỖI CẦN SỬA:")
        for e in errors:
            print(e)
        return False
    
    print("\n✅ Môi trường OK!")
    return True


def build():
    """
    Thực hiện build chương trình.
    
    Quy trình:
    1. Kiểm tra môi trường
    2. Import và kiểm tra tất cả module
    3. Tính hash chương trình
    4. Tạo backup sạch
    5. Lưu hash vào file cấu hình
    """
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║                  BUILD MyFS v1.0                             ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Bước 1: Kiểm tra môi trường
    print("═══ BƯỚC 1: KIỂM TRA MÔI TRƯỜNG ═══")
    if not check_environment():
        print("\n❌ Build thất bại! Vui lòng sửa các lỗi trên.")
        sys.exit(1)
    
    # Bước 2: Import và kiểm tra module
    print("\n═══ BƯỚC 2: KIỂM TRA MODULE ═══")
    try:
        print("  Đang import myfs_config...")
        import myfs_config
        print("  Đang import myfs_structures...")
        import myfs_structures
        print("  Đang import myfs_crypto...")
        import myfs_crypto
        print("  Đang import myfs_fat...")
        import myfs_fat
        print("  Đang import myfs_operations...")
        import myfs_operations
        print("  Đang import myfs_auth...")
        import myfs_auth
        print("  Đang import myfs_antitamper...")
        import myfs_antitamper
        print("  Đang import myfs_cli...")
        import myfs_cli
        print("  ✅ Tất cả module import thành công!")
    except Exception as e:
        print(f"\n❌ Lỗi import module: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Bước 3: Kiểm tra nhanh các cấu trúc dữ liệu
    print("\n═══ BƯỚC 3: KIỂM TRA CẤU TRÚC DỮ LIỆU ═══")
    print(f"  VolumeHeader SIZE:            {myfs_structures.VolumeHeader.SIZE} bytes")
    print(f"  PlainMetadataEntry SIZE:      {myfs_structures.PlainMetadataEntry.SIZE} bytes")
    print(f"  EncryptedMetadataEntry SIZE:  {myfs_structures.EncryptedMetadataEntry.SIZE} bytes")
    print(f"  KeyHeader SIZE:               {myfs_structures.KeyHeader.SIZE} bytes")
    print(f"  DynamicKeyStore SIZE:         {myfs_structures.DynamicKeyStore.SIZE} bytes")
    print(f"  BLOCK_SIZE:                   {myfs_config.BLOCK_SIZE} bytes")
    print(f"  DEFAULT_TOTAL_BLOCKS:         {myfs_config.DEFAULT_TOTAL_BLOCKS:,}")
    print(f"  Data Area Offset (default):   {myfs_config.get_data_area_offset(myfs_config.DEFAULT_TOTAL_BLOCKS):,} bytes")
    
    # Bước 4: Kiểm tra nhanh mã hóa
    print("\n═══ BƯỚC 4: KIỂM TRA MÃ HÓA ═══")
    try:
        # Test AES-256-CBC encrypt/decrypt
        test_data = b"Hello MyFS! Day la du lieu test."
        test_key = myfs_crypto.derive_key("test_password", b"0123456789abcdef")
        test_iv = myfs_crypto.generate_iv()
        
        encrypted = myfs_crypto.encrypt_aes256_cbc(test_data, test_key, test_iv)
        decrypted = myfs_crypto.decrypt_aes256_cbc(encrypted, test_key, test_iv, len(test_data))
        
        assert decrypted == test_data, "Giải mã không khớp với dữ liệu gốc!"
        print(f"  ✅ AES-256-CBC: Mã hóa/Giải mã OK")
        print(f"     Plaintext:  {len(test_data)} bytes")
        print(f"     Ciphertext: {len(encrypted)} bytes (khác nhau mỗi lần do random padding)")
        
        # Test mã hóa lần 2 → bản mã khác
        encrypted2 = myfs_crypto.encrypt_aes256_cbc(test_data, test_key, test_iv)
        assert encrypted != encrypted2, "Hai lần mã hóa cho cùng kết quả (lỗi!)"
        print(f"  ✅ Random Padding: Bản mã khác nhau mỗi lần mã hóa")
        
        # Test PBKDF2
        hash1 = myfs_crypto.hash_password("test123", b"0123456789abcdef")
        hash2 = myfs_crypto.hash_password("test123", b"0123456789abcdef")
        assert hash1 == hash2, "PBKDF2 không nhất quán!"
        print(f"  ✅ PBKDF2-HMAC-SHA256: OK")
        
        # Test Dynamic Password
        dyn_key = myfs_crypto.generate_dynamic_key()
        dyn_code = myfs_crypto.generate_dynamic_code(dyn_key)
        assert len(dyn_code) == 6, "Mã động không đúng 6 ký tự!"
        assert myfs_crypto.verify_dynamic_code(dyn_key, dyn_code), "Xác thực mã động thất bại!"
        print(f"  ✅ Dynamic Password: {dyn_code} (OK)")
        
        # Test PC Binding
        pc_hash = myfs_crypto.get_pc_binding_hash()
        assert len(pc_hash) == 32, "PC Binding Hash không đúng 32 bytes!"
        print(f"  ✅ PC Binding Hash: {pc_hash.hex()[:16]}...")
        
    except Exception as e:
        print(f"\n❌ Lỗi kiểm tra mã hóa: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Bước 5: Tạo backup
    print("\n═══ BƯỚC 5: TẠO BACKUP ═══")
    myfs_antitamper.create_backup()
    
    # Bước 6: Lưu hash toàn vẹn
    print("\n═══ BƯỚC 6: LƯU HASH TOÀN VẸN ═══")
    program_hash = myfs_antitamper.save_integrity_hash()
    
    # Bước 7: Kiểm tra toàn vẹn ngay lập tức
    print("\n═══ BƯỚC 7: KIỂM TRA TOÀN VẸN ═══")
    is_valid, msg = myfs_antitamper.verify_integrity()
    print(f"  {msg}")
    
    # Hoàn tất
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║                  ✅ BUILD THÀNH CÔNG!                        ║
║                                                              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  Program Hash: {program_hash[:40]}...    ║
║                                                              ║
║  Để chạy chương trình:                                       ║
║    cd Source                                                 ║
║    source .venv/bin/activate                                 ║
║    python myfs_cli.py                                        ║
║                                                              ║
║  Lưu ý:                                                     ║
║  - Đảm bảo removable disk đã mount tại                      ║
║    /media/removable_disk trước khi chạy                      ║
║  - Lệnh mount:                                              ║
║    sudo mount /dev/sdb1 /media/removable_disk                ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)


if __name__ == '__main__':
    build()

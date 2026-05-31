# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Operations - Các thao tác chính trên hệ thống file   ║
║  Tạo volume, Import, Export, Delete, Recover, List files    ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import math
import stat

from myfs_config import *
from myfs_structures import (
    VolumeHeader, PlainMetadataEntry, EncryptedMetadataEntry,
    KeyHeader, DynamicKeyStore
)
from myfs_crypto import (
    generate_salt, generate_iv, generate_dynamic_key,
    hash_password, derive_key, get_pc_binding_hash,
    encrypt_aes256_cbc, decrypt_aes256_cbc,
    encrypt_metadata_table, decrypt_metadata_table,
    compute_file_hash, compute_data_hash
)
from myfs_fat import FATManager


# ============================================================
# B1: TẠO / ĐỊNH DẠNG VOLUME MỚI
# ============================================================

def create_volume(dri_path, key_path, password, total_size_mb=500):
    """
    Tạo và định dạng volume MyFS mới.
    
    Tạo 2 file:
    - MyFS.DRI: Volume Header + Plain Metadata + FAT + Data Area
    - Meta.KEY: Key Header + Encrypted Metadata + Dynamic Key
    
    Args:
        dri_path (str): Đường dẫn lưu file MyFS.DRI
        key_path (str): Đường dẫn lưu file Meta.KEY
        password (str): Mật khẩu truy cập volume
        total_size_mb (int): Dung lượng Data Area (MB), mặc định 500MB
    Returns:
        dict: Thông tin volume đã tạo
    """
    print(f"\n📦 Đang tạo volume MyFS...")
    print(f"   DRI: {dri_path}")
    print(f"   KEY: {key_path}")
    print(f"   Dung lượng: {total_size_mb} MB")
    
    # Tính toán số block
    total_blocks = (total_size_mb * 1024 * 1024) // BLOCK_SIZE
    
    # ── Bước 1: Tạo Meta.KEY ──────────────────────────────
    print("   [1/5] Tạo Meta.KEY...")
    
    # Sinh Salt và IV ngẫu nhiên
    global_salt = generate_salt()
    master_iv = generate_iv()
    dynamic_key = generate_dynamic_key()
    
    # Tạo Key Header
    key_header = KeyHeader(
        magic=MAGIC_KEY,
        global_salt=global_salt,
        master_iv=master_iv
    )
    
    # Tạo Encrypted Metadata Table rỗng (100 entries × 833 bytes)
    empty_meta_table = b'\x00' * (EncryptedMetadataEntry.SIZE * MAX_FILES)
    
    # Mã hóa metadata table bằng khóa dẫn xuất từ mật khẩu
    meta_key = derive_key(password, global_salt)
    encrypted_meta = encrypt_metadata_table(empty_meta_table, meta_key, master_iv)
    
    # Tạo Dynamic Key Store
    dyn_store = DynamicKeyStore(dynamic_key)
    
    # Ghi file Meta.KEY
    # Đảm bảo thư mục tồn tại
    key_dir = os.path.dirname(key_path)
    if key_dir and not os.path.exists(key_dir):
        os.makedirs(key_dir, exist_ok=True)
    
    with open(key_path, 'wb') as f:
        f.write(key_header.pack())          # Key Header (36 bytes)
        f.write(encrypted_meta)             # Encrypted Metadata Table
        f.write(dyn_store.pack())           # Dynamic Key (32 bytes)
    
    # ── Bước 2: Tạo Volume Header ─────────────────────────
    print("   [2/5] Tạo Volume Header...")
    
    # Tính hash mật khẩu
    pw_hash = hash_password(password, global_salt)
    
    # Tính PC Binding Hash
    pc_hash = get_pc_binding_hash()
    
    # Tạo Volume Header
    vol_header = VolumeHeader(
        magic=MAGIC_DRI,
        block_size=BLOCK_SIZE,
        total_blocks=total_blocks,
        pc_binding_hash=pc_hash,
        password_hash=pw_hash
    )
    
    # ── Bước 3: Tạo Plain Metadata Table ──────────────────
    print("   [3/5] Tạo Plain Metadata Table...")
    
    # 100 entries rỗng
    empty_plain_meta = b'\x00' * PLAIN_META_TABLE_SIZE
    
    # ── Bước 4: Tạo bảng FAT ─────────────────────────────
    print("   [4/5] Tạo bảng FAT...")
    
    fat = FATManager(total_blocks)
    fat_data = fat.pack()
    
    # ── Bước 5: Tạo Data Area và ghi file MyFS.DRI ───────
    print("   [5/5] Tạo Data Area và ghi file MyFS.DRI...")
    
    # Đảm bảo thư mục tồn tại
    dri_dir = os.path.dirname(dri_path)
    if dri_dir and not os.path.exists(dri_dir):
        os.makedirs(dri_dir, exist_ok=True)
    
    with open(dri_path, 'wb') as f:
        # Ghi Volume Header
        f.write(vol_header.pack())
        
        # Ghi Plain Metadata Table
        f.write(empty_plain_meta)
        
        # Ghi bảng FAT
        f.write(fat_data)
        
        # Ghi Data Area (zero-filled, từng block một)
        # Dùng chunk lớn để ghi nhanh hơn
        chunk_size = BLOCK_SIZE * 256  # Ghi 256 blocks (1MB) mỗi lần
        remaining = total_blocks * BLOCK_SIZE
        zero_chunk = b'\x00' * chunk_size
        
        while remaining > 0:
            write_size = min(chunk_size, remaining)
            if write_size == chunk_size:
                f.write(zero_chunk)
            else:
                f.write(b'\x00' * write_size)
            remaining -= write_size
    
    # Thông tin kết quả
    from myfs_crypto import generate_dynamic_code
    dyn_code = generate_dynamic_code(dynamic_key)
    
    info = {
        'dri_path': dri_path,
        'key_path': key_path,
        'total_blocks': total_blocks,
        'block_size': BLOCK_SIZE,
        'total_size_mb': total_size_mb,
        'dynamic_code_today': dyn_code,
        'dri_file_size': os.path.getsize(dri_path),
        'key_file_size': os.path.getsize(key_path),
    }
    
    print(f"\n✅ Tạo volume thành công!")
    print(f"   📁 MyFS.DRI: {info['dri_file_size']:,} bytes")
    print(f"   🔑 Meta.KEY: {info['key_file_size']:,} bytes")
    print(f"   📊 Tổng blocks: {total_blocks:,}")
    print(f"   🔐 Mã động hôm nay: {dyn_code}")
    
    return info


# ============================================================
# HÀM HỖ TRỢ: ĐỌC/GHI METADATA
# ============================================================

def _read_encrypted_metadata(key_path, password):
    """
    Đọc và giải mã bảng Encrypted Metadata từ Meta.KEY.
    
    Args:
        key_path (str): Đường dẫn Meta.KEY
        password (str): Mật khẩu volume
    Returns:
        list: Danh sách 100 EncryptedMetadataEntry
    """
    key_header = KeyHeader.unpack(open(key_path, 'rb').read(KeyHeader.SIZE))
    meta_key = derive_key(password, key_header.global_salt)
    
    with open(key_path, 'rb') as f:
        f.seek(KeyHeader.SIZE)
        file_size = os.path.getsize(key_path)
        enc_meta_size = file_size - KeyHeader.SIZE - DynamicKeyStore.SIZE
        encrypted_meta = f.read(enc_meta_size)
    
    # Giải mã metadata table
    decrypted = decrypt_metadata_table(encrypted_meta, meta_key, key_header.master_iv)
    
    # Parse từng entry
    entries = []
    for i in range(MAX_FILES):
        offset = i * EncryptedMetadataEntry.SIZE
        if offset + EncryptedMetadataEntry.SIZE <= len(decrypted):
            entry = EncryptedMetadataEntry.unpack(decrypted[offset:offset + EncryptedMetadataEntry.SIZE])
            entries.append(entry)
        else:
            entries.append(EncryptedMetadataEntry())
    
    return entries


def _write_encrypted_metadata(key_path, password, entries):
    """
    Mã hóa và ghi bảng Encrypted Metadata vào Meta.KEY.
    
    Args:
        key_path (str): Đường dẫn Meta.KEY
        password (str): Mật khẩu volume
        entries (list): Danh sách 100 EncryptedMetadataEntry
    """
    key_header = KeyHeader.unpack(open(key_path, 'rb').read(KeyHeader.SIZE))
    meta_key = derive_key(password, key_header.global_salt)
    
    # Đóng gói tất cả entries
    meta_bytes = b''
    for entry in entries:
        meta_bytes += entry.pack()
    
    # Mã hóa metadata table
    encrypted = encrypt_metadata_table(meta_bytes, meta_key, key_header.master_iv)
    
    # Đọc dynamic key
    with open(key_path, 'rb') as f:
        f.seek(-DynamicKeyStore.SIZE, 2)
        dyn_data = f.read(DynamicKeyStore.SIZE)
    
    # Ghi lại toàn bộ Meta.KEY
    with open(key_path, 'wb') as f:
        f.write(key_header.pack())
        f.write(encrypted)
        f.write(dyn_data)


def _read_plain_metadata(dri_path):
    """
    Đọc bảng Plain Metadata từ MyFS.DRI.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
    Returns:
        list: Danh sách 100 PlainMetadataEntry
    """
    entries = []
    with open(dri_path, 'rb') as f:
        f.seek(DRI_PLAIN_META_OFFSET)
        for i in range(MAX_FILES):
            data = f.read(PlainMetadataEntry.SIZE)
            entries.append(PlainMetadataEntry.unpack(data))
    return entries


def _write_plain_metadata_entry(dri_path, index, entry):
    """
    Ghi một Plain Metadata Entry tại vị trí index.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        index (int): Chỉ số entry (0-99)
        entry (PlainMetadataEntry): Entry cần ghi
    """
    offset = DRI_PLAIN_META_OFFSET + index * PlainMetadataEntry.SIZE
    with open(dri_path, 'r+b') as f:
        f.seek(offset)
        f.write(entry.pack())


def _read_fat(dri_path):
    """
    Đọc bảng FAT từ MyFS.DRI.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
    Returns:
        FATManager: Đối tượng quản lý FAT
    """
    header = VolumeHeader.unpack(open(dri_path, 'rb').read(VolumeHeader.SIZE))
    fat_size = header.total_blocks * 4
    
    with open(dri_path, 'rb') as f:
        f.seek(DRI_FAT_OFFSET)
        fat_data = f.read(fat_size)
    
    return FATManager.unpack(fat_data, header.total_blocks)


def _write_fat(dri_path, fat):
    """
    Ghi bảng FAT vào MyFS.DRI.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        fat (FATManager): Đối tượng FAT
    """
    with open(dri_path, 'r+b') as f:
        f.seek(DRI_FAT_OFFSET)
        f.write(fat.pack())


def _get_data_offset(dri_path):
    """
    Tính offset bắt đầu Data Area.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
    Returns:
        int: Offset (bytes) của Data Area
    """
    header = VolumeHeader.unpack(open(dri_path, 'rb').read(VolumeHeader.SIZE))
    return get_data_area_offset(header.total_blocks)


def _get_file_attributes(file_path):
    """
    Lấy thuộc tính file từ hệ thống (Linux).
    Trả về dạng uint32 chứa các bit thuộc tính.
    
    Args:
        file_path (str): Đường dẫn file
    Returns:
        int: Thuộc tính file (permission bits)
    """
    try:
        st = os.stat(file_path)
        return st.st_mode & 0xFFFFFFFF
    except Exception:
        return 0


# ============================================================
# B3: LIỆT KÊ DANH SÁCH TẬP TIN
# ============================================================

def list_files(dri_path, key_path, password):
    """
    Liệt kê tất cả tập tin trong MyFS volume.
    
    Hiển thị file từ cả 2 nguồn:
    - File ≤ 100MB: từ Encrypted Metadata (Meta.KEY)
    - File > 100MB: từ Plain Metadata (MyFS.DRI)
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        password (str): Mật khẩu volume
    Returns:
        list: Danh sách dict chứa thông tin file
    """
    files = []
    
    # Đọc file quan trọng (≤ 100MB) từ Meta.KEY
    enc_entries = _read_encrypted_metadata(key_path, password)
    for i, entry in enumerate(enc_entries):
        if entry.is_active() or entry.is_deleted():
            files.append({
                'index': i,
                'name': entry.get_file_name_str(),
                'original_path': entry.get_original_path_str(),
                'size': entry.file_size,
                'start_block': entry.start_block,
                'status': 'ACTIVE' if entry.is_active() else 'DELETED',
                'type': 'encrypted',  # File quan trọng, metadata mã hóa
                'attributes': entry.file_attributes,
            })
    
    # Đọc file không quan trọng (> 100MB) từ MyFS.DRI
    plain_entries = _read_plain_metadata(dri_path)
    for i, entry in enumerate(plain_entries):
        if entry.is_active() or entry.is_deleted():
            files.append({
                'index': i,
                'name': entry.get_file_name_str(),
                'original_path': entry.get_original_path_str(),
                'size': entry.file_size,
                'start_block': entry.start_block,
                'status': 'ACTIVE' if entry.is_active() else 'DELETED',
                'type': 'plain',  # File lớn, metadata plaintext
                'attributes': entry.file_attributes,
            })
    
    return files


def display_file_list(files):
    """
    Hiển thị danh sách file dạng bảng đẹp.
    
    Args:
        files (list): Danh sách file từ list_files()
    """
    if not files:
        print("\n📂 Volume trống - chưa có tập tin nào.")
        return
    
    # Lọc chỉ file ACTIVE
    active = [f for f in files if f['status'] == 'ACTIVE']
    deleted = [f for f in files if f['status'] == 'DELETED']
    
    print(f"\n{'═'*80}")
    print(f"  📂 DANH SÁCH TẬP TIN TRONG MyFS ({len(active)} file hoạt động, {len(deleted)} file đã xóa)")
    print(f"{'═'*80}")
    print(f"  {'STT':<5} {'Tên file':<30} {'Kích thước':>12} {'Loại':<12} {'Trạng thái':<10}")
    print(f"  {'─'*5} {'─'*30} {'─'*12} {'─'*12} {'─'*10}")
    
    for idx, f in enumerate(files, 1):
        size_str = _format_size(f['size'])
        type_str = "🔒 Mã hóa" if f['type'] == 'encrypted' else "📄 Thường"
        status_str = "✅ Active" if f['status'] == 'ACTIVE' else "🗑️ Đã xóa"
        
        print(f"  {idx:<5} {f['name']:<30} {size_str:>12} {type_str:<12} {status_str:<10}")
    
    print(f"{'═'*80}")


def _format_size(size_bytes):
    """Định dạng kích thước file cho dễ đọc."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024*1024):.1f} MB"
    else:
        return f"{size_bytes / (1024*1024*1024):.2f} GB"


# ============================================================
# B6: IMPORT - Chép file vào MyFS
# ============================================================

def import_file(dri_path, key_path, volume_password, source_path, file_password=None):
    """
    Import (chép) một tập tin từ bên ngoài vào MyFS.
    
    Quy trình:
    1. Kiểm tra file nguồn tồn tại và hợp lệ
    2. Xác định loại file (≤ 100MB → mã hóa, > 100MB → plaintext)
    3. Tính số block cần thiết
    4. Cấp phát block trong FAT
    5. Ghi dữ liệu vào Data Area
    6. Cập nhật Metadata
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        volume_password (str): Mật khẩu volume
        source_path (str): Đường dẫn file nguồn trên máy tính
        file_password (str): Mật khẩu file (chỉ cho file ≤ 100MB)
    Returns:
        dict: Thông tin file đã import
    """
    # Kiểm tra file nguồn
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {source_path}")
    
    source_path = os.path.abspath(source_path)
    file_size = os.path.getsize(source_path)
    file_name = os.path.basename(source_path)
    original_dir = os.path.dirname(source_path)
    
    # Kiểm tra giới hạn kích thước
    if file_size > MAX_FILE_SIZE:
        raise ValueError(ERR_FILE_TOO_LARGE)
    
    # Kiểm tra file đã tồn tại trong volume chưa
    existing_files = list_files(dri_path, key_path, volume_password)
    for f in existing_files:
        if f['name'] == file_name and f['status'] == 'ACTIVE':
            raise ValueError(f"{ERR_FILE_EXISTS}: {file_name}")
    
    # Kiểm tra giới hạn số file
    active_count = sum(1 for f in existing_files if f['status'] == 'ACTIVE')
    if active_count >= MAX_FILES:
        raise ValueError(ERR_MAX_FILES)
    
    print(f"\n📥 Đang import: {file_name} ({_format_size(file_size)})")
    
    # Xác định loại file
    is_important = file_size <= IMPORTANT_FILE_THRESHOLD
    
    if is_important and not file_password:
        raise ValueError("File ≤ 100MB (quan trọng) yêu cầu phải đặt mật khẩu!")
    
    # Đọc nội dung file nguồn
    with open(source_path, 'rb') as f:
        file_data = f.read()
    
    # Tính hash file gốc (kiểm tra toàn vẹn)
    file_hash = compute_data_hash(file_data)
    
    # Lấy thuộc tính file
    file_attrs = _get_file_attributes(source_path)
    
    # ── Xử lý mã hóa cho file quan trọng ─────────────────
    if is_important:
        print("   🔒 Mã hóa nội dung file...")
        
        # Sinh IV riêng cho file
        encryption_iv = generate_iv()
        
        # Dẫn xuất khóa từ mật khẩu file
        key_header = KeyHeader.unpack(open(key_path, 'rb').read(KeyHeader.SIZE))
        file_key = derive_key(file_password, key_header.global_salt)
        
        # Mã hóa dữ liệu với random padding
        encrypted_data = encrypt_aes256_cbc(file_data, file_key, encryption_iv)
        data_to_write = encrypted_data
    else:
        print("   📄 Lưu dữ liệu dạng plaintext (file > 100MB)")
        data_to_write = file_data
        encryption_iv = b'\x00' * 16
    
    # ── Cấp phát block trong FAT ──────────────────────────
    num_blocks = math.ceil(len(data_to_write) / BLOCK_SIZE)
    if num_blocks == 0:
        num_blocks = 1  # File rỗng vẫn cần ít nhất 1 block
    
    print(f"   📊 Cần {num_blocks} blocks ({_format_size(num_blocks * BLOCK_SIZE)})")
    
    fat = _read_fat(dri_path)
    start_block = fat.allocate_blocks(num_blocks)
    
    # ── Ghi dữ liệu vào Data Area ────────────────────────
    print("   💾 Ghi dữ liệu vào Data Area...")
    data_offset = _get_data_offset(dri_path)
    block_chain = fat.get_block_chain(start_block)
    
    with open(dri_path, 'r+b') as f:
        for i, block_id in enumerate(block_chain):
            # Tính vị trí block trong file
            block_offset = data_offset + block_id * BLOCK_SIZE
            
            # Lấy đoạn dữ liệu tương ứng
            data_start = i * BLOCK_SIZE
            data_end = min(data_start + BLOCK_SIZE, len(data_to_write))
            chunk = data_to_write[data_start:data_end]
            
            # Padding block cuối nếu cần
            if len(chunk) < BLOCK_SIZE:
                chunk = chunk + b'\x00' * (BLOCK_SIZE - len(chunk))
            
            f.seek(block_offset)
            f.write(chunk)
    
    # Ghi FAT cập nhật
    _write_fat(dri_path, fat)
    
    # ── Cập nhật Metadata ─────────────────────────────────
    if is_important:
        # Lưu metadata vào Meta.KEY (mã hóa)
        print("   🔑 Cập nhật metadata trong Meta.KEY...")
        enc_entries = _read_encrypted_metadata(key_path, volume_password)
        
        # Tìm entry trống
        entry_index = -1
        for i, e in enumerate(enc_entries):
            if e.is_empty():
                entry_index = i
                break
        
        if entry_index == -1:
            raise ValueError(ERR_MAX_FILES)
        
        # Tạo entry mới
        enc_entries[entry_index] = EncryptedMetadataEntry(
            file_name=file_name.encode('utf-8'),
            original_path=original_dir.encode('utf-8'),
            file_attributes=file_attrs,
            file_size=file_size,
            start_block=start_block,
            encryption_iv=encryption_iv,
            file_hash=file_hash,
            status_flag=STATUS_ACTIVE
        )
        
        # Ghi lại metadata
        _write_encrypted_metadata(key_path, volume_password, enc_entries)
    else:
        # Lưu metadata vào MyFS.DRI (plaintext)
        print("   📝 Cập nhật metadata trong MyFS.DRI...")
        plain_entries = _read_plain_metadata(dri_path)
        
        # Tìm entry trống
        entry_index = -1
        for i, e in enumerate(plain_entries):
            if e.is_empty():
                entry_index = i
                break
        
        if entry_index == -1:
            raise ValueError(ERR_MAX_FILES)
        
        # Tạo entry mới
        plain_entries[entry_index] = PlainMetadataEntry(
            file_name=file_name.encode('utf-8'),
            original_path=original_dir.encode('utf-8'),
            file_attributes=file_attrs,
            file_size=file_size,
            start_block=start_block,
            status_flag=STATUS_ACTIVE
        )
        
        # Ghi entry
        _write_plain_metadata_entry(dri_path, entry_index, plain_entries[entry_index])
    
    print(f"\n✅ Import thành công: {file_name}")
    
    return {
        'name': file_name,
        'size': file_size,
        'start_block': start_block,
        'num_blocks': num_blocks,
        'encrypted': is_important,
        'hash': file_hash.hex(),
    }


# ============================================================
# B6: EXPORT - Xuất file từ MyFS
# ============================================================

def export_file(dri_path, key_path, volume_password, filename, file_password=None, dest_path=None):
    """
    Export (xuất) một tập tin từ MyFS ra bên ngoài.
    
    Quy trình:
    1. Tìm metadata của file
    2. Đọc chuỗi block từ FAT
    3. Đọc dữ liệu từ Data Area
    4. Giải mã (nếu file quan trọng)
    5. Kiểm tra toàn vẹn (hash)
    6. Ghi file ra đĩa
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        volume_password (str): Mật khẩu volume
        filename (str): Tên file cần xuất
        file_password (str): Mật khẩu file (cho file mã hóa)
        dest_path (str): Đường dẫn đích (None = về thư mục gốc)
    Returns:
        str: Đường dẫn file đã xuất
    """
    print(f"\n📤 Đang export: {filename}")
    
    # Tìm file trong metadata
    file_info = None
    entry = None
    
    # Tìm trong Encrypted Metadata (file quan trọng ≤ 100MB)
    enc_entries = _read_encrypted_metadata(key_path, volume_password)
    for i, e in enumerate(enc_entries):
        if e.is_active() and e.get_file_name_str() == filename:
            file_info = {
                'type': 'encrypted',
                'index': i,
                'size': e.file_size,
                'start_block': e.start_block,
                'encryption_iv': e.encryption_iv,
                'file_hash': e.file_hash,
                'original_path': e.get_original_path_str(),
            }
            entry = e
            break
    
    # Tìm trong Plain Metadata (file lớn > 100MB)
    if file_info is None:
        plain_entries = _read_plain_metadata(dri_path)
        for i, e in enumerate(plain_entries):
            if e.is_active() and e.get_file_name_str() == filename:
                file_info = {
                    'type': 'plain',
                    'index': i,
                    'size': e.file_size,
                    'start_block': e.start_block,
                    'original_path': e.get_original_path_str(),
                }
                entry = e
                break
    
    if file_info is None:
        raise ValueError(f"{ERR_FILE_NOT_FOUND}: {filename}")
    
    # Kiểm tra mật khẩu file (nếu mã hóa)
    if file_info['type'] == 'encrypted' and not file_password:
        raise ValueError("File này được mã hóa, cần nhập mật khẩu file!")
    
    # Đọc chuỗi block từ FAT
    fat = _read_fat(dri_path)
    block_chain = fat.get_block_chain(file_info['start_block'])
    
    print(f"   📊 Đọc {len(block_chain)} blocks...")
    
    # Đọc dữ liệu từ Data Area
    data_offset = _get_data_offset(dri_path)
    raw_data = b''
    
    with open(dri_path, 'rb') as f:
        for block_id in block_chain:
            block_offset = data_offset + block_id * BLOCK_SIZE
            f.seek(block_offset)
            raw_data += f.read(BLOCK_SIZE)
    
    # Giải mã hoặc cắt dữ liệu
    if file_info['type'] == 'encrypted':
        print("   🔓 Đang giải mã...")
        
        key_header = KeyHeader.unpack(open(key_path, 'rb').read(KeyHeader.SIZE))
        file_key = derive_key(file_password, key_header.global_salt)
        
        # Cắt bỏ phần padding cuối block (zero bytes)
        # Dữ liệu mã hóa nằm trong raw_data, cần xác định kích thước thực
        # AES-256-CBC ciphertext luôn chia hết cho 16 bytes
        # Ta cần tìm kích thước ciphertext thực tế
        # Vì có random padding + PKCS7, ciphertext > original_size
        # Ta giải mã toàn bộ rồi dùng original_size để cắt
        
        # Loại bỏ trailing zeros (phần padding block cuối)
        # Ciphertext thực tế nằm trong raw_data, không bao gồm zero padding
        # Tìm kích thước ciphertext thực bằng cách bỏ trailing zeros
        # Nhưng ciphertext có thể chứa 0x00 hợp lệ, nên dùng cách khác:
        # Ciphertext = ceil(original_size + random_pad + 4 + PKCS7) → chia hết cho 16
        # Ta thử giải mã từ kích thước lớn nhất trước
        
        # Cắt raw_data về bội số gần nhất của AES_BLOCK_SIZE mà nhỏ hơn len(raw_data)
        # và lớn hơn file_info['size']
        actual_cipher_len = len(raw_data)
        # Loại bỏ trailing zero blocks
        while actual_cipher_len > AES_BLOCK_SIZE and raw_data[actual_cipher_len - AES_BLOCK_SIZE:actual_cipher_len] == b'\x00' * AES_BLOCK_SIZE:
            actual_cipher_len -= AES_BLOCK_SIZE
        
        ciphertext = raw_data[:actual_cipher_len]
        
        try:
            file_data = decrypt_aes256_cbc(
                ciphertext, file_key, file_info['encryption_iv'], file_info['size']
            )
        except Exception as e:
            raise ValueError(f"Giải mã thất bại (mật khẩu sai?): {e}")
        
        # Kiểm tra toàn vẹn
        computed_hash = compute_data_hash(file_data)
        if computed_hash != file_info['file_hash']:
            raise ValueError("⚠️ Cảnh báo: Hash không khớp! File có thể đã bị thay đổi hoặc mật khẩu sai.")
        
        print("   ✅ Kiểm tra toàn vẹn: OK")
    else:
        # File plaintext: cắt đúng kích thước
        file_data = raw_data[:file_info['size']]
    
    # Xác định đường dẫn xuất
    if dest_path:
        output_path = dest_path
    elif file_info['original_path']:
        # Trả về đúng vị trí gốc
        output_path = os.path.join(file_info['original_path'], filename)
    else:
        output_path = os.path.join(os.getcwd(), filename)
    
    # Đảm bảo thư mục đích tồn tại
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    # Ghi file ra đĩa
    with open(output_path, 'wb') as f:
        f.write(file_data)
    
    print(f"\n✅ Export thành công: {output_path}")
    print(f"   📏 Kích thước: {_format_size(len(file_data))}")
    
    return output_path


# ============================================================
# B4: ĐẶT / ĐỔI MẬT KHẨU FILE
# ============================================================

def set_file_password(dri_path, key_path, volume_password, filename, old_password, new_password):
    """
    Đặt hoặc đổi mật khẩu cho một tập tin trong MyFS.
    
    Quy trình:
    1. Giải mã file bằng mật khẩu cũ
    2. Sinh IV mới
    3. Mã hóa lại bằng mật khẩu mới (với IV mới)
    4. Ghi đè dữ liệu và cập nhật metadata
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        volume_password (str): Mật khẩu volume
        filename (str): Tên file
        old_password (str): Mật khẩu cũ
        new_password (str): Mật khẩu mới
    """
    print(f"\n🔑 Đổi mật khẩu file: {filename}")
    
    # Tìm file trong Encrypted Metadata
    enc_entries = _read_encrypted_metadata(key_path, volume_password)
    entry_index = -1
    entry = None
    
    for i, e in enumerate(enc_entries):
        if e.is_active() and e.get_file_name_str() == filename:
            entry_index = i
            entry = e
            break
    
    if entry_index == -1:
        raise ValueError(f"Không tìm thấy file mã hóa: {filename}")
    
    # Đọc dữ liệu từ Data Area
    fat = _read_fat(dri_path)
    block_chain = fat.get_block_chain(entry.start_block)
    data_offset = _get_data_offset(dri_path)
    
    raw_data = b''
    with open(dri_path, 'rb') as f:
        for block_id in block_chain:
            f.seek(data_offset + block_id * BLOCK_SIZE)
            raw_data += f.read(BLOCK_SIZE)
    
    # Giải mã bằng mật khẩu cũ
    key_header = KeyHeader.unpack(open(key_path, 'rb').read(KeyHeader.SIZE))
    old_key = derive_key(old_password, key_header.global_salt)
    
    # Loại bỏ trailing zero blocks
    actual_cipher_len = len(raw_data)
    while actual_cipher_len > AES_BLOCK_SIZE and raw_data[actual_cipher_len - AES_BLOCK_SIZE:actual_cipher_len] == b'\x00' * AES_BLOCK_SIZE:
        actual_cipher_len -= AES_BLOCK_SIZE
    ciphertext = raw_data[:actual_cipher_len]
    
    try:
        plaintext = decrypt_aes256_cbc(ciphertext, old_key, entry.encryption_iv, entry.file_size)
    except Exception:
        raise ValueError("Mật khẩu cũ không chính xác!")
    
    # Mã hóa lại bằng mật khẩu mới (IV mới)
    new_iv = generate_iv()
    new_key = derive_key(new_password, key_header.global_salt)
    new_ciphertext = encrypt_aes256_cbc(plaintext, new_key, new_iv)
    
    # Kiểm tra có cần thêm block không
    new_num_blocks = math.ceil(len(new_ciphertext) / BLOCK_SIZE)
    old_num_blocks = len(block_chain)
    
    if new_num_blocks > old_num_blocks:
        # Cần cấp phát thêm block
        fat.free_blocks(entry.start_block)
        new_start = fat.allocate_blocks(new_num_blocks)
        block_chain = fat.get_block_chain(new_start)
    elif new_num_blocks < old_num_blocks:
        # Giải phóng block thừa
        fat.free_blocks(entry.start_block)
        new_start = fat.allocate_blocks(new_num_blocks)
        block_chain = fat.get_block_chain(new_start)
    else:
        new_start = entry.start_block
    
    # Ghi dữ liệu mới
    with open(dri_path, 'r+b') as f:
        for i, block_id in enumerate(block_chain):
            data_start = i * BLOCK_SIZE
            data_end = min(data_start + BLOCK_SIZE, len(new_ciphertext))
            chunk = new_ciphertext[data_start:data_end]
            if len(chunk) < BLOCK_SIZE:
                chunk = chunk + b'\x00' * (BLOCK_SIZE - len(chunk))
            f.seek(data_offset + block_id * BLOCK_SIZE)
            f.write(chunk)
    
    # Cập nhật FAT
    _write_fat(dri_path, fat)
    
    # Cập nhật metadata
    enc_entries[entry_index].encryption_iv = new_iv
    enc_entries[entry_index].start_block = new_start
    _write_encrypted_metadata(key_path, volume_password, enc_entries)
    
    print(f"✅ Đã đổi mật khẩu file: {filename}")


# ============================================================
# B7: XÓA TẬP TIN
# ============================================================

def delete_file(dri_path, key_path, volume_password, filename, permanent=False):
    """
    Xóa một tập tin trong MyFS.
    
    - Xóa thường (soft-delete): Chỉ đổi StatusFlag = DELETED
    - Xóa vĩnh viễn (wipe): Ghi đè 0x00 lên data blocks rồi giải phóng FAT
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        volume_password (str): Mật khẩu volume
        filename (str): Tên file cần xóa
        permanent (bool): True = xóa vĩnh viễn (wipe)
    """
    action = "XÓA VĨNH VIỄN" if permanent else "Xóa thường"
    print(f"\n🗑️ {action}: {filename}")
    
    # Tìm file trong cả 2 metadata
    found_in = None
    entry_index = -1
    entry = None
    
    # Tìm trong Encrypted Metadata
    enc_entries = _read_encrypted_metadata(key_path, volume_password)
    for i, e in enumerate(enc_entries):
        if e.is_active() and e.get_file_name_str() == filename:
            found_in = 'encrypted'
            entry_index = i
            entry = e
            break
    
    # Tìm trong Plain Metadata
    if found_in is None:
        plain_entries = _read_plain_metadata(dri_path)
        for i, e in enumerate(plain_entries):
            if e.is_active() and e.get_file_name_str() == filename:
                found_in = 'plain'
                entry_index = i
                entry = e
                break
    
    if found_in is None:
        raise ValueError(f"{ERR_FILE_NOT_FOUND}: {filename}")
    
    if permanent:
        # ── XÓA VĨNH VIỄN (Wipe) ────────────────────────
        print("   ⚠️ Đang ghi đè dữ liệu bằng 0x00...")
        
        fat = _read_fat(dri_path)
        block_chain = fat.get_block_chain(entry.start_block)
        data_offset = _get_data_offset(dri_path)
        
        # Ghi đè toàn bộ data blocks bằng 0x00
        zero_block = b'\x00' * BLOCK_SIZE
        with open(dri_path, 'r+b') as f:
            for block_id in block_chain:
                f.seek(data_offset + block_id * BLOCK_SIZE)
                f.write(zero_block)
        
        # Giải phóng FAT
        fat.free_blocks(entry.start_block)
        _write_fat(dri_path, fat)
        
        # Cập nhật metadata: đánh dấu WIPED
        if found_in == 'encrypted':
            enc_entries[entry_index].status_flag = STATUS_WIPED
            _write_encrypted_metadata(key_path, volume_password, enc_entries)
        else:
            plain_entries[entry_index].status_flag = STATUS_WIPED
            _write_plain_metadata_entry(dri_path, entry_index, plain_entries[entry_index])
        
        print(f"✅ Đã xóa vĩnh viễn: {filename} (không thể phục hồi)")
    else:
        # ── XÓA THƯỜNG (Soft-delete) ─────────────────────
        # Chỉ cập nhật cờ StatusFlag, giữ nguyên data blocks
        if found_in == 'encrypted':
            enc_entries[entry_index].status_flag = STATUS_DELETED
            _write_encrypted_metadata(key_path, volume_password, enc_entries)
        else:
            plain_entries[entry_index].status_flag = STATUS_DELETED
            _write_plain_metadata_entry(dri_path, entry_index, plain_entries[entry_index])
        
        print(f"✅ Đã xóa thường: {filename} (có thể phục hồi)")


# ============================================================
# A3/B7: PHỤC HỒI TẬP TIN ĐÃ XÓA
# ============================================================

def recover_file(dri_path, key_path, volume_password, filename):
    """
    Phục hồi tập tin đã bị xóa thường (soft-delete).
    Chỉ cần lật cờ StatusFlag từ DELETED → ACTIVE.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        volume_password (str): Mật khẩu volume
        filename (str): Tên file cần phục hồi
    Returns:
        bool: True nếu phục hồi thành công
    """
    print(f"\n♻️ Phục hồi file: {filename}")
    
    # Tìm trong Encrypted Metadata
    enc_entries = _read_encrypted_metadata(key_path, volume_password)
    for i, e in enumerate(enc_entries):
        if e.is_deleted() and e.get_file_name_str() == filename:
            enc_entries[i].status_flag = STATUS_ACTIVE
            _write_encrypted_metadata(key_path, volume_password, enc_entries)
            print(f"✅ Phục hồi thành công: {filename}")
            return True
    
    # Tìm trong Plain Metadata
    plain_entries = _read_plain_metadata(dri_path)
    for i, e in enumerate(plain_entries):
        if e.is_deleted() and e.get_file_name_str() == filename:
            plain_entries[i].status_flag = STATUS_ACTIVE
            _write_plain_metadata_entry(dri_path, i, plain_entries[i])
            print(f"✅ Phục hồi thành công: {filename}")
            return True
    
    # Kiểm tra file đã bị wipe chưa
    for e in enc_entries:
        if e.status_flag == STATUS_WIPED and e.get_file_name_str() == filename:
            print(f"❌ File '{filename}' đã bị xóa vĩnh viễn, không thể phục hồi!")
            return False
    
    for e in plain_entries:
        if e.status_flag == STATUS_WIPED and e.get_file_name_str() == filename:
            print(f"❌ File '{filename}' đã bị xóa vĩnh viễn, không thể phục hồi!")
            return False
    
    print(f"❌ Không tìm thấy file đã xóa: {filename}")
    return False

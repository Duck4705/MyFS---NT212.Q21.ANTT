# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS Structures - Cấu trúc dữ liệu nhị phân              ║
║  Định nghĩa các class đóng gói/tháo gói dữ liệu           ║
║  cho Volume Header, Metadata Entry, Key Header              ║
╚══════════════════════════════════════════════════════════════╝
"""

import struct
from myfs_config import *


class VolumeHeader:
    """
    Cấu trúc Volume Header (Superblock) trong MyFS.DRI
    Tổng kích thước: 76 bytes
    
    Chứa thông tin cấu hình volume và hash để ràng buộc thiết bị,
    xác thực hệ thống.
    
    Layout:
        - Magic_DRI      (4B):  Chuỗi nhận diện "MYFS"
        - Block_Size     (4B):  Kích thước 1 block (mặc định 4096)
        - Total_Blocks   (4B):  Tổng số blocks trong Data Area
        - PC_Binding_Hash(32B): SHA-256 định danh phần cứng máy tính
        - Password_Hash  (32B): SHA-256(mật_khẩu + Global_Salt)
    """
    
    # Format struct: 4s = char[4], I = uint32, 32s = byte[32]
    FORMAT = '<4sII32s32s'
    SIZE = struct.calcsize(FORMAT)  # = 76 bytes
    
    def __init__(self, magic=MAGIC_DRI, block_size=BLOCK_SIZE,
                 total_blocks=DEFAULT_TOTAL_BLOCKS,
                 pc_binding_hash=b'\x00'*32,
                 password_hash=b'\x00'*32):
        self.magic = magic                    # Chuỗi nhận diện định dạng
        self.block_size = block_size          # Kích thước block
        self.total_blocks = total_blocks      # Tổng số blocks
        self.pc_binding_hash = pc_binding_hash  # Hash định danh máy tính
        self.password_hash = password_hash    # Hash mật khẩu volume
    
    def pack(self):
        """Đóng gói thành bytes để ghi vào file."""
        return struct.pack(
            self.FORMAT,
            self.magic,
            self.block_size,
            self.total_blocks,
            self.pc_binding_hash,
            self.password_hash
        )
    
    @classmethod
    def unpack(cls, data):
        """Tháo gói từ bytes đọc từ file → đối tượng VolumeHeader."""
        if len(data) < cls.SIZE:
            raise ValueError(f"Dữ liệu không đủ: cần {cls.SIZE} bytes, nhận {len(data)} bytes")
        
        magic, block_size, total_blocks, pc_hash, pw_hash = struct.unpack(cls.FORMAT, data[:cls.SIZE])
        return cls(
            magic=magic,
            block_size=block_size,
            total_blocks=total_blocks,
            pc_binding_hash=pc_hash,
            password_hash=pw_hash
        )
    
    def validate_magic(self):
        """Kiểm tra magic number có hợp lệ không."""
        return self.magic == MAGIC_DRI


class PlainMetadataEntry:
    """
    Cấu trúc Metadata Entry cho file > 100MB (lưu plaintext trong MyFS.DRI)
    Tổng kích thước: 785 bytes
    
    Layout:
        - File_Name       (256B): Tên file
        - Original_Path   (512B): Đường dẫn gốc trên máy tính
        - File_Attributes (4B):   Thuộc tính file (đọc/ghi, ẩn, hệ thống...)
        - File_Size       (8B):   Kích thước thực tế
        - Start_Block     (4B):   Block bắt đầu trong Data Area
        - Status_Flag     (1B):   Trạng thái: ACTIVE/DELETED/WIPED
    """
    
    # Format: 256s = char[256], 512s = char[512], I = uint32, Q = uint64, B = uint8
    FORMAT = '<256s512sIQIB'
    SIZE = struct.calcsize(FORMAT)  # = 785 bytes
    
    def __init__(self, file_name=b'', original_path=b'',
                 file_attributes=0, file_size=0,
                 start_block=0, status_flag=0):
        self.file_name = file_name            # Tên file (bytes, null-padded)
        self.original_path = original_path    # Đường dẫn gốc
        self.file_attributes = file_attributes  # Thuộc tính file
        self.file_size = file_size            # Kích thước thực tế
        self.start_block = start_block        # Chỉ số block đầu tiên
        self.status_flag = status_flag        # Cờ trạng thái
    
    def pack(self):
        """Đóng gói thành bytes."""
        # Đảm bảo các chuỗi có đúng kích thước
        fname = self.file_name.ljust(SIZE_FILENAME, b'\x00')[:SIZE_FILENAME]
        opath = self.original_path.ljust(SIZE_ORIGINAL_PATH, b'\x00')[:SIZE_ORIGINAL_PATH]
        
        return struct.pack(
            self.FORMAT,
            fname,
            opath,
            self.file_attributes,
            self.file_size,
            self.start_block,
            self.status_flag
        )
    
    @classmethod
    def unpack(cls, data):
        """Tháo gói từ bytes → đối tượng PlainMetadataEntry."""
        if len(data) < cls.SIZE:
            raise ValueError(f"Dữ liệu không đủ: cần {cls.SIZE} bytes, nhận {len(data)} bytes")
        
        fname, opath, attrs, fsize, start, status = struct.unpack(cls.FORMAT, data[:cls.SIZE])
        return cls(
            file_name=fname,
            original_path=opath,
            file_attributes=attrs,
            file_size=fsize,
            start_block=start,
            status_flag=status
        )
    
    def get_file_name_str(self):
        """Trả về tên file dạng chuỗi (loại bỏ null bytes)."""
        return self.file_name.rstrip(b'\x00').decode('utf-8', errors='replace')
    
    def get_original_path_str(self):
        """Trả về đường dẫn gốc dạng chuỗi."""
        return self.original_path.rstrip(b'\x00').decode('utf-8', errors='replace')
    
    def is_empty(self):
        """Kiểm tra entry có rỗng (chưa sử dụng) không."""
        return self.status_flag == 0
    
    def is_active(self):
        """Kiểm tra file có đang hoạt động không."""
        return self.status_flag == STATUS_ACTIVE
    
    def is_deleted(self):
        """Kiểm tra file đã bị xóa thường (có thể phục hồi)."""
        return self.status_flag == STATUS_DELETED


class EncryptedMetadataEntry:
    """
    Cấu trúc Metadata Entry cho file ≤ 100MB (mã hóa, lưu trong Meta.KEY)
    Tổng kích thước trước mã hóa: 833 bytes
    
    Layout:
        - File_Name       (256B): Tên file
        - Original_Path   (512B): Đường dẫn gốc
        - File_Attributes (4B):   Thuộc tính file
        - File_Size       (8B):   Kích thước thực tế (dùng để loại bỏ padding)
        - Start_Block     (4B):   Block bắt đầu trong MyFS.DRI
        - Encryption_IV   (16B):  IV riêng của file (đảm bảo bản mã khác nhau)
        - File_Hash       (32B):  SHA-256 file gốc (kiểm tra toàn vẹn)
        - Status_Flag     (1B):   Trạng thái: ACTIVE/DELETED/WIPED
    """
    
    # Format: 256s, 512s, I, Q, I, 16s, 32s, B
    FORMAT = '<256s512sIQI16s32sB'
    SIZE = struct.calcsize(FORMAT)  # = 833 bytes
    
    def __init__(self, file_name=b'', original_path=b'',
                 file_attributes=0, file_size=0,
                 start_block=0, encryption_iv=b'\x00'*16,
                 file_hash=b'\x00'*32, status_flag=0):
        self.file_name = file_name            # Tên file
        self.original_path = original_path    # Đường dẫn gốc
        self.file_attributes = file_attributes  # Thuộc tính
        self.file_size = file_size            # Kích thước thực tế
        self.start_block = start_block        # Block bắt đầu
        self.encryption_iv = encryption_iv    # IV riêng của file
        self.file_hash = file_hash            # Hash SHA-256 file gốc
        self.status_flag = status_flag        # Cờ trạng thái
    
    def pack(self):
        """Đóng gói thành bytes."""
        fname = self.file_name.ljust(SIZE_FILENAME, b'\x00')[:SIZE_FILENAME]
        opath = self.original_path.ljust(SIZE_ORIGINAL_PATH, b'\x00')[:SIZE_ORIGINAL_PATH]
        
        return struct.pack(
            self.FORMAT,
            fname,
            opath,
            self.file_attributes,
            self.file_size,
            self.start_block,
            self.encryption_iv,
            self.file_hash,
            self.status_flag
        )
    
    @classmethod
    def unpack(cls, data):
        """Tháo gói từ bytes → đối tượng EncryptedMetadataEntry."""
        if len(data) < cls.SIZE:
            raise ValueError(f"Dữ liệu không đủ: cần {cls.SIZE} bytes, nhận {len(data)} bytes")
        
        fname, opath, attrs, fsize, start, enc_iv, fhash, status = struct.unpack(
            cls.FORMAT, data[:cls.SIZE]
        )
        return cls(
            file_name=fname,
            original_path=opath,
            file_attributes=attrs,
            file_size=fsize,
            start_block=start,
            encryption_iv=enc_iv,
            file_hash=fhash,
            status_flag=status
        )
    
    def get_file_name_str(self):
        """Trả về tên file dạng chuỗi."""
        return self.file_name.rstrip(b'\x00').decode('utf-8', errors='replace')
    
    def get_original_path_str(self):
        """Trả về đường dẫn gốc dạng chuỗi."""
        return self.original_path.rstrip(b'\x00').decode('utf-8', errors='replace')
    
    def is_empty(self):
        """Kiểm tra entry rỗng."""
        return self.status_flag == 0
    
    def is_active(self):
        """Kiểm tra file đang hoạt động."""
        return self.status_flag == STATUS_ACTIVE
    
    def is_deleted(self):
        """Kiểm tra file đã xóa thường."""
        return self.status_flag == STATUS_DELETED


class KeyHeader:
    """
    Cấu trúc Key Header trong Meta.KEY (Removable Disk)
    Tổng kích thước: 36 bytes
    
    Layout:
        - Magic_Key    (4B):  Chuỗi nhận diện "MKEY"
        - Global_Salt  (16B): Salt dùng để băm mật khẩu truy cập MyFS
        - Master_IV    (16B): IV dùng để giải mã bảng Encrypted Metadata
    """
    
    FORMAT = '<4s16s16s'
    SIZE = struct.calcsize(FORMAT)  # = 36 bytes
    
    def __init__(self, magic=MAGIC_KEY,
                 global_salt=b'\x00'*16,
                 master_iv=b'\x00'*16):
        self.magic = magic              # Chuỗi nhận diện
        self.global_salt = global_salt  # Salt toàn cục
        self.master_iv = master_iv      # IV giải mã metadata table
    
    def pack(self):
        """Đóng gói thành bytes."""
        return struct.pack(
            self.FORMAT,
            self.magic,
            self.global_salt,
            self.master_iv
        )
    
    @classmethod
    def unpack(cls, data):
        """Tháo gói từ bytes → đối tượng KeyHeader."""
        if len(data) < cls.SIZE:
            raise ValueError(f"Dữ liệu không đủ: cần {cls.SIZE} bytes, nhận {len(data)} bytes")
        
        magic, salt, iv = struct.unpack(cls.FORMAT, data[:cls.SIZE])
        return cls(magic=magic, global_salt=salt, master_iv=iv)
    
    def validate_magic(self):
        """Kiểm tra magic number có hợp lệ không."""
        return self.magic == MAGIC_KEY


class DynamicKeyStore:
    """
    Cấu trúc lưu trữ Dynamic Key trong Meta.KEY
    Dynamic Key dùng để tạo mật khẩu động theo ngày.
    
    Lưu ở cuối file Meta.KEY, sau Encrypted Metadata Table.
    Kích thước: 32 bytes (SHA-256 key)
    """
    
    FORMAT = '<32s'
    SIZE = struct.calcsize(FORMAT)  # = 32 bytes
    
    def __init__(self, dynamic_key=b'\x00'*32):
        self.dynamic_key = dynamic_key  # Khóa động 32 bytes
    
    def pack(self):
        """Đóng gói thành bytes."""
        return struct.pack(self.FORMAT, self.dynamic_key)
    
    @classmethod
    def unpack(cls, data):
        """Tháo gói từ bytes → đối tượng DynamicKeyStore."""
        if len(data) < cls.SIZE:
            raise ValueError(f"Dữ liệu không đủ: cần {cls.SIZE} bytes")
        dynamic_key, = struct.unpack(cls.FORMAT, data[:cls.SIZE])
        return cls(dynamic_key=dynamic_key)

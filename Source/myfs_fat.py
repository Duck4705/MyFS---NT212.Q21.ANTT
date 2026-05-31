# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS FAT - Quản lý bảng File Allocation Table              ║
║  Cấp phát, giải phóng, và duyệt chuỗi block                ║
╚══════════════════════════════════════════════════════════════╝
"""

import struct
from myfs_config import *


class FATManager:
    """
    Quản lý bảng FAT (File Allocation Table).
    
    Bảng FAT là mảng một chiều uint32, mỗi phần tử lưu ID block tiếp theo.
    Giúp hệ thống quản lý phân mảnh dữ liệu mà không cần nhúng
    thông tin liên kết vào từng Data Block.
    
    Quy ước trạng thái:
        FAT_FREE (0x00000000): Block trống
        FAT_EOF  (0xFFFFFFFF): Block cuối cùng của file
        FAT_BAD  (0xFFFFFFFE): Block hỏng
        Giá trị khác:          ID block tiếp theo
    """
    
    def __init__(self, total_blocks):
        """
        Khởi tạo bảng FAT với tất cả block trống.
        
        Args:
            total_blocks (int): Tổng số block trong Data Area
        """
        self.total_blocks = total_blocks
        # Khởi tạo mảng FAT: tất cả block đều FREE
        self.table = [FAT_FREE] * total_blocks
    
    def allocate_blocks(self, num_blocks):
        """
        Cấp phát một chuỗi block liên tiếp cho file mới.
        
        Quy trình:
        1. Quét bảng FAT tìm các vị trí FAT_FREE
        2. Nối chuỗi: FAT[block_i] = block_j (block tiếp theo)
        3. Block cuối: FAT[last] = FAT_EOF
        
        Args:
            num_blocks (int): Số lượng block cần cấp phát
        Returns:
            int: Chỉ số Start_Block (block đầu tiên)
        Raises:
            ValueError: Nếu không đủ block trống
        """
        # Tìm tất cả block trống
        free_blocks = []
        for i in range(self.total_blocks):
            if self.table[i] == FAT_FREE:
                free_blocks.append(i)
                if len(free_blocks) == num_blocks:
                    break
        
        # Kiểm tra đủ block không
        if len(free_blocks) < num_blocks:
            raise ValueError(
                f"{ERR_NO_SPACE}: Cần {num_blocks} blocks, chỉ còn {len(free_blocks)} blocks trống"
            )
        
        # Nối chuỗi liên kết: block[i] → block[i+1] → ... → EOF
        for i in range(len(free_blocks) - 1):
            self.table[free_blocks[i]] = free_blocks[i + 1]
        
        # Block cuối cùng: đánh dấu EOF
        self.table[free_blocks[-1]] = FAT_EOF
        
        # Trả về Start_Block
        return free_blocks[0]
    
    def free_blocks(self, start_block):
        """
        Giải phóng chuỗi block (đánh dấu FAT_FREE).
        Dùng khi xóa file thường hoặc sau khi wipe.
        
        Args:
            start_block (int): Block bắt đầu của chuỗi
        Returns:
            list: Danh sách các block đã giải phóng
        """
        freed = []
        current = start_block
        
        while True:
            if current >= self.total_blocks:
                break
            
            next_block = self.table[current]
            self.table[current] = FAT_FREE  # Giải phóng block
            freed.append(current)
            
            # Dừng nếu đây là block cuối cùng hoặc gặp lỗi
            if next_block == FAT_EOF or next_block == FAT_FREE or next_block == FAT_BAD:
                break
            
            current = next_block
        
        return freed
    
    def get_block_chain(self, start_block):
        """
        Trả về danh sách block IDs theo thứ tự chuỗi liên kết.
        Dùng khi đọc/xuất file: duyệt từ Start_Block đến FAT_EOF.
        
        Lưu ý: Block 0 là block hợp lệ, không nhầm lẫn với FAT_FREE.
        Ta kiểm tra giá trị FAT[current] (next block) thay vì so sánh
        current với FAT_FREE.
        
        Args:
            start_block (int): Block bắt đầu
        Returns:
            list: Danh sách block IDs [start, ..., end]
        """
        chain = []
        current = start_block
        
        # Giới hạn số vòng lặp để tránh vòng lặp vô hạn
        max_iter = self.total_blocks
        count = 0
        
        while True:
            if current >= self.total_blocks:
                break
            
            # Kiểm tra block hiện tại có đang được sử dụng không
            # (FAT[current] phải khác FAT_FREE, trừ khi đây là start_block
            #  và FAT[start] != FAT_FREE tức là đã được cấp phát)
            fat_value = self.table[current]
            
            # Nếu block này trống (FAT_FREE) và không phải block đầu tiên
            # thì dừng (chuỗi bị đứt)
            if fat_value == FAT_FREE and count > 0:
                break
            # Nếu block đầu tiên mà FAT_FREE → chuỗi rỗng
            if fat_value == FAT_FREE and count == 0:
                break
            
            chain.append(current)
            
            # Nếu là block cuối (EOF) hoặc block hỏng → dừng
            if fat_value == FAT_EOF or fat_value == FAT_BAD:
                break
            
            current = fat_value
            
            count += 1
            if count > max_iter:
                # Phát hiện vòng lặp trong FAT (lỗi hệ thống)
                raise RuntimeError("Phát hiện vòng lặp vô hạn trong bảng FAT!")
        
        return chain
    
    def get_free_count(self):
        """
        Đếm số block trống còn lại.
        
        Returns:
            int: Số lượng block trống
        """
        return sum(1 for x in self.table if x == FAT_FREE)
    
    def get_used_count(self):
        """
        Đếm số block đã sử dụng.
        
        Returns:
            int: Số lượng block đã dùng
        """
        return self.total_blocks - self.get_free_count()
    
    def pack(self):
        """
        Đóng gói bảng FAT thành bytes để ghi vào file.
        Mỗi entry là uint32 (4 bytes, little-endian).
        
        Returns:
            bytes: Bảng FAT dạng bytes
        """
        return struct.pack(f'<{self.total_blocks}I', *self.table)
    
    @classmethod
    def unpack(cls, data, total_blocks):
        """
        Tháo gói bảng FAT từ bytes.
        
        Args:
            data (bytes): Dữ liệu FAT từ file
            total_blocks (int): Tổng số block
        Returns:
            FATManager: Đối tượng FAT đã khôi phục
        """
        expected_size = total_blocks * 4
        if len(data) < expected_size:
            raise ValueError(
                f"Dữ liệu FAT không đủ: cần {expected_size} bytes, nhận {len(data)} bytes"
            )
        
        fat = cls(total_blocks)
        fat.table = list(struct.unpack(f'<{total_blocks}I', data[:expected_size]))
        return fat
    
    def display_info(self):
        """
        Hiển thị thông tin tổng quan bảng FAT.
        
        Returns:
            str: Chuỗi thông tin
        """
        free = self.get_free_count()
        used = self.get_used_count()
        total = self.total_blocks
        
        return (
            f"╔═══ THÔNG TIN BẢNG FAT ═══╗\n"
            f"║ Tổng blocks : {total:>10,} ║\n"
            f"║ Đã dùng     : {used:>10,} ║\n"
            f"║ Còn trống   : {free:>10,} ║\n"
            f"║ Dung lượng  : {(total * BLOCK_SIZE) / (1024*1024):>7.1f} MB ║\n"
            f"║ Đã dùng     : {(used * BLOCK_SIZE) / (1024*1024):>7.1f} MB ║\n"
            f"║ Còn trống   : {(free * BLOCK_SIZE) / (1024*1024):>7.1f} MB ║\n"
            f"╚═══════════════════════════╝"
        )

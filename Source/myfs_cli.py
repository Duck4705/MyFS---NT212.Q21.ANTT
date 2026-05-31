# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║  MyFS CLI - Giao diện dòng lệnh tương tác                  ║
║  Menu chính để quản lý hệ thống file MyFS                   ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
import getpass

from myfs_config import *
from myfs_operations import (
    create_volume, list_files, display_file_list,
    import_file, export_file, delete_file, recover_file,
    set_file_password, _format_size
)
from myfs_auth import (
    verify_volume_password, change_volume_password,
    check_pc_binding, show_dynamic_code,
    read_dynamic_key, full_authentication
)
from myfs_crypto import generate_dynamic_code, verify_dynamic_code
from myfs_antitamper import anti_tamper_check


def clear_screen():
    """Xóa màn hình terminal."""
    os.system('clear' if os.name != 'nt' else 'cls')


def print_banner():
    """Hiển thị banner chương trình."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║      ███╗   ███╗██╗   ██╗███████╗███████╗                    ║
║      ████╗ ████║╚██╗ ██╔╝██╔════╝██╔════╝                    ║
║      ██╔████╔██║ ╚████╔╝ █████╗  ███████╗                    ║
║      ██║╚██╔╝██║  ╚██╔╝  ██╔══╝  ╚════██║                    ║
║      ██║ ╚═╝ ██║   ██║   ██║     ███████║                    ║
║      ╚═╝     ╚═╝   ╚═╝   ╚═╝     ╚══════╝                    ║
║                                                              ║
║      Hệ Thống File Bảo Mật MyFS v1.0                        ║
║      Đồ án An Toàn Thông Tin & Phòng Hacker                 ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)


def print_main_menu():
    """Hiển thị menu chính."""
    print("""
╔══════════════════════════════════════╗
║        MENU CHÍNH                    ║
╠══════════════════════════════════════╣
║  1. Tạo / Định dạng Volume mới      ║
║  2. Mở Volume hiện có               ║
║  3. Thoát                           ║
╚══════════════════════════════════════╝
    """)


def print_volume_menu():
    """Hiển thị menu quản lý volume."""
    print("""
╔══════════════════════════════════════╗
║      QUẢN LÝ MyFS VOLUME            ║
╠══════════════════════════════════════╣
║  1.  Liệt kê danh sách tập tin      ║
║  2.  Import tập tin vào MyFS         ║
║  3.  Export tập tin từ MyFS          ║
║  4.  Đặt/Đổi mật khẩu tập tin       ║
║  5.  Xóa tập tin (thường)           ║
║  6.  Xóa tập tin (vĩnh viễn)        ║
║  7.  Phục hồi tập tin đã xóa        ║
║  8.  Đổi mật khẩu Volume            ║
║  9.  Xem mã động hôm nay            ║
║ 10.  Xem thông tin Volume            ║
║  0.  Đóng Volume & Quay lại         ║
╚══════════════════════════════════════╝
    """)


def get_input(prompt, required=True, password=False):
    """
    Nhận input từ người dùng.
    
    Args:
        prompt (str): Thông báo hiển thị
        required (bool): Bắt buộc nhập
        password (bool): Ẩn ký tự nhập (mật khẩu)
    Returns:
        str: Giá trị người dùng nhập
    """
    while True:
        if password:
            value = getpass.getpass(prompt)
        else:
            value = input(prompt).strip()
        
        if value or not required:
            return value
        print("⚠️ Không được để trống! Vui lòng nhập lại.")


def handle_create_volume():
    """Xử lý tạo volume mới (B1)."""
    print("\n📦 TẠO VOLUME MỚI")
    print("─" * 40)
    
    # Đường dẫn MyFS.DRI
    default_dri = os.path.abspath(DEFAULT_DRI_PATH)
    dri_input = input(f"  Đường dẫn MyFS.DRI [{default_dri}]: ").strip()
    dri_path = dri_input if dri_input else default_dri
    
    # Đường dẫn Meta.KEY
    default_key = DEFAULT_KEY_PATH
    key_input = input(f"  Đường dẫn Meta.KEY [{default_key}]: ").strip()
    key_path = key_input if key_input else default_key
    
    # Kiểm tra removable disk đã mount chưa
    key_dir = os.path.dirname(key_path)
    if not os.path.exists(key_dir):
        print(f"\n⚠️ Thư mục {key_dir} không tồn tại!")
        print("  Hãy đảm bảo removable disk đã được mount.")
        print("  Lệnh: sudo mount /dev/sdb1 /media/removable_disk")
        return
    
    # Dung lượng
    size_input = input("  Dung lượng Data Area (MB) [500]: ").strip()
    total_size_mb = int(size_input) if size_input else 500
    
    # Mật khẩu
    password = get_input("  Mật khẩu Volume: ", password=True)
    confirm = get_input("  Xác nhận mật khẩu: ", password=True)
    
    if password != confirm:
        print("❌ Mật khẩu không khớp!")
        return
    
    # Kiểm tra file đã tồn tại
    if os.path.exists(dri_path):
        confirm = input(f"  ⚠️ File {dri_path} đã tồn tại. Ghi đè? (y/N): ").strip().lower()
        if confirm != 'y':
            print("  Hủy tạo volume.")
            return
    
    try:
        info = create_volume(dri_path, key_path, password, total_size_mb)
        print(f"\n💡 Ghi nhớ mã động hôm nay: {info['dynamic_code_today']}")
        print("   (Mã động thay đổi mỗi ngày, cần nhập khi mở volume)")
    except Exception as e:
        print(f"\n❌ Lỗi tạo volume: {e}")


def handle_open_volume():
    """Xử lý mở volume hiện có."""
    print("\n📂 MỞ VOLUME HIỆN CÓ")
    print("─" * 40)
    
    # Đường dẫn
    default_dri = os.path.abspath(DEFAULT_DRI_PATH)
    dri_input = input(f"  Đường dẫn MyFS.DRI [{default_dri}]: ").strip()
    dri_path = dri_input if dri_input else default_dri
    
    default_key = DEFAULT_KEY_PATH
    key_input = input(f"  Đường dẫn Meta.KEY [{default_key}]: ").strip()
    key_path = key_input if key_input else default_key
    
    # Kiểm tra file tồn tại
    if not os.path.exists(dri_path):
        print(f"\n❌ {ERR_VOLUME_NOT_FOUND}: {dri_path}")
        return
    
    if not os.path.exists(key_path):
        print(f"\n❌ {ERR_KEY_NOT_FOUND}: {key_path}")
        return
    
    # Kiểm tra PC Binding (B9)
    print("\n🔍 Kiểm tra PC Binding...")
    if not check_pc_binding(dri_path):
        print(f"❌ {ERR_PC_BINDING}")
        print("   Volume này chỉ mở được trên máy đã tạo nó.")
        return
    print("   ✅ PC Binding: OK")
    
    # Nhập mật khẩu (B2)
    password = get_input("  Mật khẩu Volume: ", password=True)
    
    if not verify_volume_password(dri_path, key_path, password):
        print(f"\n❌ {ERR_WRONG_PASSWORD}")
        return
    print("   ✅ Mật khẩu Volume: OK")
    
    # Kiểm tra mật khẩu động (B8)
    print("\n🔐 Kiểm tra mật khẩu động...")
    dynamic_key = read_dynamic_key(key_path)
    expected = generate_dynamic_code(dynamic_key)
    
    dynamic_input = get_input(f"  Nhập mã động hôm nay (6 ký tự): ")
    if not verify_dynamic_code(dynamic_key, dynamic_input):
        print(f"❌ {ERR_WRONG_DYNAMIC}")
        print(f"   💡 Gợi ý: Mã động thay đổi mỗi ngày")
        return
    print("   ✅ Mã động: OK")
    
    print("\n✅ XÁC THỰC THÀNH CÔNG! Đang mở volume...")
    
    # Vòng lặp quản lý volume
    volume_loop(dri_path, key_path, password)


def volume_loop(dri_path, key_path, password):
    """
    Vòng lặp quản lý volume sau khi đã xác thực.
    
    Args:
        dri_path (str): Đường dẫn MyFS.DRI
        key_path (str): Đường dẫn Meta.KEY
        password (str): Mật khẩu volume (đã xác thực)
    """
    while True:
        print_volume_menu()
        choice = input("  Chọn chức năng (0-10): ").strip()
        
        try:
            if choice == '1':
                # B3: Liệt kê danh sách tập tin
                files = list_files(dri_path, key_path, password)
                display_file_list(files)
            
            elif choice == '2':
                # B6: Import tập tin
                source = get_input("  Đường dẫn file cần import: ")
                if not os.path.exists(source):
                    print(f"❌ Không tìm thấy file: {source}")
                    continue
                
                file_size = os.path.getsize(source)
                file_pw = None
                if file_size <= IMPORTANT_FILE_THRESHOLD:
                    print(f"  📌 File ≤ 100MB → sẽ được mã hóa")
                    file_pw = get_input("  Mật khẩu file: ", password=True)
                else:
                    print(f"  📌 File > 100MB → lưu plaintext")
                
                import_file(dri_path, key_path, password, source, file_pw)
            
            elif choice == '3':
                # B6: Export tập tin
                files = list_files(dri_path, key_path, password)
                active_files = [f for f in files if f['status'] == 'ACTIVE']
                
                if not active_files:
                    print("📂 Không có file nào để export.")
                    continue
                
                display_file_list(active_files)
                filename = get_input("  Tên file cần export: ")
                
                # Kiểm tra file có mã hóa không
                file_info = None
                for f in active_files:
                    if f['name'] == filename:
                        file_info = f
                        break
                
                if not file_info:
                    print(f"❌ Không tìm thấy: {filename}")
                    continue
                
                file_pw = None
                raw_export = False
                
                if file_info['type'] == 'encrypted':
                    raw_choice = input("  Xuất bản mã (Raw Ciphertext) không cần mật khẩu? (y/N): ").strip().lower()
                    if raw_choice == 'y':
                        raw_export = True
                        print("  📌 Sẽ xuất file dưới dạng mã hóa gốc.")
                    else:
                        file_pw = get_input("  Mật khẩu file: ", password=True)
                
                dest = input("  Đường dẫn đích (Enter = vị trí gốc): ").strip()
                dest = dest if dest else None
                
                export_file(dri_path, key_path, password, filename, file_pw, dest, raw_export=raw_export)
            
            elif choice == '4':
                # B4: Đặt/Đổi mật khẩu file
                filename = get_input("  Tên file: ")
                old_pw = get_input("  Mật khẩu cũ: ", password=True)
                new_pw = get_input("  Mật khẩu mới: ", password=True)
                confirm_pw = get_input("  Xác nhận mật khẩu mới: ", password=True)
                
                if new_pw != confirm_pw:
                    print("❌ Mật khẩu mới không khớp!")
                    continue
                
                set_file_password(dri_path, key_path, password, filename, old_pw, new_pw)
            
            elif choice == '5':
                # B7: Xóa thường
                filename = get_input("  Tên file cần xóa: ")
                confirm = input(f"  ⚠️ Xác nhận xóa '{filename}'? (y/N): ").strip().lower()
                if confirm == 'y':
                    delete_file(dri_path, key_path, password, filename, permanent=False)
            
            elif choice == '6':
                # B7: Xóa vĩnh viễn
                filename = get_input("  Tên file cần xóa VĨNH VIỄN: ")
                print("  ⚠️ CẢNH BÁO: Thao tác này KHÔNG THỂ hoàn tác!")
                confirm = input(f"  Nhập 'XOA' để xác nhận: ").strip()
                if confirm == 'XOA':
                    delete_file(dri_path, key_path, password, filename, permanent=True)
                else:
                    print("  Đã hủy thao tác xóa vĩnh viễn.")
            
            elif choice == '7':
                # A3/B7: Phục hồi file đã xóa
                # Hiển thị file đã xóa
                files = list_files(dri_path, key_path, password)
                deleted = [f for f in files if f['status'] == 'DELETED']
                
                if not deleted:
                    print("📂 Không có file nào đã xóa để phục hồi.")
                    continue
                
                print("\n📋 Danh sách file đã xóa:")
                for i, f in enumerate(deleted, 1):
                    print(f"  {i}. {f['name']} ({_format_size(f['size'])})")
                
                filename = get_input("  Tên file cần phục hồi: ")
                recover_file(dri_path, key_path, password, filename)
            
            elif choice == '8':
                # B2: Đổi mật khẩu Volume
                old_pw = get_input("  Mật khẩu cũ: ", password=True)
                new_pw = get_input("  Mật khẩu mới: ", password=True)
                confirm_pw = get_input("  Xác nhận mật khẩu mới: ", password=True)
                
                if new_pw != confirm_pw:
                    print("❌ Mật khẩu mới không khớp!")
                    continue
                
                change_volume_password(dri_path, key_path, old_pw, new_pw)
                password = new_pw  # Cập nhật mật khẩu trong session
                print("✅ Đã đổi mật khẩu Volume thành công!")
            
            elif choice == '9':
                # Xem mã động hôm nay
                code = show_dynamic_code(key_path)
                print(f"\n🔐 Mã động hôm nay: {code}")
                print("   (Mã này thay đổi mỗi ngày)")
            
            elif choice == '10':
                # Xem thông tin volume
                from myfs_structures import VolumeHeader
                from myfs_fat import FATManager
                
                with open(dri_path, 'rb') as f:
                    header = VolumeHeader.unpack(f.read(VolumeHeader.SIZE))
                
                print(f"\n{'═'*50}")
                print(f"  📊 THÔNG TIN VOLUME MyFS")
                print(f"{'═'*50}")
                print(f"  Magic:       {header.magic.decode()}")
                print(f"  Block Size:  {header.block_size:,} bytes")
                print(f"  Total Blocks:{header.total_blocks:,}")
                print(f"  Dung lượng:  {(header.total_blocks * header.block_size) / (1024*1024):.1f} MB")
                print(f"  File DRI:    {_format_size(os.path.getsize(dri_path))}")
                print(f"  File KEY:    {_format_size(os.path.getsize(key_path))}")
                
                # Đọc FAT để hiển thị thông tin sử dụng
                from myfs_operations import _read_fat
                fat = _read_fat(dri_path)
                print(f"\n{fat.display_info()}")
                
                # Đếm file
                files = list_files(dri_path, key_path, password)
                active = sum(1 for f in files if f['status'] == 'ACTIVE')
                deleted = sum(1 for f in files if f['status'] == 'DELETED')
                print(f"\n  📁 File hoạt động: {active}/{MAX_FILES}")
                print(f"  🗑️ File đã xóa:    {deleted}")
                print(f"{'═'*50}")
            
            elif choice == '0':
                print("\n👋 Đã đóng volume. Quay lại menu chính.")
                break
            
            else:
                print("⚠️ Lựa chọn không hợp lệ! Vui lòng chọn 0-10.")
        
        except KeyboardInterrupt:
            print("\n\n⚠️ Nhấn Ctrl+C lần nữa để thoát, hoặc chọn 0 để quay lại.")
        except Exception as e:
            print(f"\n❌ Lỗi: {e}")
        
        input("\nNhấn Enter để tiếp tục...")


def main():
    """Hàm chính - điểm khởi đầu chương trình."""
    
    # Kiểm tra anti-tamper (B10)
    if not anti_tamper_check():
        print("\n⚠️ Chương trình phát hiện bất thường. Vui lòng chạy build.py trước.")
        sys.exit(1)
    
    print_banner()
    
    while True:
        print_main_menu()
        choice = input("  Chọn chức năng (1-3): ").strip()
        
        try:
            if choice == '1':
                handle_create_volume()
            elif choice == '2':
                handle_open_volume()
            elif choice == '3':
                print("\n👋 Cảm ơn đã sử dụng MyFS! Tạm biệt.")
                sys.exit(0)
            else:
                print("⚠️ Lựa chọn không hợp lệ!")
        
        except KeyboardInterrupt:
            print("\n\n👋 Tạm biệt!")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Lỗi: {e}")
        
        input("\nNhấn Enter để tiếp tục...")


if __name__ == '__main__':
    main()

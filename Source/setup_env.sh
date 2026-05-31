#!/bin/bash
# ============================================================
# Script thiết lập môi trường cho MyFS
# Tạo virtual environment và cài đặt thư viện bảo mật
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

echo "═══════════════════════════════════════"
echo "  THIẾT LẬP MÔI TRƯỜNG MyFS"
echo "═══════════════════════════════════════"

# Kiểm tra Python3
if ! command -v python3 &> /dev/null; then
    echo "[LỖI] Không tìm thấy Python3. Vui lòng cài đặt Python 3.8+."
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1)
echo "[INFO] Phiên bản Python: $PYTHON_VERSION"

# Tạo Virtual Environment
if [ -d "$VENV_DIR" ]; then
    echo "[INFO] Virtual environment đã tồn tại tại: $VENV_DIR"
else
    echo "[INFO] Đang tạo virtual environment..."
    # Thử tạo venv thông thường trước
    if python3 -m venv "$VENV_DIR" 2>/dev/null; then
        echo "[OK] Đã tạo virtual environment (với pip)."
    else
        # Nếu ensurepip không có, tạo venv không có pip rồi bootstrap
        echo "[INFO] ensurepip không khả dụng, tạo venv không có pip..."
        python3 -m venv --without-pip "$VENV_DIR"
        echo "[INFO] Đang bootstrap pip..."
        source "$VENV_DIR/bin/activate"
        curl -sS https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py
        python3 /tmp/get-pip.py -q
        rm -f /tmp/get-pip.py
        echo "[OK] Đã tạo virtual environment (bootstrap pip)."
    fi
fi

# Kích hoạt venv
source "$VENV_DIR/bin/activate"

# Cập nhật pip
echo "[INFO] Đang cập nhật pip..."
pip install --upgrade pip -q

# Cài đặt thư viện
echo "[INFO] Đang cài đặt thư viện bảo mật..."
pip install -r "$SCRIPT_DIR/requirements.txt" -q

echo ""
echo "═══════════════════════════════════════"
echo "  CÀI ĐẶT HOÀN TẤT!"
echo "═══════════════════════════════════════"
echo ""
echo "Để kích hoạt môi trường, chạy:"
echo "  source $VENV_DIR/bin/activate"
echo ""
echo "Để chạy chương trình:"
echo "  python build.py"
echo "  python myfs_cli.py"
echo ""

"""Biểu tượng "Cổng khách" ở màn hình ứng dụng của ERP, và địa chỉ `/miyano_portal` mà nó mở."""

import frappe

# Cùng danh sách vai của workspace "Kho khách hàng" (`setup/install_kho_workspace.py`).
VAI_NHAN_VIEN = frozenset({"System Manager", "Sales Manager", "Sales User"})
VAI_KHACH = "Customer"

DUONG_CONG = "/portal"
DUONG_NHAN_VIEN = "/desk/kho-khách-hàng"


def hien_bieu_tuong() -> bool:
    """Chỉ tài khoản nội bộ.

    Khách (Website User) phải bị loại: Frappe lấy số app thấy được để chọn trang sau đăng nhập, khách thấy một
    app là bị đưa vào app mặc định của hệ thống (Desk) và nhận lỗi quyền.
    """
    if frappe.db.get_value("User", frappe.session.user, "user_type") != "System User":
        return False
    return bool((VAI_NHAN_VIEN | {VAI_KHACH}) & set(frappe.get_roles()))


def dich_den() -> str:
    """Ai vào được cổng thì mở cổng; nhân viên khác thì mở khu làm việc của họ thay vì nhận trang báo lỗi."""
    if frappe.session.user == "Guest":
        return "/portal/login"
    vai = set(frappe.get_roles())
    if VAI_KHACH not in vai and VAI_NHAN_VIEN & vai:
        return DUONG_NHAN_VIEN
    return DUONG_CONG

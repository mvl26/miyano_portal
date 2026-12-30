"""Chỗ Frappe v15 và v16 khác nhau mà app phải chạy được cả hai."""

import shutil

import frappe

_V16 = int(frappe.__version__.split(".", 1)[0]) >= 16


def dem(doctype, *, theo_quyen, filters=None, or_filters=None) -> int:
    """Số bản ghi khớp bộ lọc, nhận cả `or_filters` (`frappe.db.count` không nhận).

    `theo_quyen=True` đếm qua `get_list`, tức tôn trọng `permission_query_conditions`; `False` thì qua
    `get_all`. v16 cấm hàm SQL viết thành chuỗi trong `fields`, còn v15 không hiểu dạng dict.
    """
    truong = {"COUNT": "name", "as": "tong"} if _V16 else "count(name) as tong"
    lay = frappe.get_list if theo_quyen else frappe.get_all
    return lay(doctype, filters=filters, or_filters=or_filters, fields=[truong])[0].tong


def dem_khong_trung(doctype, *, filters=None) -> int:
    """Đếm theo quyền, mỗi chứng từ một lần dù bộ lọc bảng con khớp nhiều dòng."""
    return len(
        frappe.get_list(doctype, filters=filters, pluck="name", distinct=True, limit_page_length=0)
    )


def ton_theo_lo(item_code: str, warehouse: str, *, ca_lo_het_han: bool = False) -> list:
    """Tồn từng lô của mặt hàng tại kho.

    v16 thêm kiểm quyền Batch, Warehouse vào `get_batch_qty`. Các phép tính gọi hàm này chạy cả trong phiên của
    khách cổng (khách đặt hàng thì `validate` của đơn tính hạn dùng) và không trả số tồn ra cho khách, nên gọi
    thẳng hàm bên trong, đúng như v15 vẫn làm.
    """
    if _V16:
        from erpnext.stock.doctype.serial_and_batch_bundle import serial_and_batch_bundle

        lay = serial_and_batch_bundle.get_batch_qty_for_stock
    else:
        from erpnext.stock.doctype.batch import batch

        lay = batch.get_batch_qty
    return lay(item_code=item_code, warehouse=warehouse, for_stock_levels=ca_lo_het_han) or []


def html_thanh_pdf(html: str) -> bytes:
    """Đổi HTML đã dựng thành PDF.

    `get_pdf` cần wkhtmltopdf. Máy chạy v16 có thể không cài nó nữa mà chỉ có Chrome đi kèm Frappe, khi đó mọi
    nút tải PDF của cổng đều hỏng; nên không thấy wkhtmltopdf thì dựng bằng Chrome.
    """
    from frappe.utils import pdf

    if not shutil.which("wkhtmltopdf") and hasattr(pdf, "get_chrome_pdf"):
        return pdf.get_chrome_pdf(None, pdf.inline_private_images(html), {}, None, "chrome")
    return pdf.get_pdf(html)

"""Cho phép đọc Item trong lúc hệ thống ghi đơn hoặc báo giá thay khách cổng.

Từ v16, ERPNext gọi `item.check_permission()` khi dựng dòng hàng, kể cả lúc chứng từ được ghi với
`ignore_permissions`. Tài khoản cổng không có quyền trên Item, và không nên có, nên mọi lần đặt hàng, xin báo
giá đều bị `PermissionError`.

Không dùng `quyen_he_thong()` ở đây: nó đổi `session.user`, mà các hook chạy trong lúc ghi cần biết người thật
là khách, để ghi nhật ký đúng người và để không trả câu cảnh báo tồn kho nội bộ về cổng.
"""

from contextlib import contextmanager

import frappe


@contextmanager
def cho_doc_hang():
	cu = frappe.flags.get("miyano_portal_cho_doc_hang")
	frappe.flags.miyano_portal_cho_doc_hang = True
	try:
		yield
	finally:
		frappe.flags.miyano_portal_cho_doc_hang = cu


class ItemChoCong:
	"""Gắn vào lớp Item bằng hook `extend_doctype_class` (chỉ v16 có; v15 không kiểm quyền này)."""

	def check_permission(self, permtype="read", *args, **kwargs):
		if permtype == "read" and frappe.flags.get("miyano_portal_cho_doc_hang"):
			return
		super().check_permission(permtype, *args, **kwargs)

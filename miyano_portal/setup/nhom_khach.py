"""Nhóm khách hàng dùng khi app tự tạo Customer."""

import frappe


def nhom_khach_mac_dinh() -> str | None:
	"""Một nhóm lá: ERPNext v16 không cho gán khách vào nhóm cha như "All Customer Groups"."""
	mac_dinh = frappe.db.get_single_value("Selling Settings", "customer_group")
	if mac_dinh and not frappe.db.get_value("Customer Group", mac_dinh, "is_group"):
		return mac_dinh
	return frappe.db.get_value("Customer Group", {"is_group": 0}, "name", order_by="lft asc")

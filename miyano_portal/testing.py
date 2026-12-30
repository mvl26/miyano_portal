"""Chuẩn bị site trống để chạy test của app (`bench run-tests --app miyano_portal`).

Test được viết trên site phát triển cũ nên giả định có sẵn: công ty "Miyano Việt Nam" (MYN, hệ thống tài khoản
"Standard" có "Debtors - MYN", "Sales - MYN"), kịch bản UAT, kho khách demo và một nhân viên bán hàng. Hook này
dựng những thứ đó. Chạy lại nhiều lần không sinh trùng.

Hook GHI và COMMIT dữ liệu demo vào site: chỉ chạy trên site test.
"""

import frappe
from frappe.utils import now_datetime

CONG_TY = "Miyano Việt Nam"
VIET_TAT = "MYN"
# Test hoá đơn điện tử và test chọn công ty dùng công ty thứ hai này ("Stores - M").
CONG_TY_HDDT = ("Miyano", "M")
NHA_CUNG_CAP = "NCC Demo Miyano"
NHAN_VIEN = "sales_user@demo.miyano"
DON_VI_TINH = ("Cái", "Hộp", "Thùng", "Chiếc", "Gói", "Chai")


def before_tests():
	frappe.clear_cache()
	_dam_bao_cong_ty()
	for dvt in DON_VI_TINH:
		if not frappe.db.exists("UOM", dvt):
			frappe.get_doc({"doctype": "UOM", "uom_name": dvt}).insert(ignore_permissions=True)
	_dam_bao_nhan_vien()
	if not frappe.db.exists("Supplier", NHA_CUNG_CAP):
		nhom = frappe.db.get_value("Supplier Group", {"is_group": 0}, "name")
		frappe.get_doc(
			{"doctype": "Supplier", "supplier_name": NHA_CUNG_CAP, "supplier_group": nhom}
		).insert(ignore_permissions=True)

	from erpnext.setup.utils import _enable_all_roles_for_admin, set_defaults_for_tests

	_enable_all_roles_for_admin()
	set_defaults_for_tests()
	frappe.defaults.set_global_default("company", CONG_TY)

	from miyano_portal.setup.seed_kho_demo import seed_kho_demo
	from miyano_portal.setup.uat_scenario import setup_uat

	setup_uat()
	seed_kho_demo()
	_dam_bao_lich_su_don()
	frappe.db.commit()
	frappe.clear_cache()


def _dam_bao_cong_ty():
	if not frappe.db.a_row_exists("Company"):
		from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

		nam = now_datetime().year
		setup_complete(
			{
				"currency": "VND",
				"full_name": "Test User",
				"company_name": CONG_TY,
				"company_abbr": VIET_TAT,
				"timezone": "Asia/Ho_Chi_Minh",
				"industry": "Healthcare",
				"country": "Vietnam",
				"fy_start_date": f"{nam}-01-01",
				"fy_end_date": f"{nam}-12-31",
				"language": "english",
				"company_tagline": "Testing",
				"email": "test@miyano.com.vn",
				"password": "test",
				"chart_of_accounts": "Standard",
			}
		)
	for ten, viet_tat in ((CONG_TY, VIET_TAT), CONG_TY_HDDT):
		if not frappe.db.exists("Company", ten):
			frappe.get_doc(
				{
					"doctype": "Company",
					"company_name": ten,
					"abbr": viet_tat,
					"default_currency": "VND",
					"country": "Vietnam",
					"create_chart_of_accounts_based_on": "Standard Template",
					"chart_of_accounts": "Standard",
				}
			).insert(ignore_permissions=True)


def _dam_bao_nhan_vien():
	if frappe.db.exists("User", NHAN_VIEN):
		return
	frappe.get_doc(
		{
			"doctype": "User",
			"email": NHAN_VIEN,
			"first_name": "Sales User Demo",
			"send_welcome_email": 0,
			"user_type": "System User",
			"roles": [{"role": "Sales User"}],
		}
	).insert(ignore_permissions=True)


def _dam_bao_lich_su_don():
	"""Vài test so số đơn, hoá đơn cổng trả về với CSDL nên cần khách đã có giao dịch từ trước."""
	from miyano_portal.api.portal import portal_order_place
	from miyano_portal.setup.demo_kho_flow import chay_tat_ca

	chay_tat_ca()
	if not frappe.db.exists("Sales Order", {"customer": "Bệnh viện Bạch Mai"}):
		frappe.set_user("bvbm@demo.miyano")
		try:
			portal_order_place(
				items=[{"item_code": "VT0005", "qty": 1}], request_id=frappe.generate_hash(length=20)
			)
		finally:
			frappe.set_user("Administrator")

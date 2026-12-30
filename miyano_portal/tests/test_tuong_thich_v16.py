"""Khoá các lỗi chỉ lộ khi chạy trên Frappe/ERPNext v16."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from miyano_portal import tuong_thich
from miyano_portal.api import portal
from miyano_portal.doc_hang import cho_doc_hang
from miyano_portal.setup.gan_mau_in_mac_dinh import gan_mau_in_mac_dinh
from miyano_portal.setup.seed_demo import seed_demo

KHACH = "bvbm@demo.miyano"
MAU_02VT = "Miyano - Phiếu xuất kho (02-VT)"


class TestDocHang(FrappeTestCase):
	"""ERPNext v16 đòi quyền đọc Item khi lưu đơn, kể cả với `ignore_permissions`."""

	def setUp(self):
		seed_demo()
		self.addCleanup(frappe.set_user, "Administrator")

	def test_khach_dat_duoc_don(self):
		frappe.set_user(KHACH)
		kq = portal.portal_order_place(
			items=[{"item_code": "VT0005", "qty": 1}], request_id=frappe.generate_hash(length=20)
		)
		self.assertTrue(kq["sales_order"])

	def test_khach_van_khong_doc_duoc_item(self):
		"""Chỉ mở trong lúc ghi đơn; ngoài khối đó khách vẫn không có quyền trên Item."""
		frappe.set_user(KHACH)
		hang = frappe.get_doc("Item", "VT0005")
		with cho_doc_hang():
			hang.check_permission()
			with self.assertRaises(frappe.PermissionError):
				hang.check_permission("write")
		with self.assertRaises(frappe.PermissionError):
			hang.check_permission()

	def test_loi_giua_chung_van_dong_lai(self):
		with self.assertRaises(ValueError), cho_doc_hang():
			raise ValueError
		self.assertFalse(frappe.flags.miyano_portal_cho_doc_hang)


class TestMauInBiTat(FrappeTestCase):
	def setUp(self):
		self.mac_dinh = frappe.get_doc({
			"doctype": "Print Format", "name": "_Test Mau Phieu Giao", "doc_type": "Delivery Note",
			"standard": "No", "custom_format": 1, "print_format_type": "Jinja", "html": "<p>x</p>",
		})
		if not frappe.db.exists("Print Format", self.mac_dinh.name):
			self.mac_dinh.insert(ignore_permissions=True)
		self._dat_mac_dinh(self.mac_dinh.name)

	def _dat_mac_dinh(self, ten):
		frappe.make_property_setter({
			"doctype": "Delivery Note", "doctype_or_field": "DocType",
			"property": "default_print_format", "value": ten, "property_type": "Data",
		})
		frappe.clear_cache(doctype="Delivery Note")

	def test_mau_dang_bat_thi_giu_nguyen(self):
		frappe.db.set_value("Print Format", MAU_02VT, "disabled", 0)
		self.assertEqual(portal._mau_in_dang_dung("Delivery Note", MAU_02VT), MAU_02VT)

	def test_mau_bi_tat_thi_dung_mau_mac_dinh(self):
		frappe.db.set_value("Print Format", MAU_02VT, "disabled", 1)
		self.assertEqual(portal._mau_in_dang_dung("Delivery Note", MAU_02VT), self.mac_dinh.name)

	def test_mac_dinh_cung_bi_tat_thi_dung_mau_du_phong(self):
		frappe.db.set_value("Print Format", MAU_02VT, "disabled", 1)
		self._dat_mac_dinh(MAU_02VT)
		if not frappe.db.exists("Print Format", portal.MAU_PHIEU_GIAO_DU_PHONG):
			self.skipTest("site không có mẫu của miyano_erp")
		self.assertEqual(
			portal._mau_in_dang_dung("Delivery Note", MAU_02VT), portal.MAU_PHIEU_GIAO_DU_PHONG
		)

	def test_khong_gan_mau_bi_tat_lam_mac_dinh(self):
		frappe.db.set_value("Print Format", MAU_02VT, "disabled", 1)
		kq = gan_mau_in_mac_dinh()
		self.assertIn(("Delivery Note", MAU_02VT, "mẫu đã bị tắt"), kq["bo_qua"])
		frappe.clear_cache(doctype="Delivery Note")
		self.assertEqual(frappe.get_meta("Delivery Note").default_print_format, self.mac_dinh.name)


class TestHtmlThanhPdf(FrappeTestCase):
	def test_co_wkhtmltopdf_thi_dung_get_pdf(self):
		with patch("shutil.which", return_value="/usr/bin/wkhtmltopdf"), patch(
			"frappe.utils.pdf.get_pdf", return_value=b"%PDF-wk"
		):
			self.assertEqual(tuong_thich.html_thanh_pdf("<p>x</p>"), b"%PDF-wk")

	def test_khong_co_thi_dung_chrome(self):
		from frappe.utils import pdf

		if not hasattr(pdf, "get_chrome_pdf"):
			self.skipTest("v15 không có Chrome")
		with patch("shutil.which", return_value=None), patch(
			"frappe.utils.pdf.get_chrome_pdf", return_value=b"%PDF-chrome"
		):
			self.assertEqual(tuong_thich.html_thanh_pdf("<p>x</p>"), b"%PDF-chrome")


class TestHanDungTrongPhienKhach(FrappeTestCase):
	def test_khach_dat_hang_theo_lo_co_yeu_cau_han_dung(self):
		"""v16 đòi quyền Batch, Warehouse trong `get_batch_qty`; khách không có hai quyền đó."""
		from miyano_portal import bang_gia_khach
		from miyano_portal.tests.test_hsd_don import _tao_item

		seed_demo()
		self.addCleanup(frappe.set_user, "Administrator")
		ma = "_Test HSD Khach Dat"
		_tao_item(ma, 1)
		bang_gia_khach.ghi_gia_vao_bang(
			bang_gia_khach.dam_bao_bang_gia_rieng("Bệnh viện Bạch Mai"), "Bệnh viện Bạch Mai", ma, 1000
		)
		frappe.set_user(KHACH)
		kq = portal.portal_order_place(
			items=[{"item_code": ma, "qty": 1}], request_id=frappe.generate_hash(length=20),
			hsd_toi_thieu_thang=6,
		)
		frappe.set_user("Administrator")
		so = frappe.get_doc("Sales Order", kq["sales_order"])
		self.assertEqual(so.items[0].custom_ket_qua_hsd, "Không đạt")

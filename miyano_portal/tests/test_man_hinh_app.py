"""Biểu tượng "Cổng khách hàng", địa chỉ `/miyano_portal`, và bước xác thực hai lớp ở trang đăng nhập cổng."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from miyano_portal import man_hinh_app
from miyano_portal.setup.seed_demo import seed_demo

KHACH = "bvbachmai@demo.miyano"


class TestManHinhApp(FrappeTestCase):
	def setUp(self):
		seed_demo()
		self.addCleanup(frappe.set_user, "Administrator")

	def _vai(self, *vai):
		return patch("miyano_portal.man_hinh_app.frappe.get_roles", return_value=list(vai))

	def test_khach_khong_thay_bieu_tuong(self):
		frappe.set_user(KHACH)
		self.assertFalse(man_hinh_app.hien_bieu_tuong())
		self.assertEqual(man_hinh_app.dich_den(), "/portal")

	def test_nhan_vien_kinh_doanh_thay_va_vao_khu_lam_viec(self):
		with self._vai("Sales User"):
			self.assertTrue(man_hinh_app.hien_bieu_tuong())
			self.assertEqual(man_hinh_app.dich_den(), man_hinh_app.DUONG_NHAN_VIEN)

	def test_nhan_vien_co_vai_khach_vao_thang_cong(self):
		with self._vai("Sales User", "Customer"):
			self.assertEqual(man_hinh_app.dich_den(), "/portal")

	def test_vai_khong_lien_quan_khong_thay(self):
		with self._vai("Employee"):
			self.assertFalse(man_hinh_app.hien_bieu_tuong())

	def test_chua_dang_nhap_ve_trang_dang_nhap_cong(self):
		frappe.set_user("Guest")
		self.assertEqual(man_hinh_app.dich_den(), "/portal/login")

	def test_hook_tro_dung_ham_va_logo_co_that(self):
		import os

		app = frappe.get_hooks("add_to_apps_screen", app_name="miyano_portal")[0]
		self.assertTrue(callable(frappe.get_attr(app["has_permission"])))
		logo = app["logo"].removeprefix("/assets/miyano_portal/")
		self.assertTrue(os.path.exists(frappe.get_app_path("miyano_portal", "public", *logo.split("/"))))

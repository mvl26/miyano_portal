"""Ghi/gỡ ngoại lệ HSD trên Sales Order đã duyệt (spec 2026-10-19 §4.3)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from freezegun import freeze_time

from miyano_portal.setup.nhom_khach import nhom_khach_mac_dinh
from miyano_portal import han_dung_khach
from miyano_portal.han_dung_khach import VAI_TRO_NGOAI_LE, ghi_ngoai_le, go_ngoai_le
from miyano_portal.tests.test_hsd_don import COMPANY, ITEM_KHONG_LO, ITEM_LO, KHACH, _nhap_lo, _tao_item

USER_STOCK = "hsd_stock_user@example.com"
USER_SALES = "hsd_sales_user@example.com"
USER_CONG = "hsd_khach_cong@example.com"
USER_HAN_CHE = "hsd_sales_han_che@example.com"
KHACH_KHAC = "_Test HSD Khach Khac"
TRUONG_NGOAI_LE = (
	"custom_ngoai_le_hsd",
	"custom_ngoai_le_hsd_den",
	"custom_ngoai_le_ly_do",
	"custom_ngoai_le_boi",
	"custom_ngoai_le_luc",
)
TRUONG_NOI_BO = ("custom_ket_qua_hsd", "custom_hsd_ton_tot_nhat", "custom_hsd_yeu_cau_den", *TRUONG_NGOAI_LE)


def _tao_user(email, vai_tro):
	if frappe.db.exists("User", email):
		frappe.delete_doc("User", email, force=True, ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": email.split("@")[0],
			"send_welcome_email": 0,
			"enabled": 1,
			"roles": [{"role": r} for r in vai_tro],
		}
	).insert(ignore_permissions=True)


# Các bài dưới đây dùng ngày cố định quanh tháng 10/2026. v16 từ chối nhập lô đã hết hạn so với HÔM NAY, nên
# phải chạy với đồng hồ của thời điểm đó.
_dong_ho = freeze_time("2026-10-20 09:00:00", tick=True)


def setUpModule():
	_dong_ho.start()


def tearDownModule():
	_dong_ho.stop()


class TestHsdNgoaiLe(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		from miyano_erp.warehouse_operations.tests.kho_thu import dam_bao_kho_khong_vi_tri

		frappe.set_user("Administrator")
		cls.kho = dam_bao_kho_khong_vi_tri()
		_tao_item(ITEM_LO, 1)
		_tao_item(ITEM_KHONG_LO, 0)
		if not frappe.db.exists("Customer", KHACH):
			frappe.get_doc(
				{"doctype": "Customer", "customer_name": KHACH, "customer_group": nhom_khach_mac_dinh(),
				 "territory": "All Territories"}
			).insert(ignore_permissions=True)
		if not frappe.db.exists("Batch", "_TEST-NL-A"):
			_nhap_lo(ITEM_LO, cls.kho, "_TEST-NL-A", "2027-01-30", 5)
		_tao_user(USER_STOCK, ["Stock User"])
		_tao_user(USER_SALES, ["Sales User"])
		_tao_user(USER_CONG, ["Customer"])
		_tao_user(USER_HAN_CHE, ["Sales User"])
		if not frappe.db.exists("Customer", KHACH_KHAC):
			frappe.get_doc(
				{"doctype": "Customer", "customer_name": KHACH_KHAC, "customer_group": nhom_khach_mac_dinh(),
				 "territory": "All Territories"}
			).insert(ignore_permissions=True)
		frappe.get_doc(
			{"doctype": "User Permission", "user": USER_HAN_CHE, "allow": "Customer", "for_value": KHACH_KHAC}
		).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")

	def _so(self, submit=True, hsd=12, item=ITEM_LO):
		frappe.set_user("Administrator")
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": KHACH,
				"company": COMPANY,
				"transaction_date": "2026-10-01",
				"delivery_date": "2026-10-15",
				"custom_hsd_toi_thieu_thang": hsd,
				"items": [
					{"item_code": item, "qty": 1, "rate": 1000, "warehouse": self.kho, "delivery_date": "2026-10-15"}
				],
			}
		)
		so.insert(ignore_permissions=True)
		if submit:
			so.submit()
		return so

	def _comments(self, so):
		return frappe.get_all(
			"Comment",
			filters={"reference_doctype": "Sales Order", "reference_name": so.name, "comment_type": "Comment"},
			pluck="content",
		)

	def test_vai_tro(self):
		self.assertEqual(VAI_TRO_NGOAI_LE, {"Sales User", "Sales Manager", "System Manager"})

	def test_sales_user_ghi_duoc_va_co_comment(self):
		so = self._so()
		d = so.items[0]
		frappe.set_user(USER_SALES)
		kq = ghi_ngoai_le(so.name, d.name, "2026-12-20", "ĐT khách")
		self.assertEqual(
			kq, {"dong": d.name, "custom_ngoai_le_hsd_den": "2026-12-20", "custom_ngoai_le_boi": USER_SALES}
		)
		frappe.set_user("Administrator")
		v = frappe.db.get_value(
			"Sales Order Item", d.name,
			["custom_ngoai_le_hsd", "custom_ngoai_le_hsd_den", "custom_ngoai_le_ly_do", "custom_ngoai_le_boi", "custom_ngoai_le_luc"],
			as_dict=True,
		)
		self.assertEqual(v.custom_ngoai_le_hsd, 1)
		self.assertEqual(str(v.custom_ngoai_le_hsd_den), "2026-12-20")
		self.assertEqual(v.custom_ngoai_le_ly_do, "ĐT khách")
		self.assertEqual(v.custom_ngoai_le_boi, USER_SALES)
		self.assertTrue(v.custom_ngoai_le_luc)
		self.assertTrue(
			any(
				c.startswith(f"Ghi ngoại lệ HSD dòng 1 ({ITEM_LO}): khách chấp nhận đến 20/12/2026 — ĐT khách")
				for c in self._comments(so)
			)
		)

	def test_stock_user_va_khach_cong_bi_tu_choi(self):
		so = self._so()
		d = so.items[0]
		for user in (USER_STOCK, USER_CONG):
			frappe.set_user(user)
			with self.assertRaises(frappe.PermissionError):
				ghi_ngoai_le(so.name, d.name, "2026-12-20", "ĐT khách")
			with self.assertRaises(frappe.PermissionError):
				go_ngoai_le(so.name, d.name, "Nhầm")
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.get_value("Sales Order Item", d.name, "custom_ngoai_le_hsd"))

	def test_so_nhap_hoac_dong_bi_tu_choi(self):
		nhap = self._so(submit=False)
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(nhap.name, nhap.items[0].name, "2026-12-20", "ĐT khách")
		so = self._so()
		frappe.db.set_value("Sales Order", so.name, "status", "Closed")
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so.name, so.items[0].name, "2026-12-20", "ĐT khách")

	def test_dong_khong_ap_dung_bi_tu_choi(self):
		so = self._so(hsd=0)
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so.name, so.items[0].name, "2026-12-20", "ĐT khách")

	def test_thieu_ly_do_hoac_ngay_bi_tu_choi(self):
		so = self._so()
		d = so.items[0]
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so.name, d.name, "2026-12-20", "  ")
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so.name, d.name, "", "ĐT khách")
		with self.assertRaises(frappe.ValidationError):
			go_ngoai_le(so.name, d.name, "")

	def test_go_ngoai_le(self):
		so = self._so()
		d = so.items[0]
		ghi_ngoai_le(so.name, d.name, "2026-12-20", "ĐT khách")
		go_ngoai_le(so.name, d.name, "Khách đổi ý")
		v = frappe.db.get_value(
			"Sales Order Item", d.name,
			["custom_ngoai_le_hsd", "custom_ngoai_le_hsd_den", "custom_ngoai_le_ly_do"],
			as_dict=True,
		)
		self.assertEqual(v.custom_ngoai_le_hsd, 0)
		self.assertIsNone(v.custom_ngoai_le_hsd_den)
		self.assertEqual(v.custom_ngoai_le_ly_do, "Khách đổi ý")
		self.assertTrue(
			any(c.startswith(f"Gỡ ngoại lệ HSD dòng 1 ({ITEM_LO}) — Khách đổi ý") for c in self._comments(so))
		)

	def test_dong_khong_thuoc_don_bi_tu_choi(self):
		so1, so2 = self._so(), self._so()
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so1.name, so2.items[0].name, "2026-12-20", "ĐT khách")
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so1.name, "khong-ton-tai", "2026-12-20", "ĐT khách")

	def test_user_permission_gioi_han_khach_bi_tu_choi(self):
		so = self._so()
		d = so.items[0]
		frappe.set_user(USER_HAN_CHE)
		with self.assertRaises(frappe.PermissionError):
			ghi_ngoai_le(so.name, d.name, "2026-12-20", "ĐT khách")
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.get_value("Sales Order Item", d.name, "custom_ngoai_le_hsd"))
		self.assertEqual(self._comments(so), [])

	def test_go_dong_chua_co_ngoai_le_bi_tu_choi(self):
		so = self._so()
		d = so.items[0]
		with self.assertRaises(frappe.ValidationError):
			go_ngoai_le(so.name, d.name, "Nhầm")
		self.assertIsNone(frappe.db.get_value("Sales Order Item", d.name, "custom_ngoai_le_ly_do"))
		self.assertEqual(self._comments(so), [])

	def test_ly_do_khong_phai_chuoi_khong_gay_attribute_error(self):
		so = self._so()
		d = so.items[0]
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so.name, d.name, 12345, "ĐT khách")
		with self.assertRaises(frappe.ValidationError):
			ghi_ngoai_le(so.name, d.name, "2026-12-20", None)

	def test_canh_bao_hsd_dung_mau_server(self):
		so = self._so()
		cau = han_dung_khach.canh_bao_hsd(so.name)
		self.assertEqual(len(cau), 1)
		self.assertIn("Khách hàng yêu cầu hàng còn tối thiểu 12 tháng HSD", cau[0])
		self.assertIn("→ Không đáp ứng (thiếu", cau[0])

	# ---- trường nội bộ (permlevel 2) và khoá sửa ngoại lệ sau duyệt ----

	def _doc_doc_duoc(self, so, user):
		"""Bản SO người dùng `user` nhận được qua frappe.client.get (đã lọc permlevel)."""
		frappe.set_user(user)
		doc = frappe.get_doc("Sales Order", so.name)
		doc.apply_fieldlevel_read_permissions()
		return doc.as_dict()

	def test_truong_noi_bo_permlevel_2_va_an_khi_in(self):
		meta = frappe.get_meta("Sales Order Item")
		for f in TRUONG_NOI_BO:
			df = meta.get_field(f)
			self.assertEqual((df.permlevel, df.print_hide), (2, 1), f)
		for f in TRUONG_NGOAI_LE:
			self.assertEqual(meta.get_field(f).allow_on_submit, 0, f)
		# Yêu cầu của chính khách vẫn ở level 0.
		self.assertEqual(meta.get_field("custom_hsd_toi_thieu_thang").permlevel, 0)
		self.assertEqual(frappe.get_meta("Sales Order").get_field("custom_hsd_toi_thieu_thang").permlevel, 0)

	def test_khach_cong_khong_doc_duoc_truong_noi_bo(self):
		so = self._so()
		ghi_ngoai_le(so.name, so.items[0].name, "2026-12-20", "ĐT khách")
		that = frappe.get_doc("Sales Order", so.name).items[0]
		self.assertEqual((that.custom_ket_qua_hsd, that.custom_ngoai_le_hsd), ("Không đạt", 1))
		d = self._doc_doc_duoc(so, USER_CONG)
		self.assertEqual(d["custom_hsd_toi_thieu_thang"], 12)
		dong = d["items"][0]
		self.assertEqual(dong["custom_hsd_toi_thieu_thang"], 12)
		# `as_dict()` dựng lại mọi khoá của meta (giá trị rỗng/0) sau khi Frappe xoá
		# trường không đủ quyền — điều cần là KHÔNG còn giá trị thật nào.
		for f in TRUONG_NOI_BO:
			self.assertIn(dong.get(f), (None, 0), f)
		flat = frappe.as_json(d)
		for gia_tri in ("Không đạt", "ĐT khách", "2026-12-20"):
			self.assertNotIn(gia_tri, flat)

	def test_nhan_vien_noi_bo_van_doc_duoc(self):
		so = self._so()
		ghi_ngoai_le(so.name, so.items[0].name, "2026-12-20", "ĐT khách")
		for user in (USER_SALES, USER_STOCK):
			dong = self._doc_doc_duoc(so, user)["items"][0]
			self.assertEqual(dong["custom_ket_qua_hsd"], "Không đạt", user)
			self.assertEqual(str(dong["custom_ngoai_le_hsd_den"]), "2026-12-20", user)
			self.assertEqual(dong["custom_ngoai_le_ly_do"], "ĐT khách", user)

	def test_sales_user_luu_nhap_van_tinh_ket_qua(self):
		# validate_higher_perm_levels chạy TRƯỚC validate: Sales User (có ghi level 2)
		# lưu nháp thì `tinh_tren_don` vẫn ghi được kết quả.
		so = self._so(submit=False)
		self.assertEqual(so.items[0].custom_ket_qua_hsd, "Không đạt")
		frappe.set_user(USER_SALES)
		doc = frappe.get_doc("Sales Order", so.name)
		doc.items[0].custom_hsd_toi_thieu_thang = 0
		doc.save()
		frappe.set_user("Administrator")
		self.assertEqual(
			frappe.db.get_value("Sales Order Item", doc.items[0].name, "custom_ket_qua_hsd"), "Không áp dụng"
		)

	def test_sua_ngoai_le_tren_luoi_sau_duyet_bi_chan(self):
		so = self._so()
		for user in ("Administrator", USER_SALES):
			frappe.set_user(user)
			doc = frappe.get_doc("Sales Order", so.name)
			d = doc.items[0]
			d.custom_ngoai_le_hsd = 1
			d.custom_ngoai_le_hsd_den = "2026-12-20"
			d.custom_ngoai_le_ly_do = "Sửa tay trên lưới"
			with self.assertRaises(frappe.UpdateAfterSubmitError):
				doc.save()
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.get_value("Sales Order Item", so.items[0].name, "custom_ngoai_le_hsd"))

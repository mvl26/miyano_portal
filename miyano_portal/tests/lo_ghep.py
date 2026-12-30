"""Dựng `Serial and Batch Bundle` cho test.

Không mượn `make_serial_batch_bundle` trong module test của ERPNext: từ v16, chỉ cần import module đó là ERPNext
tự tạo và commit hàng loạt công ty, mặt hàng mẫu vào site.
"""

import frappe
from frappe.utils import get_datetime


def tao_lo_ghep(*, item_code, warehouse, company, batches, qty, posting_date, posting_time,
                voucher_type="Delivery Note", voucher_no=None):
	from erpnext.stock.serial_batch_bundle import SerialBatchCreation

	return SerialBatchCreation({
		"item_code": item_code, "warehouse": warehouse, "company": company,
		"voucher_type": voucher_type, "voucher_no": voucher_no,
		# v16 đọc `posting_datetime`, bản v15 cũ đọc hai trường rời.
		"posting_datetime": get_datetime(f"{posting_date} {posting_time}"),
		"posting_date": posting_date, "posting_time": posting_time,
		"qty": qty, "batches": frappe._dict(batches),
		"type_of_transaction": "Outward", "do_not_submit": True,
	}).make_serial_and_batch_bundle()

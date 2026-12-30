import frappe

from miyano_portal.man_hinh_app import dich_den

no_cache = 1
sitemap = 0


def get_context(context):
    frappe.local.flags.redirect_location = dich_den()
    # 302: đích đổi theo tài khoản, trình duyệt không được nhớ.
    raise frappe.Redirect(302)

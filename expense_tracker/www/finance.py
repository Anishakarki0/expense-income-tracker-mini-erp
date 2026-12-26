"""Authenticated entry point for the Finance application."""

import frappe
from frappe import _

no_cache = 1


def get_context(context):
    """Prepare the authenticated financial workspace."""

    context.no_cache = 1

    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = (
            "/login?redirect-to=/finance"
        )
        raise frappe.Redirect

    required_doctypes = (
        "Income Entry",
        "Expense Entry",
    )

    for doctype in required_doctypes:
        if not (
            frappe.has_permission(doctype, "read")
            and frappe.has_permission(doctype, "report")
        ):
            frappe.throw(
                _("You do not have access to the financial workspace."),
                frappe.PermissionError,
            )

    context.title = "Finance | Expense Tracker"
    context.no_breadcrumbs = True

    context.current_user = frappe.session.user

    context.full_name = (
        frappe.db.get_value(
            "User",
            frappe.session.user,
            "full_name",
        )
        or frappe.session.user
    )

    return context

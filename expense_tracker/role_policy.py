"""Role authorization for financial transaction actions."""

import frappe
from frappe import _


FINANCIAL_MANAGER_ROLES = frozenset({
    "System Manager",
    "Expense Tracker Manager",
})


def can_finalize_transactions():
    """Return whether the current user may finalize drafts."""

    user = frappe.session.user

    if not user or user == "Guest":
        return False

    if user == "Administrator":
        return True

    return bool(
        FINANCIAL_MANAGER_ROLES.intersection(
            frappe.get_roles(user)
        )
    )


def require_finalization_permission():
    """Reject unauthorized settlement and cancellation."""

    if not can_finalize_transactions():
        frappe.throw(
            _("Financial manager permission is required."),
            frappe.PermissionError,
        )

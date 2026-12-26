"""Centralized field-level authorization for financial APIs."""

import frappe
from frappe import _
from frappe.model import get_permitted_fields


def permitted_fields(doctype, permission="read"):
    """Return fields permitted for the authenticated user."""

    if frappe.session.user == "Guest":
        frappe.throw(
            _("Authentication required."),
            frappe.PermissionError,
        )

    if permission not in ("read", "write"):
        frappe.throw(
            _("Unsupported field permission type.")
        )

    if not frappe.has_permission(doctype, permission):
        frappe.throw(
            _("Document permission required."),
            frappe.PermissionError,
        )

    return set(
        get_permitted_fields(
            doctype,
            user=frappe.session.user,
            permission_type=permission,
            ignore_virtual=True,
        )
    )


def require_fields(doctype, fields, permission="read"):
    """Reject operations requiring unauthorized fields."""

    allowed = permitted_fields(doctype, permission)
    required = set(fields)

    if required - allowed:
        frappe.throw(
            _("Insufficient field permissions."),
            frappe.PermissionError,
        )

    return allowed


def filter_readable_fields(doctype, values):
    """Return only values the current user may read."""

    allowed = permitted_fields(doctype, "read")

    return {
        field: value
        for field, value in values.items()
        if field in allowed
    }


def has_field_permissions(
    doctype,
    fields,
    permission="read",
):
    """Check field authorization without exposing values."""

    try:
        require_fields(
            doctype,
            fields,
            permission,
        )
    except frappe.PermissionError:
        return False

    return True

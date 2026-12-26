"""Controlled financial transaction status actions."""

import frappe
from frappe import _

from expense_tracker.role_policy import (
    require_finalization_permission,
)

from expense_tracker.field_permissions import (
    require_fields,
)

from expense_tracker.transaction_api import (
    get_transaction_config,
    require_permission,
    normalize_text,
)

from expense_tracker.transaction_write_api import (
    transaction_response,
)


def require_status_action_fields(doctype):
    """Authorize transaction status changes."""

    require_finalization_permission()

    require_fields(
        doctype,
        {
            "name",
            "status",
            "modified",
            "created_by_user",
        },
        "read",
    )

    require_fields(
        doctype, ["status"], "write"
    )

    status_field = frappe.get_meta(
        doctype
    ).get_field("status")

    if (
        not status_field
        or status_field.read_only
        or status_field.get("mask")
        or status_field.get("mask_readonly")
    ):
        frappe.throw(
            _("Transaction status is not editable."),
            frappe.PermissionError,
        )


@frappe.whitelist(methods=["POST"])
def change_transaction_status(
    transaction_type,
    name,
    expected_modified,
    action,
):
    """Settle or cancel a draft transaction safely."""

    doctype, rules = get_transaction_config(
        transaction_type
    )

    require_permission(doctype, "write")

    require_status_action_fields(doctype)

    name = normalize_text(name, "transaction ID")

    expected_modified = normalize_text(
        expected_modified,
        "record revision",
    )

    if not name or not expected_modified:
        frappe.throw(
            _("Transaction ID and revision are required.")
        )

    if not isinstance(action, str) or action not in (
        "settle",
        "cancel",
    ):
        frappe.throw(
            _("Unsupported transaction action.")
        )

    doc = frappe.get_doc(
        doctype,
        name,
        for_update=True,
    )

    doc.check_permission("read")
    doc.check_permission("write")

    if str(doc.modified) != expected_modified:
        frappe.throw(
            _("This transaction has changed. Reload it before continuing."),
            frappe.TimestampMismatchError,
        )

    if doc.status != "Draft":
        frappe.throw(
            _("Only draft transactions support this action.")
        )

    if action == "settle":
        require_fields(
            doctype, ["payment_method"], "read"
        )

        if not doc.payment_method:
            frappe.throw(
                _("Payment method is required before settlement.")
            )

        require_permission("Payment Method")

        payment = frappe.get_doc(
            "Payment Method",
            doc.payment_method,
        )

        payment.check_permission("read")

        doc.status = rules["settled_status"]

    else:
        doc.status = "Cancelled"

    doc.save()

    return transaction_response(doc)

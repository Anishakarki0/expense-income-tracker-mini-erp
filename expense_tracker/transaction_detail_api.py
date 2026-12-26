"""Permission-aware financial transaction details."""

import frappe
from frappe import _

from expense_tracker.field_permissions import (
    permitted_fields,
)

from expense_tracker.transaction_write_api import (
    require_transaction_write_fields,
)

from expense_tracker.transaction_action_api import (
    require_status_action_fields,
)

from expense_tracker.transaction_api import (
    get_transaction_config,
    require_permission,
    normalize_text,
)


@frappe.whitelist(methods=["GET"])
def get_transaction_details(transaction_type, name):
    """Return an individual permitted financial transaction."""

    doctype, rules = get_transaction_config(
        transaction_type
    )

    require_permission(doctype, "read")

    name = normalize_text(name, "transaction ID")

    if not name:
        frappe.throw(_("Transaction ID is required."))

    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")

    currency = frappe.db.get_default("currency")

    if not currency:
        frappe.throw(_("Default currency is not configured."))

    can_write = bool(
        frappe.has_permission(
            doctype,
            "write",
            doc=doc,
        )
    )

    readable = permitted_fields(doctype, "read")

    is_draft = (
        "status" in readable
        and doc.status == "Draft"
    )

    can_edit = False
    can_change_status = False

    if (
        can_write
        and is_draft
        and frappe.has_permission(doctype, "write")
    ):
        try:
            require_transaction_write_fields(
                doctype, rules
            )
        except frappe.PermissionError:
            pass
        else:
            can_edit = True

        try:
            require_status_action_fields(doctype)
        except frappe.PermissionError:
            pass
        else:
            can_change_status = True

    can_settle = False

    if (
        can_change_status
        and "payment_method" in readable
        and doc.payment_method
        and frappe.has_permission("Payment Method", "read")
    ):
        payment = frappe.get_doc(
            "Payment Method", doc.payment_method
        )

        can_settle = bool(
            frappe.has_permission(
                "Payment Method",
                "read",
                doc=payment,
            )
        )

    values = {
        "name": doc.name,
        rules["date_field"]: str(
            doc.get(rules["date_field"])
        ),
        rules["category_field"]: doc.get(
            rules["category_field"]
        ),
        "amount": str(doc.amount),
        "payment_method": doc.payment_method,
        "party": doc.party,
        "reference_no": doc.reference_no,
        "remarks": doc.remarks,
        "status": doc.status,
        "created_by_user": doc.created_by_user,
        "creation": str(doc.creation),
        "modified": str(doc.modified),
        "modified_by": doc.modified_by,
    }

    return {
        "transaction_type": transaction_type,
        "currency": currency,
        **{
            field: value
            for field, value in values.items()
            if field in readable
        },
        "available_actions": {
            "edit": can_edit,
            "settle": can_settle,
            "cancel": can_change_status,
        },
    }

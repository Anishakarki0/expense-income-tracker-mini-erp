"""Controlled transaction creation and editing."""

from decimal import Decimal, InvalidOperation

import frappe
from frappe import _

from expense_tracker.field_permissions import (
    require_fields,
)

from expense_tracker.reporting_engine import parse_date

from expense_tracker.transaction_api import (
    get_transaction_config,
    require_permission,
    normalize_text,
)


def require_transaction_write_fields(doctype, rules):
    """Authorize full-record financial form operations."""

    editable_fields = {
        rules["date_field"],
        rules["category_field"],
        "amount",
        "payment_method",
        "party",
        "reference_no",
        "remarks",
    }

    response_fields = {
        "name",
        "status",
        "modified",
        "created_by_user",
    }

    require_fields(
        doctype,
        editable_fields | response_fields,
        "read",
    )

    require_fields(
        doctype,
        editable_fields,
        "write",
    )

    meta = frappe.get_meta(doctype)

    for fieldname in editable_fields:
        field = meta.get_field(fieldname)

        if (
            not field
            or field.read_only
            or field.get("mask_readonly")
            or field.get("mask")
        ):
            frappe.throw(
                _("Transaction field is not editable."),
                frappe.PermissionError,
            )


def validate_payload(transaction_type, payload):
    """Accept only explicitly supported transaction fields."""

    doctype, rules = get_transaction_config(transaction_type)

    if isinstance(payload, str):
        try:
            payload = frappe.parse_json(payload)
        except (ValueError, TypeError):
            frappe.throw(_("Invalid transaction payload."))

    if not isinstance(payload, dict):
        frappe.throw(_("Invalid transaction payload."))

    date_field = rules["date_field"]
    category_field = rules["category_field"]

    allowed_fields = {
        date_field,
        category_field,
        "amount",
        "payment_method",
        "party",
        "reference_no",
        "remarks",
    }

    if set(payload) - allowed_fields:
        frappe.throw(_("Unsupported transaction fields."))

    try:
        transaction_date = parse_date(payload.get(date_field))
    except ValueError:
        frappe.throw(_("Invalid transaction date."))

    category = normalize_text(
        payload.get(category_field),
        "category",
    )

    if not category:
        frappe.throw(_("Transaction category is required."))

    raw_amount = payload.get("amount")

    if isinstance(raw_amount, bool):
        frappe.throw(_("Invalid transaction amount."))

    try:
        amount = Decimal(str(raw_amount))
    except (InvalidOperation, ValueError, TypeError):
        frappe.throw(_("Invalid transaction amount."))

    if not amount.is_finite() or amount <= 0:
        frappe.throw(_("Amount must be greater than zero."))

    if amount > Decimal("999999999999.99"):
        frappe.throw(_("Transaction amount exceeds the supported limit."))

    if amount != amount.quantize(Decimal("0.01")):
        frappe.throw(_("Amount supports up to two decimal places."))

    values = {
        date_field: transaction_date.isoformat(),
        category_field: category,
        "amount": str(amount),
        "payment_method": normalize_text(
            payload.get("payment_method"),
            "payment method",
        ),
        "party": normalize_text(
            payload.get("party"),
            "party",
        ),
        "reference_no": normalize_text(
            payload.get("reference_no"),
            "reference number",
        ),
        "remarks": normalize_text(
            payload.get("remarks"),
            "remarks",
            2000,
        ),
    }

    links = [
        (
            "Income Category"
            if transaction_type == "income"
            else "Expense Category",
            category_field,
        ),
        ("Payment Method", "payment_method"),
        ("Party", "party"),
    ]

    for master_doctype, field in links:
        value = values.get(field)

        if value:
            require_permission(master_doctype)

            master = frappe.get_doc(
                master_doctype, value
            )

            master.check_permission("read")

    return doctype, values


def transaction_response(doc):
    """Return the saved record identity and revision."""

    return {
        "name": doc.name,
        "status": doc.status,
        "modified": str(doc.modified),
        "created_by_user": doc.created_by_user,
    }


@frappe.whitelist(methods=["POST"])
def create_transaction(transaction_type, payload):
    """Create a new draft using standard document validation."""

    doctype, _rules = get_transaction_config(
        transaction_type
    )

    require_permission(doctype, "create")

    require_transaction_write_fields(
        doctype, _rules
    )

    doctype, values = validate_payload(
        transaction_type, payload
    )

    doc = frappe.new_doc(doctype)
    doc.update(values)
    doc.status = "Draft"

    doc.insert()

    return transaction_response(doc)


@frappe.whitelist(methods=["POST"])
def update_transaction(
    transaction_type,
    name,
    expected_modified,
    payload,
):
    """Update an existing draft with revision protection."""

    doctype, _rules = get_transaction_config(
        transaction_type
    )

    require_permission(doctype, "write")

    require_transaction_write_fields(
        doctype, _rules
    )

    name = normalize_text(name, "transaction ID")

    expected_modified = normalize_text(
        expected_modified,
        "record revision",
    )

    if not name or not expected_modified:
        frappe.throw(
            _("Transaction ID and revision are required.")
        )

    doc = frappe.get_doc(
        doctype,
        name,
        for_update=True,
    )

    doc.check_permission("read")

    doc.check_permission("write")

    if doc.status != "Draft":
        frappe.throw(
            _("Only draft transactions can be edited.")
        )

    if str(doc.modified) != expected_modified:
        frappe.throw(
            _("This transaction has changed. Reload it before editing."),
            frappe.TimestampMismatchError,
        )

    doctype, values = validate_payload(
        transaction_type, payload
    )

    doc.update(values)
    doc.save()

    return transaction_response(doc)

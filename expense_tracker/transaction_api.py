"""Permission-aware income and expense management API."""

import re

import frappe
from frappe import _

from expense_tracker.field_permissions import (
    permitted_fields,
    require_fields,
)

from expense_tracker.reporting_engine import parse_date
from expense_tracker.transaction_validation import TRANSACTION_RULES


TRANSACTION_TYPES = {
    "income": "Income Entry",
    "expense": "Expense Entry",
}

MAX_PAGE_SIZE = 100
MAX_OFFSET = 100000


def require_permission(doctype, permission="read"):
    """Enforce authentication and DocType permissions."""

    if frappe.session.user == "Guest":
        frappe.throw(
            _("Authentication required."),
            frappe.PermissionError,
        )

    if not frappe.has_permission(doctype, permission):
        frappe.throw(
            _("Transaction permission required."),
            frappe.PermissionError,
        )


def get_transaction_config(transaction_type):
    """Resolve supported transaction types only."""

    if not isinstance(transaction_type, str):
        frappe.throw(_("Invalid transaction type."))

    doctype = TRANSACTION_TYPES.get(transaction_type)

    if not doctype:
        frappe.throw(_("Unsupported transaction type."))

    return doctype, TRANSACTION_RULES[doctype]


def normalize_text(value, label, maximum=140):
    """Validate optional text filters."""

    if value is None or value == "":
        return None

    if not isinstance(value, str):
        frappe.throw(_("Invalid {0}.").format(label))

    value = value.strip()

    if len(value) > maximum:
        frappe.throw(_("{0} is too long.").format(label))

    return value or None


def normalize_integer(value, label, minimum, maximum):
    """Validate bounded pagination parameters."""

    if isinstance(value, bool):
        frappe.throw(_("Invalid {0}.").format(label))

    if not re.fullmatch(r"[0-9]{1,9}", str(value)):
        frappe.throw(_("Invalid {0}.").format(label))

    result = int(value)

    if not minimum <= result <= maximum:
        frappe.throw(_("Invalid {0}.").format(label))

    return result


@frappe.whitelist(methods=["GET"])
def get_transactions(
    transaction_type,
    search=None,
    from_date=None,
    to_date=None,
    category=None,
    status=None,
    start=0,
    page_size=20,
):
    """Return a filtered page of permitted transactions."""

    doctype, rules = get_transaction_config(transaction_type)

    require_permission(doctype)

    start = normalize_integer(
        start, "offset", 0, MAX_OFFSET
    )

    page_size = normalize_integer(
        page_size, "page size", 1, MAX_PAGE_SIZE
    )

    search = normalize_text(search, "search")
    category = normalize_text(category, "category")
    status = normalize_text(status, "status", 30)

    date_field = rules["date_field"]
    category_field = rules["category_field"]

    readable = permitted_fields(doctype, "read")

    require_fields(
        doctype, ["name", date_field], "read"
    )

    requested_fields = [
        "name",
        date_field,
        category_field,
        "payment_method",
        "party",
        "amount",
        "status",
        "reference_no",
        "modified",
    ]

    visible_fields = [
        field for field in requested_fields
        if field in readable
    ]

    if category:
        require_fields(
            doctype, [category_field], "read"
        )

    if status:
        require_fields(
            doctype, ["status"], "read"
        )

    filters = []

    try:
        date_from = parse_date(from_date) if from_date else None
        date_to = parse_date(to_date) if to_date else None
    except ValueError:
        frappe.throw(_("Invalid transaction date filter."))

    if date_from and date_to and date_from > date_to:
        frappe.throw(_("Invalid date range."))

    if date_from:
        filters.append([
            date_field, ">=", date_from.isoformat()
        ])

    if date_to:
        filters.append([
            date_field, "<=", date_to.isoformat()
        ])

    if category:
        filters.append([category_field, "=", category])

    if status:
        if status not in rules["statuses"]:
            frappe.throw(_("Invalid transaction status."))

        filters.append(["status", "=", status])

    or_filters = []

    if search:
        if any(char in search for char in ("%", "_", chr(92))):
            frappe.throw(_("Search contains unsupported characters."))

        pattern = "%" + search + "%"

        or_filters = [
            [field, "like", pattern]
            for field in (
                "name",
                "reference_no",
                "party",
            )
            if field in readable
        ]

    currency = frappe.db.get_default("currency")

    if not currency:
        frappe.throw(_("Default currency is not configured."))

    rows = frappe.get_list(
        doctype,
        filters=filters,
        or_filters=or_filters,
        fields=visible_fields,
        order_by=f"{date_field} desc, name desc",
        limit_start=start,
        limit_page_length=page_size + 1,
    )

    has_more = len(rows) > page_size

    return {
        "transaction_type": transaction_type,
        "currency": currency,
        "rows": [
            {
                field: value
                for field, value in row.items()
                if field in visible_fields
            }
            for row in rows[:page_size]
        ],
        "start": start,
        "page_size": page_size,
        "has_more": has_more,
    }

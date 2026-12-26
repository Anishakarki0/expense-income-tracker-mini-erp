"""Permission-aware master data selection API."""

import frappe
from frappe import _

from expense_tracker.field_permissions import (
    require_fields,
)

from expense_tracker.transaction_api import (
    require_permission,
    normalize_text,
    normalize_integer,
)


MASTER_TYPES = {
    "income_category": (
        "Income Category",
        "category_name",
    ),
    "expense_category": (
        "Expense Category",
        "category_name",
    ),
    "payment_method": (
        "Payment Method",
        "payment_method_name",
    ),
    "party": (
        "Party",
        "party_name",
    ),
}


@frappe.whitelist(methods=["GET"])
def get_master_options(
    master_type,
    search=None,
    start=0,
    page_size=50,
):
    """Return permitted master records for selection controls."""

    if not isinstance(master_type, str):
        frappe.throw(_("Invalid master data type."))

    config = MASTER_TYPES.get(master_type)

    if not config:
        frappe.throw(_("Unsupported master data type."))

    doctype, label_field = config

    require_permission(doctype)

    search = normalize_text(search, "search")

    start = normalize_integer(
        start, "offset", 0, 100000
    )

    page_size = normalize_integer(
        page_size, "page size", 1, 100
    )

    readable = require_fields(
        doctype,
        ["name", label_field],
        "read",
    )

    fields = ["name", label_field]

    include_party_type = (
        master_type == "party"
        and "party_type" in readable
    )

    if include_party_type:
        fields.append("party_type")

    filters = []

    if search:
        if any(char in search for char in ("%", "_", chr(92))):
            frappe.throw(
                _("Search contains unsupported characters.")
            )

        filters.append([
            label_field,
            "like",
            "%" + search + "%",
        ])

    rows = frappe.get_list(
        doctype,
        filters=filters,
        fields=fields,
        order_by=f"{label_field} asc, name asc",
        limit_start=start,
        limit_page_length=page_size + 1,
    )

    options = []

    for row in rows[:page_size]:
        option = {
            "value": row["name"],
            "label": row[label_field],
        }

        if include_party_type:
            option["party_type"] = row["party_type"]

        options.append(option)

    return {
        "master_type": master_type,
        "options": options,
        "start": start,
        "page_size": page_size,
        "has_more": len(rows) > page_size,
    }

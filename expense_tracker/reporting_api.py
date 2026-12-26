"""Permission-aware financial reporting API."""

import frappe
from frappe import _

from expense_tracker.field_permissions import (
    require_fields,
)

from expense_tracker.reporting_engine import (
    calculate_summary,
    parse_date,
)


@frappe.whitelist(methods=["GET"])
def get_financial_summary(
    from_date,
    to_date,
    income_category=None,
    expense_category=None,
):
    """Return settled transaction summaries for permitted records."""

    if frappe.session.user == "Guest":
        frappe.throw(
            _("Authentication required."),
            frappe.PermissionError,
        )

    for doctype in ("Income Entry", "Expense Entry"):
        for permission in ("read", "report"):
            if not frappe.has_permission(doctype, permission):
                frappe.throw(
                    _("Financial reporting permission required."),
                    frappe.PermissionError,
                )

    try:
        start = parse_date(from_date)
        end = parse_date(to_date)
    except ValueError as error:
        frappe.throw(_(str(error)))

    if start > end:
        frappe.throw(_("Invalid date range."))

    if (end - start).days > 366:
        frappe.throw(_("Select a date range of up to 367 days."))

    def normalize_category(value):
        if value is None or value == "":
            return None

        if not isinstance(value, str) or not value.strip():
            frappe.throw(_("Invalid category filter."))

        return value.strip()

    income_category = normalize_category(income_category)
    expense_category = normalize_category(expense_category)

    # Authorize both financial datasets before querying either.
    for doctype, date_field, category_field in (
        ("Income Entry", "income_date", "income_category"),
        ("Expense Entry", "expense_date", "expense_category"),
    ):
        require_fields(
            doctype,
            {
                "name",
                date_field,
                category_field,
                "amount",
                "status",
            },
            "read",
        )

    currency = frappe.db.get_default("currency")

    if not currency:
        frappe.throw(_("Default currency is not configured."))

    def get_transactions(
        doctype, date_field, category_field, status, category
    ):
        filters = {
            date_field: [
                "between",
                [start.isoformat(), end.isoformat()],
            ],
            "status": status,
        }

        if category is not None:
            filters[category_field] = category

        rows = frappe.get_list(
            doctype,
            filters=filters,
            fields=[
                date_field,
                category_field,
                "amount",
                "status",
            ],
            order_by="name asc",
            limit_page_length=10001,
        )

        if len(rows) > 10000:
            frappe.throw(
                _("Too many transactions. Select a shorter date range.")
            )

        return rows

    income_rows = get_transactions(
        "Income Entry",
        "income_date",
        "income_category",
        "Received",
        income_category,
    )

    expense_rows = get_transactions(
        "Expense Entry",
        "expense_date",
        "expense_category",
        "Paid",
        expense_category,
    )

    try:
        result = calculate_summary(
            income_rows,
            expense_rows,
            start,
            end,
        )
    except ValueError:
        frappe.throw(
            _("Invalid transaction data. Review the selected records.")
        )

    result["currency"] = currency
    result["income_category"] = income_category
    result["expense_category"] = expense_category

    return result

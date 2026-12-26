"""Provision application-specific financial roles."""

import frappe


FINANCIAL_ROLES = (
    "Expense Tracker Manager",
    "Expense Tracker User",
    "Expense Tracker Viewer",
)


def ensure_financial_roles():
    """Create missing roles without modifying existing roles."""

    created = []
    existing = []

    for role_name in FINANCIAL_ROLES:
        if frappe.db.exists("Role", role_name):
            existing.append(role_name)
            continue

        role = frappe.get_doc({
            "doctype": "Role",
            "role_name": role_name,
            "desk_access": 1,
            "disabled": 0,
            "is_custom": 0,
        })

        role.insert(ignore_permissions=True)
        created.append(role_name)

    return {
        "created": created,
        "existing": existing,
    }

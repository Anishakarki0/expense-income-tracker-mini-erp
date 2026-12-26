"""Permission-aware financial transaction change history."""

import json

import frappe
from frappe import _
from frappe.model import get_permitted_fields

from expense_tracker.transaction_api import (
    get_transaction_config,
    require_permission,
    normalize_text,
    normalize_integer,
)


@frappe.whitelist(methods=["GET"])
def get_transaction_history(
    transaction_type,
    name,
    start=0,
    page_size=20,
):
    """Return permitted transaction changes in newest-first order."""

    doctype, rules = get_transaction_config(
        transaction_type
    )

    require_permission(doctype, "read")

    name = normalize_text(name, "transaction ID")

    if not name:
        frappe.throw(_("Transaction ID is required."))

    start = normalize_integer(
        start, "offset", 0, 100000
    )

    page_size = normalize_integer(
        page_size, "page size", 1, 100
    )

    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")

    allowed_fields = {
        rules["date_field"],
        rules["category_field"],
        "amount",
        "payment_method",
        "party",
        "reference_no",
        "remarks",
        "status",
    }

    permitted_fields = set(
        get_permitted_fields(
            doctype,
            user=frappe.session.user,
            permission_type="read",
            ignore_virtual=True,
        )
    )

    visible_fields = allowed_fields & permitted_fields

    meta = frappe.get_meta(doctype)

    versions = frappe.get_all(
        "Version",
        filters={
            "ref_doctype": doctype,
            "docname": doc.name,
        },
        fields=[
            "name",
            "owner",
            "creation",
            "data",
        ],
        order_by="creation desc, name desc",
        limit_start=start,
        limit_page_length=page_size + 1,
    )

    history = []

    for version in versions[:page_size]:
        try:
            data = json.loads(version.data or "{}")
        except (ValueError, TypeError):
            continue

        if not isinstance(data, dict):
            continue

        raw_changes = data.get("changed", [])

        if not isinstance(raw_changes, list):
            continue

        changes = []

        for change in raw_changes:
            if not isinstance(change, (list, tuple)):
                continue

            if len(change) != 3:
                continue

            fieldname, old_value, new_value = change

            if not isinstance(fieldname, str):
                continue

            if fieldname not in visible_fields:
                continue

            field = meta.get_field(fieldname)

            if not field:
                continue

            changes.append({
                "fieldname": fieldname,
                "label": _(field.label or fieldname),
                "old_value": old_value,
                "new_value": new_value,
            })

        if not changes:
            continue

        event_type = (
            "status_changed"
            if any(
                change["fieldname"] == "status"
                for change in changes
            )
            else "updated"
        )

        history.append({
            "id": version.name,
            "event_type": event_type,
            "changed_by": version.owner,
            "changed_at": str(version.creation),
            "changes": changes,
        })

    return {
        "transaction_type": transaction_type,
        "name": doc.name,
        "created_at": str(doc.creation),
        "created_by": (
            doc.created_by_user
            if "created_by_user" in permitted_fields
            else None
        ),
        "history": history,
        "start": start,
        "page_size": page_size,
        "has_more": len(versions) > page_size,
        "next_start": (
            start + page_size
            if len(versions) > page_size
            else None
        ),
    }

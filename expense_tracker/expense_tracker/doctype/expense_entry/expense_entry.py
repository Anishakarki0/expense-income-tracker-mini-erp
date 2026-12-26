# Copyright (c) 2026, Anisha Karki  and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
from expense_tracker.transaction_validation import (
    validate_transaction,
    validate_transaction_deletion,
)


class ExpenseEntry(Document):
    def validate(self):
        validate_transaction(self)

    def on_trash(self):
        validate_transaction_deletion(self)

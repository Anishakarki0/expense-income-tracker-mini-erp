# Copyright (c) 2026, Anisha Karki  and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
from expense_tracker.transaction_validation import validate_transaction


class IncomeEntry(Document):
    def validate(self):
        validate_transaction(self)

"""Financial summary calculations for Expense Tracker."""

from datetime import date
from decimal import Decimal, InvalidOperation


def parse_date(value):
    """Validate a Gregorian calendar date."""

    if type(value) is date:
        return value

    if not isinstance(value, str):
        raise ValueError("Date must use YYYY-MM-DD format.")

    try:
        result = date.fromisoformat(value)
    except ValueError:
        raise ValueError("Invalid date.") from None

    if result.isoformat() != value:
        raise ValueError("Date must use YYYY-MM-DD format.")

    return result


def parse_amount(value):
    """Convert a transaction amount without float arithmetic."""

    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid transaction amount.") from None

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Amount must be positive and finite.")

    return amount


def calculate_summary(
    income_rows,
    expense_rows,
    from_date,
    to_date,
    income_category=None,
    expense_category=None,
):
    """Calculate settled cash flow for a selected date range."""

    start = parse_date(from_date)
    end = parse_date(to_date)

    if start > end:
        raise ValueError("Invalid date range.")

    total_income = Decimal("0")
    total_expense = Decimal("0")

    income_count = 0
    expense_count = 0

    monthly = {}

    for rows, date_field, category_field, category, status, kind in (
        (
            income_rows,
            "income_date",
            "income_category",
            income_category,
            "Received",
            "income",
        ),
        (
            expense_rows,
            "expense_date",
            "expense_category",
            expense_category,
            "Paid",
            "expense",
        ),
    ):
        for row in rows:
            if row.get("status") != status:
                continue

            transaction_date = parse_date(row.get(date_field))

            if not start <= transaction_date <= end:
                continue

            if category and row.get(category_field) != category:
                continue

            amount = parse_amount(row.get("amount"))

            month = transaction_date.strftime("%Y-%m")

            bucket = monthly.setdefault(
                month,
                {
                    "income": Decimal("0"),
                    "expense": Decimal("0"),
                },
            )

            bucket[kind] += amount

            if kind == "income":
                total_income += amount
                income_count += 1
            else:
                total_expense += amount
                expense_count += 1

    monthly_summary = []

    for month, values in sorted(monthly.items()):
        monthly_summary.append({
            "month": month,
            "total_income": str(values["income"]),
            "total_expense": str(values["expense"]),
            "net_cash_flow": str(
                values["income"] - values["expense"]
            ),
        })

    return {
        "from_date": start.isoformat(),
        "to_date": end.isoformat(),
        "total_income": str(total_income),
        "total_expense": str(total_expense),
        "net_cash_flow": str(total_income - total_expense),
        "income_count": income_count,
        "expense_count": expense_count,
        "monthly_summary": monthly_summary,
    }

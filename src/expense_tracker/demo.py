"""Fake data for demos and screenshots, so real records never appear in them."""

from expense_tracker.storage import Storage

MONTHS = ("2026-09", "2026-10", "2026-11")

# (day, amount, category, subcategory, merchant)
MONTHLY = [
    ("01", "18000", "Rent", "House Rent", "Example Homes"),
    ("02", "10000", "Family Support", "Monthly Support", "Mother"),
    ("05", "3200", "Loans & EMIs", "Two-wheeler Loan", "Demo Finance"),
    ("06", "649", "Subscriptions", "Streaming", "Test Stream"),
    ("08", "2450", "Groceries", "Staples", "Sample Mart"),
    ("12", "380", "Food", "Food Delivery", "Demo Eats"),
    ("15", "1200", "Transport", "Fuel", "Sample Fuels"),
    ("18", "1890", "Utilities", "Electricity", "Demo Power"),
    ("21", "560", "Food", "Dining Out", "Demo Cafe"),
    ("24", "1675", "Groceries", "Fruits & Vegetables", "Sample Mart"),
]


def load_demo_data(storage: Storage) -> dict:
    """Three months of believable spending and income, with arrears paying for interiors."""
    expenses = incomes = 0
    for month in MONTHS:
        storage.add_income("85000", "Salary", f"{month}-01", source="Demo Employer")
        incomes += 1
        for day, amount, category, subcategory, merchant in MONTHLY:
            storage.add_expense(amount, merchant, category, f"{month}-{day}", subcategory=subcategory)
            expenses += 1

    arrear = storage.add_income(
        "60000", "Arrear", "2026-11-01", source="Demo Employer", period_start="2026-04", period_end="2026-10"
    )["income"]
    storage.add_expense(
        "25000", "Mother", "Home", "2026-11-10", subcategory="Interiors",
        note="New flat interiors", funded_by_income_id=arrear["id"],
    )
    storage.add_expense("4999", "Demo Electronics", "Shopping", "2026-10-26", subcategory="Electronics")
    return {"expenses": expenses + 2, "income": incomes + 1}

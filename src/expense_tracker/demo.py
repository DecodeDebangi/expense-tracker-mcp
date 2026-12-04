"""Fake data for demos and screenshots, so real records never appear in them."""

from expense_tracker.storage import Storage

MONTHS = ("2026-09", "2026-10", "2026-11")

# (day, amount, category, subcategory, merchant): everyday spending most people have.
MONTHLY = [
    ("01", "18000", "Rent", "House Rent", "Example Homes"),
    ("03", "3200", "Loans & EMIs", "Two-wheeler Loan", "Demo Finance"),
    ("06", "649", "Subscriptions", "Streaming", "Test Stream"),
    ("08", "2450", "Groceries", "Staples", "Sample Mart"),
    ("12", "380", "Food", "Food Delivery", "Demo Eats"),
    ("15", "1200", "Transport", "Fuel", "Sample Fuels"),
    ("18", "1890", "Utilities", "Electricity", "Demo Power"),
    ("20", "799", "Utilities", "Internet", "Demo Broadband"),
    ("21", "560", "Food", "Dining Out", "Demo Cafe"),
    ("24", "1675", "Groceries", "Fruits & Vegetables", "Sample Mart"),
]


def load_demo_data(storage: Storage) -> dict:
    """Three months of generic salary and spending, with a bonus that paid for a laptop."""
    expenses = incomes = 0
    for month in MONTHS:
        storage.add_income("85000", "Salary", f"{month}-01", source="Demo Employer")
        incomes += 1
        for day, amount, category, subcategory, merchant in MONTHLY:
            storage.add_expense(amount, merchant, category, f"{month}-{day}", subcategory=subcategory)
            expenses += 1

    bonus = storage.add_income("40000", "Bonus", "2026-11-01", source="Demo Employer")["income"]
    storage.add_expense(
        "30000", "Demo Electronics", "Shopping", "2026-11-10", subcategory="Electronics",
        note="New laptop", funded_by_income_id=bonus["id"],
    )
    storage.add_expense("1299", "Demo Apparel", "Shopping", "2026-10-26", subcategory="Clothing")
    return {"expenses": expenses + 2, "income": incomes + 1}

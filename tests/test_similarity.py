import pytest

from expense_tracker.similarity import is_similar


# The first two pairs are duplicates Claude actually created during a month of real use.
@pytest.mark.parametrize(
    ("new", "existing"),
    [
        ("Loan EMI", "Loans & EMIs"),
        ("Home & Interiors", "Home"),
        ("EMIs and Loans", "Loans & EMIs"),
        ("Groceris", "Groceries"),
        ("Two Wheeler Loan", "Two-wheeler Loan"),
        ("Fuel", "Fuel"),
        ("Arrears", "Arrear"),
        ("Travel Insurance", "Travel"),
        ("medical", "Medical"),
    ],
)
def test_likely_duplicates_are_caught(new: str, existing: str) -> None:
    assert is_similar(new, existing)


@pytest.mark.parametrize(
    ("new", "existing"),
    [
        ("Credit Bills", "Bills Paid"),
        ("Credit Bills", "Credit Card EMI"),
        ("Pets", "Rent"),
        ("Rental Income", "Extra Income"),
        ("Food", "Fuel"),
        ("Gym", "Games"),
        ("&", "Home"),
    ],
)
def test_different_names_are_left_alone(new: str, existing: str) -> None:
    assert not is_similar(new, existing)

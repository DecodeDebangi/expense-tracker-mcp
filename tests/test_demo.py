from pathlib import Path

from expense_tracker import admin
from expense_tracker.config import Settings
from expense_tracker.demo import load_demo_data
from expense_tracker.storage import Storage


def test_demo_data_is_consistent(storage: Storage) -> None:
    assert load_demo_data(storage) == {"expenses": 32, "income": 4}
    totals = storage.summarize_income()["totals"][0]
    assert (totals["regular_minor"], totals["one_off_minor"]) == (25500000, 4000000)
    bonus = storage.list_income(income_type="Bonus")["income"][0]
    assert bonus["remaining"] == "10000.00"
    months = storage.summarize(group_by="month")["groups"]
    assert [(g["key"], g["total_minor"]) for g in months] == [
        ("2026-09", 3080300), ("2026-10", 3210200), ("2026-11", 6080300),
    ]
    assert all(e["subcategory"] for e in storage.list_expenses(limit=500)["expenses"])


def test_demo_command_never_touches_an_existing_database(storage: Storage, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("EXPENSE_DB_PATH", str(storage.settings.db_path))
    assert admin.main(["demo-data", "--db", str(storage.settings.db_path)]) == 1
    assert storage.list_expenses()["total"] == 0

    demo_db = tmp_path / "demo" / "demo.db"
    assert admin.main(["demo-data", "--db", str(demo_db)]) == 0
    assert Storage(Settings(db_path=demo_db)).list_expenses()["total"] == 32
    assert admin.main(["demo-data", "--db", str(demo_db)]) == 1

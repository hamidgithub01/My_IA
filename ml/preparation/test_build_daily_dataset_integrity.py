import math
from datetime import date

from ml.preparation import preparation


def test_financial_values_distinguish_registered_and_unregistered_days(
    monkeypatch,
):
    registered_date = date(2026, 1, 1)
    unregistered_date = date(2026, 1, 2)

    monkeypatch.setattr(
        preparation,
        "prepare_days",
        lambda: [{"Date": registered_date}],
    )

    monkeypatch.setattr(
        preparation,
        "prepare_events",
        lambda: [{"Date": unregistered_date}],
    )

    empty_sources = [
        "prepare_expenses",
        "prepare_income",
        "prepare_health_records",
        "prepare_activities",
        "prepare_sleep",
        "prepare_travel",
        "prepare_plans",
        "prepare_recurring",
    ]

    for source in empty_sources:
        monkeypatch.setattr(
            preparation,
            source,
            lambda: [],
        )

    empty_aggregates = [
        "aggregate_expenses_by_date",
        "aggregate_income_by_date",
        "aggregate_events_by_date",
        "aggregate_health_by_date",
        "aggregate_activities_by_date",
        "aggregate_sleep_by_date",
        "aggregate_plans_by_date",
        "expand_plans_by_date",
        "aggregate_recurring_by_date",
    ]

    for aggregate in empty_aggregates:
        monkeypatch.setattr(
            preparation,
            aggregate,
            lambda *args: {},
        )

    dataset = preparation.build_daily_dataset()

    rows = {
        row["Date"]: row
        for row in dataset
    }

    registered = rows[registered_date]
    unregistered = rows[unregistered_date]

    assert registered["Has_Day_Record"] is True
    assert registered["Expense_Total"] == 0.0
    assert registered["Expense_Count"] == 0
    assert registered["Income_Total"] == 0.0
    assert registered["Income_Count"] == 0

    assert unregistered["Has_Day_Record"] is False
    assert math.isnan(unregistered["Expense_Total"])
    assert math.isnan(unregistered["Expense_Count"])
    assert math.isnan(unregistered["Income_Total"])
    assert math.isnan(unregistered["Income_Count"])

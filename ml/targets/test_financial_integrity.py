import math

from ml.targets.financial import create_financial_targets


def test_registered_day_without_transactions_produces_real_zeros():
    result = create_financial_targets(
        future_rows=[{
            "Has_Day_Record": True,
            "Expense_Total": 0.0,
            "Income_Total": 0.0,
        }],
        horizon_name="1D",
    )

    assert result["Target_Expense_Total_1D"] == 0.0
    assert result["Target_Income_Total_1D"] == 0.0
    assert result["Target_Balance_1D"] == 0.0
    assert result["Target_Expense_Days_1D"] == 0
    assert result["Target_Income_Days_1D"] == 0


def test_unregistered_day_produces_unknown_financial_targets():
    result = create_financial_targets(
        future_rows=[{
            "Has_Day_Record": False,
            "Expense_Total": float("nan"),
            "Income_Total": float("nan"),
        }],
        horizon_name="1D",
    )

    assert math.isnan(result["Target_Expense_Total_1D"])
    assert math.isnan(result["Target_Income_Total_1D"])
    assert math.isnan(result["Target_Balance_1D"])
    assert math.isnan(result["Target_Expense_Days_1D"])
    assert math.isnan(result["Target_Income_Days_1D"])


def test_unknown_financial_values_do_not_become_zero_activity_days():
    result = create_financial_targets(
        future_rows=[{
            "Has_Day_Record": True,
            "Expense_Total": float("nan"),
            "Income_Total": float("nan"),
        }],
        horizon_name="1D",
    )

    assert math.isnan(result["Target_Expense_Total_1D"])
    assert math.isnan(result["Target_Income_Total_1D"])
    assert math.isnan(result["Target_Balance_1D"])
    assert math.isnan(result["Target_Expense_Days_1D"])
    assert math.isnan(result["Target_Income_Days_1D"])


def test_period_with_unknown_financial_value_preserves_unknown_counts():
    future_rows = [
        {
            "Has_Day_Record": True,
            "Expense_Total": 100.0,
            "Income_Total": 200.0,
        },
        {
            "Has_Day_Record": True,
            "Expense_Total": float("nan"),
            "Income_Total": float("nan"),
        },
    ]

    result = create_financial_targets(
        future_rows=future_rows,
        horizon_name="8_15D",
    )

    assert math.isnan(result["Target_Expense_Total_8_15D"])
    assert math.isnan(result["Target_Income_Total_8_15D"])
    assert math.isnan(result["Target_Balance_8_15D"])
    assert math.isnan(result["Target_Expense_Days_8_15D"])
    assert math.isnan(result["Target_Income_Days_8_15D"])
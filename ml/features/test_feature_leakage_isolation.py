from copy import deepcopy
from datetime import date
import math
from ml.features.build import (
    build_feature_row,
    get_feature_names,
)


def test_feature_generation_is_independent_of_target_outcomes():
    target_date = date(2026, 1, 10)

    previous_rows = [
        {
            "Date": date(2026, 1, 3),
            "Has_Day_Record": True,
            "Expense_Total": 120.0,
            "Income_Total": 500.0,
            "Event_Count": 2,
            "Health_Record_Count": 1,
            "Max_Health_Severity": 2.0,
            "Avg_Energy_Level": 7.0,
            "Activity_Count": 2,
            "Activity_Duration_Minutes": 60.0,
            "Activity_Cost": 15.0,
            "Sleep_Duration_Minutes": 420.0,
            "Avg_Sleep_Quality": 8.0,
            "Total_Awakenings": 1,
            "Stress_Level": 3.0,
            "Sleep_Hours": 7.0,
            "Social_Activity": "moderate",
            "Day_Type": "weekend",
            "Work_Status": "off",
            "Health_Impact": "none",
            "Travel": "no",
            "Special_Event": "",
            "Location": "",
        },
        {
            "Date": date(2026, 1, 9),
            "Has_Day_Record": True,
            "Expense_Total": 80.0,
            "Income_Total": 200.0,
            "Event_Count": 1,
            "Health_Record_Count": 0,
            "Max_Health_Severity": 0.0,
            "Avg_Energy_Level": 8.0,
            "Activity_Count": 1,
            "Activity_Duration_Minutes": 30.0,
            "Activity_Cost": 5.0,
            "Sleep_Duration_Minutes": 450.0,
            "Avg_Sleep_Quality": 9.0,
            "Total_Awakenings": 0,
            "Stress_Level": 2.0,
            "Sleep_Hours": 7.5,
            "Social_Activity": "low",
            "Day_Type": "workday",
            "Work_Status": "working",
            "Health_Impact": "none",
            "Travel": "no",
            "Special_Event": "",
            "Location": "",
        },
        # Deliberately include a future row.
        # It must not influence target features.
        {
            "Date": date(2026, 1, 11),
            "Has_Day_Record": True,
            "Expense_Total": 99999.0,
            "Income_Total": 99999.0,
            "Event_Count": 999,
            "Health_Record_Count": 999,
            "Max_Health_Severity": 999.0,
            "Avg_Energy_Level": 999.0,
            "Activity_Count": 999,
            "Activity_Duration_Minutes": 999.0,
            "Activity_Cost": 999.0,
            "Sleep_Duration_Minutes": 999.0,
            "Avg_Sleep_Quality": 999.0,
            "Total_Awakenings": 999,
            "Stress_Level": 999.0,
            "Sleep_Hours": 999.0,
            "Social_Activity": "high",
            "Day_Type": "holiday",
            "Work_Status": "leave",
            "Health_Impact": "high",
            "Travel": "yes",
            "Special_Event": "future",
            "Location": "future",
        },
    ]

    target_row = {
        "Date": target_date,
        "Has_Day_Record": True,

        # Actual outcomes must not affect features.
        "Expense_Total": 150.0,
        "Expense_Count": 3,
        "Income_Total": 700.0,
        "Income_Count": 2,
        "Event_Count": 4,
        "Health_Record_Count": 2,
        "Max_Health_Severity": 3.0,
        "Avg_Energy_Level": 5.0,
        "Activity_Count": 3,
        "Activity_Duration_Minutes": 90.0,
        "Activity_Cost": 25.0,
        "Sleep_Record_Count": 1,
        "Sleep_Duration_Minutes": 360.0,
        "Avg_Sleep_Quality": 6.0,
        "Total_Awakenings": 3,
        "Stress_Level": 8.0,
        "Sleep_Hours": 6.0,
        "Social_Activity": "high",
        "Work_Status": "off",
        "Travel": "yes",
        "Special_Event": "target event",
        "Location": "target location",
        "Health_Impact": "high",
        "Day_Type": "holiday",

        # Information known in advance is allowed.
        "Plan_Count": 2,
        "Plan_Expected_Cost": 250.0,
        "Plan_Duration_Days": 1.0,
        "High_Importance_Plan_Count": 1,
        "Recurring_Count": 3,
        "Recurring_Amount": 400.0,
        "Recurring_Expense_Amount": 300.0,
        "Recurring_Income_Amount": 100.0,
        "Fixed_Recurring_Amount": 350.0,
    }

    original_features = build_feature_row(
        target_row,
        previous_rows,
    )

    poisoned_target = deepcopy(target_row)

    forbidden_fields = [
        "Expense_Total",
        "Expense_Count",
        "Income_Total",
        "Income_Count",
        "Event_Count",
        "Health_Record_Count",
        "Max_Health_Severity",
        "Avg_Energy_Level",
        "Activity_Count",
        "Activity_Duration_Minutes",
        "Activity_Cost",
        "Sleep_Record_Count",
        "Sleep_Duration_Minutes",
        "Avg_Sleep_Quality",
        "Total_Awakenings",
        "Stress_Level",
        "Sleep_Hours",
        "Social_Activity",
        "Work_Status",
        "Travel",
        "Special_Event",
        "Location",
        "Health_Impact",
        "Day_Type",
    ]

    for field in forbidden_fields:
        poisoned_target[field] = 987654.0

    poisoned_features = build_feature_row(
        poisoned_target,
        previous_rows,
    )

    assert original_features.keys() == poisoned_features.keys()

for key in original_features:
    original_value = original_features[key]
    poisoned_value = poisoned_features[key]

    if (
        isinstance(original_value, float)
        and math.isnan(original_value)
    ):
        assert (
            isinstance(poisoned_value, float)
            and math.isnan(poisoned_value)
        ), key
    else:
        assert original_value == poisoned_value, key

    assert original_features["Known_Plan_Count"] == 2
    assert original_features["Known_Plan_Expected_Cost"] == 250.0
    assert original_features["Known_Recurring_Count"] == 3
    assert original_features["Known_Recurring_Expense_Amount"] == 300.0
    assert original_features["Known_Recurring_Income_Amount"] == 100.0

    feature_names = get_feature_names([
        {
            "Date": target_date,
            **original_features,
            "Target_Expense_Total": 150.0,
        }
    ])

    assert "Date" not in feature_names
    assert not any(
        name.startswith("Target_")
        for name in feature_names
    )
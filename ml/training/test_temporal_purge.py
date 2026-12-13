
from datetime import date, timedelta

from ml.training import dataset as training_dataset


def test_prepare_model_dataset_purges_overlapping_training_targets(
    monkeypatch,
):
    target_name = "Target_Expense_Total_1D"
    start_date = date(2026, 1, 1)

    feature_rows = []
    target_rows = []

    for index in range(10):
        current_date = start_date + timedelta(days=index)

        feature_rows.append({
            "Date": current_date,
            "Feature_Value": float(index),
        })

        target_rows.append({
            "Date": current_date,
            target_name: float(100 + index),
        })

    monkeypatch.setattr(
        training_dataset,
        "get_target_names",
        lambda: [target_name],
    )

    monkeypatch.setattr(
        training_dataset,
        "build_feature_dataset",
        lambda: feature_rows,
    )

    monkeypatch.setattr(
        training_dataset,
        "build_target_dataset",
        lambda: target_rows,
    )

    result = training_dataset.prepare_model_dataset(
        target_name=target_name,
    )

    report = result["validation_report"]

    test_start_date = start_date + timedelta(days=8)

    # The chronological split has 8 candidates and 2 test rows.
    assert report["training_candidate_rows"] == 8
    assert report["test_rows"] == 2
    assert report["test_start_date"] == test_start_date

    # The January 8 target ends on January 9,
    # exactly when the test period begins, so it must be purged.
    assert report["purged_training_rows"] == 1
    assert report["training_rows"] == 7

    # Every retained training target must end before testing.
    assert all(
        row["Target_End_Date"] < test_start_date
        for row in result["training_data"]
    )

    # The January 8 overlapping row must not remain in training.
    assert all(
        row["Date"] != start_date + timedelta(days=7)
        for row in result["training_data"]
    )

    # Test rows must remain intact.
    assert [
        row["Date"]
        for row in result["test_data"]
    ] == [
        start_date + timedelta(days=8),
        start_date + timedelta(days=9),
    ]

    assert result["X_all"] and len(result["X_all"]) == 10
    assert len(result["y_all"]) == 10

    # Target end dates must not become model input features.
    assert "Target_End_Date" not in result["feature_names"]

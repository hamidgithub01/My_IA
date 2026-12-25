
from database.queries import (
    get_all_travel,
    get_travel_by_id,
    get_travel_by_date,
    add_travel as query_add_travel,
    update_travel as query_update_travel,
    delete_travel as query_delete_travel,
    get_tracked_travel_dates_in_range,
)

from services.data.daily_tracking import start_review


# =========================================================
# TRAVEL
# =========================================================

def get_travel():
    return get_all_travel()

def get_travel_date(date):
    return get_travel_by_date(date)

def get_travel_record(travel_id):
    return get_travel_by_id(travel_id)

def _get_date_key(value):
    if hasattr(value, "isoformat"):
        return value.isoformat()

    return str(value)


def reopen_travel_dates(start_date, end_date=None):
    dates = get_tracked_travel_dates_in_range(
        start_date,
        end_date,
    )

    dates_by_key = {
        _get_date_key(date): date
        for date in dates
    }

    dates_by_key[_get_date_key(start_date)] = start_date

    for date_key in sorted(dates_by_key):
        start_review(
            dates_by_key[date_key],
            "travel",
        )


def add_travel(
    start_date,
    end_date,
    destination,
    purpose,
    transport,
    planned,
    actual,
    expected_cost,
    actual_cost,
    notes,
):
    query_add_travel(
        start_date,
        end_date,
        destination,
        purpose,
        transport,
        planned,
        actual,
        expected_cost,
        actual_cost,
        notes,
    )

    reopen_travel_dates(
        start_date,
        end_date,
    )


def update_travel(
    travel_id,
    start_date,
    end_date,
    destination,
    purpose,
    transport,
    planned,
    actual,
    expected_cost,
    actual_cost,
    notes,
):
    old_travel = get_travel_record(travel_id)

    query_update_travel(
        travel_id,
        start_date,
        end_date,
        destination,
        purpose,
        transport,
        planned,
        actual,
        expected_cost,
        actual_cost,
        notes,
    )

    if old_travel:
        reopen_travel_dates(
            old_travel["Start_Date"],
            old_travel["End_Date"],
        )

    reopen_travel_dates(
        start_date,
        end_date,
    )


def delete_travel(travel_id):
    travel_record = get_travel_record(travel_id)

    query_delete_travel(travel_id)

    if travel_record:
        reopen_travel_dates(
            travel_record["Start_Date"],
            travel_record["End_Date"],
        )

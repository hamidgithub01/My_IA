
from database.queries import (
    get_all_activities,
    get_activity_by_id,
    get_activities_by_date,
    add_activity as query_add_activity,
    update_activity as query_update_activity,
    delete_activity as query_delete_activity,
)

from services.data.daily_tracking import start_review


# =========================================================
# ACTIVITIES
# =========================================================

def get_activities():
    return get_all_activities()

def get_activities_date(date):
    return get_activities_by_date(date)

def get_activity(activity_id):
    return get_activity_by_id(activity_id)


def add_activity(
    date,
    activity_type,
    duration_minutes,
    planned,
    actual,
    location,
    cost,
    people_count,
    notes,
):
    result = query_add_activity(
        date,
        activity_type,
        duration_minutes,
        planned,
        actual,
        location,
        cost,
        people_count,
        notes,
    )

    start_review(date, "activities")

    return result


def update_activity(
    activity_id,
    date,
    activity_type,
    duration_minutes,
    planned,
    actual,
    location,
    cost,
    people_count,
    notes,
):
    old_activity = get_activity(activity_id)

    result = query_update_activity(
        activity_id,
        date,
        activity_type,
        duration_minutes,
        planned,
        actual,
        location,
        cost,
        people_count,
        notes,
    )

    if old_activity:
        start_review(
            old_activity["Date"],
            "activities",
        )

    start_review(date, "activities")

    return result


def delete_activity(activity_id):
    activity = get_activity(activity_id)

    result = query_delete_activity(activity_id)

    if activity:
        start_review(
            activity["Date"],
            "activities",
        )

    return result

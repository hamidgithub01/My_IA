
from database.queries import (
    get_daily_tracking_status_by_date,
    upsert_daily_tracking_status,
)


# =========================================================
# DAILY TRACKING CONFIGURATION
# =========================================================

SECTIONS = (
    "days",
    "expenses",
    "income",
    "health",
    "sleep",
    "activities",
    "events",
    "travel",
)

REVIEW_STATUSES = (
    "NOT_STARTED",
    "IN_PROGRESS",
    "REVIEWED",
    "CONFIRMED_NONE",
    "NOT_REQUIRED",
)

CONFIRM_NONE_SECTIONS = {
    "expenses",
    "income",
}


# =========================================================
# VALIDATION
# =========================================================

def validate_section(section_key):
    if section_key not in SECTIONS:
        raise ValueError(
            f"Invalid tracking section: {section_key}"
        )


def validate_status(review_status):
    if review_status not in REVIEW_STATUSES:
        raise ValueError(
            f"Invalid review status: {review_status}"
        )


def validate_date(date):
    if date is None or not str(date).strip():
        raise ValueError("A valid date is required.")


# =========================================================
# DAILY TRACKING
# =========================================================

def get_daily_tracking_status(date):
    validate_date(date)

    records = get_daily_tracking_status_by_date(date)

    statuses = {
        section: "NOT_STARTED"
        for section in SECTIONS
    }

    for record in records:
        section_key = record["Section_Key"]
        review_status = record["Review_Status"]

        validate_section(section_key)
        validate_status(review_status)

        statuses[section_key] = review_status

    return statuses


def set_review_status(
    date,
    section_key,
    review_status,
):
    validate_date(date)
    validate_section(section_key)
    validate_status(review_status)

    if (
        review_status == "CONFIRMED_NONE"
        and section_key not in CONFIRM_NONE_SECTIONS
    ):
        raise ValueError(
            "CONFIRMED_NONE is only allowed "
            "for expenses and income."
        )

    upsert_daily_tracking_status(
        date,
        section_key,
        review_status,
    )


def start_review(date, section_key):
    set_review_status(
        date,
        section_key,
        "IN_PROGRESS",
    )


def complete_review(date, section_key):
    set_review_status(
        date,
        section_key,
        "REVIEWED",
    )


def confirm_none(date, section_key):
    if section_key not in CONFIRM_NONE_SECTIONS:
        raise ValueError(
            "Only expenses and income can be "
            "confirmed as having no records."
        )

    set_review_status(
        date,
        section_key,
        "CONFIRMED_NONE",
    )


def mark_not_required(date, section_key):
    set_review_status(
        date,
        section_key,
        "NOT_REQUIRED",
    )

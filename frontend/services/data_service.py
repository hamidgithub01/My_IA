
from database.queries import (
    get_all_table_counts,
    get_table_explorer_data,
)

PERSONAL_DATA_TABLES = (
    "days",
    "expenses",
    "income",
    "events",
    "budgets",
    "activities",
    "goals",
    "health_records",
    "plans",
    "recurring",
    "travel",
    "sleep",
)

SYSTEM_TABLES = (
    "settings",
)

AI_RECORD_TABLES = (
    "model_history",
    "prediction_feedback",
)


def _sum_table_counts(counts, tables):
    return sum(
        counts.get(table, 0)
        for table in tables
    )


def load_data_page_data():
    """Load database record counts for the Data page."""

    counts = get_all_table_counts()

    personal_data_records = _sum_table_counts(
        counts,
        PERSONAL_DATA_TABLES,
    )

    system_records = _sum_table_counts(
        counts,
        SYSTEM_TABLES,
    )

    ai_records = _sum_table_counts(
        counts,
        AI_RECORD_TABLES,
    )

    return {
        "table_counts": counts,

        "total_records": sum(counts.values()),

        "personal_data_records": personal_data_records,
        "system_records": system_records,
        "ai_records": ai_records,

        "expenses": counts.get("expenses", 0),
        "income": counts.get("income", 0),
    }

# ==========================================================
# DATA EXPLORER
# ==========================================================

def load_table_explorer_data(
    table_name,
    page=1,
    page_size=25,
    search=None,
):
    """Load a paginated table view for the Data Explorer."""

    return get_table_explorer_data(
        table_name=table_name,
        page=page,
        page_size=page_size,
        search=search,
    )

from database.connection import get_connection


# ==========================================================
# VERIFIED DATA QUALITY RULES
# ==========================================================

ENUM_RULES = {
    "days": {
        "Day_Type": (
            "Workday",
            "Holiday",
            "Weekend",
        ),
        "Work_Status": (
            "Working",
            "Off",
            "Leave",
            "Vacation",
        ),

        "Health_Impact": ("None", "Low", "Moderate", "High"),
        
        "Travel": (
            "No",
            "Yes",
        ),
        "Special_Event": (
            "No",
            "Yes",
        ),
        "Social_Activity": (
            "Low",
            "Moderate",
            "Medium",
            "High",
        ),
    },
    "sleep": {
        "Continuity": (
            "Continuous",
            "Interrupted",
        ),
    },
}

NUMERIC_RULES = {
    "days": {
        "Stress_Level": (0, 10),
        "Sleep_Hours": (0, 24),
    },
}


# ==========================================================
# HELPERS
# ==========================================================

def _count_value(value):
    return int(value or 0)


def _build_enum_check(
    table,
    column,
    allowed_values,
):
    placeholders = ", ".join(
        ["%s"] * len(allowed_values)
    )

    query = f"""
        SELECT
            COUNT(*) AS inspected,
            COALESCE(
                SUM(
                    CASE
                        WHEN `{column}` IS NULL
                             OR TRIM(`{column}`) = ''
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS empty_count,
            COALESCE(
                SUM(
                    CASE
                        WHEN `{column}` IS NOT NULL
                             AND TRIM(`{column}`) <> ''
                             AND BINARY TRIM(`{column}`)
                                 NOT IN ({placeholders})
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS invalid_count
        FROM `{table}`
    """

    return query, allowed_values


def _build_numeric_check(
    table,
    column,
    minimum,
    maximum,
):
    query = f"""
        SELECT
            COUNT(*) AS inspected,
            COALESCE(
                SUM(
                    CASE
                        WHEN `{column}` IS NOT NULL
                             AND (
                                 `{column}` < %s
                                 OR `{column}` > %s
                             )
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS invalid_count
        FROM `{table}`
    """

    return query, (minimum, maximum)


# ==========================================================
# DATA QUALITY INSPECTION
# ==========================================================

def load_data_quality_report():
    """
    Inspect verified data quality rules.

    Uses one database connection for the complete inspection.
    Does not modify database records.
    """

    connection = None
    cursor = None

    report = {
        "status": "available",
        "tables": {},
        "checks": [],
        "total_inspected": 0,
        "total_issues": 0,
    }

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        for table, fields in ENUM_RULES.items():

            report["tables"].setdefault(
                table,
                {
                    "records": 0,
                    "issues": 0,
                },
            )

            for column, allowed_values in fields.items():

                query, params = _build_enum_check(
                    table,
                    column,
                    allowed_values,
                )

                cursor.execute(query, params)
                result = cursor.fetchone()

                inspected = _count_value(
                    result["inspected"]
                )

                empty_count = _count_value(
                    result.get("empty_count")
                )

                invalid_count = _count_value(
                    result.get("invalid_count")
                )

                issues = empty_count + invalid_count

                check = {
                    "table": table,
                    "column": column,
                    "type": "allowed_values",
                    "inspected": inspected,
                    "empty": empty_count,
                    "invalid": invalid_count,
                    "issues": issues,
                    "allowed_values": list(allowed_values),
                }

                report["checks"].append(check)

                report["tables"][table]["records"] = max(
                    report["tables"][table]["records"],
                    inspected,
                )

                report["tables"][table]["issues"] += issues

                report["total_inspected"] += inspected
                report["total_issues"] += issues

        for table, fields in NUMERIC_RULES.items():

            report["tables"].setdefault(
                table,
                {
                    "records": 0,
                    "issues": 0,
                },
            )

            for column, bounds in fields.items():

                minimum, maximum = bounds

                query, params = _build_numeric_check(
                    table,
                    column,
                    minimum,
                    maximum,
                )

                cursor.execute(query, params)
                result = cursor.fetchone()

                inspected = _count_value(
                    result["inspected"]
                )

                invalid_count = _count_value(
                    result["invalid_count"]
                )

                check = {
                    "table": table,
                    "column": column,
                    "type": "numeric_range",
                    "inspected": inspected,
                    "minimum": minimum,
                    "maximum": maximum,
                    "invalid": invalid_count,
                    "issues": invalid_count,
                }

                report["checks"].append(check)

                report["tables"][table]["records"] = max(
                    report["tables"][table]["records"],
                    inspected,
                )

                report["tables"][table]["issues"] += (
                    invalid_count
                )

                report["total_inspected"] += inspected
                report["total_issues"] += invalid_count

        return report

    except Exception:
        report["status"] = "error"
        raise

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()

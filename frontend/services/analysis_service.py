
from datetime import date

from services.analysis.financial import (
    get_financial_summary,
    get_financial_period_summary,
    get_financial_period_analysis,
    get_budget_status,
    get_budgets_missing_month_count,
    get_expenses_by_category,
    get_income_vs_expenses,
    get_expenses_by_month,
    get_average_daily_expense,
    get_expense_category_percentages,
    get_recent_income,
    get_recent_expenses,
)


# ==========================================================
# FINANCIAL ANALYSIS SERVICE
# ==========================================================

def get_analysis_data(
    selected_month=None,
    period_reference_date=None
):
    """
    Return all financial analysis data required by
    the Analysis page.

    Existing cumulative indicators remain unchanged.
    Monthly budget analysis uses the selected calendar month.
    """

    if selected_month is None:
        selected_month = date.today().replace(day=1)

    summary = get_financial_summary()

    income_vs_expenses = get_income_vs_expenses()

    expenses_by_category = get_expenses_by_category()

    expense_category_percentages = (
        get_expense_category_percentages()
    )

    expenses_by_month = get_expenses_by_month()

    budget_status = get_budget_status(
        selected_month=selected_month
    )

    financial_period = get_financial_period_summary(
        reference_date=period_reference_date
    )

    financial_period_analysis = (
        get_financial_period_analysis(
            reference_date=period_reference_date
        )
    )

    budgets_missing_month_count = (
        get_budgets_missing_month_count()
    )

    average_daily_expense = get_average_daily_expense()

    recent_income = get_recent_income()

    recent_expenses = get_recent_expenses()

    return {
        'summary': summary,
        'income_vs_expenses': income_vs_expenses,
        'expenses_by_category': expenses_by_category,
        'expense_category_percentages': expense_category_percentages,
        'expenses_by_month': expenses_by_month,
        'budget_status': budget_status,
        'financial_period': financial_period,
        'financial_period_analysis': financial_period_analysis,
        'budgets_missing_month_count': budgets_missing_month_count,
        'selected_month': selected_month,
        'average_daily_expense': average_daily_expense,
        'recent_income': recent_income,
        'recent_expenses': recent_expenses,
    }


# ==========================================================
# SUMMARY
# ==========================================================

def get_summary_data():
    return get_financial_summary()


# ==========================================================
# INCOME VS EXPENSES
# ==========================================================

def get_income_expense_data():
    return get_income_vs_expenses()


# ==========================================================
# CATEGORY ANALYSIS
# ==========================================================

def get_category_analysis():
    return {
        'totals': get_expenses_by_category(),
        'percentages': get_expense_category_percentages(),
    }


# ==========================================================
# MONTHLY ANALYSIS
# ==========================================================

def get_monthly_expense_data():
    return get_expenses_by_month()


# ==========================================================
# DAILY ANALYSIS
# ==========================================================

def get_daily_expense_average():
    return get_average_daily_expense()


# ==========================================================
# BUDGET ANALYSIS
# ==========================================================

def get_budget_analysis(selected_month=None):
    return get_budget_status(
        selected_month=selected_month
    )


def get_budgets_missing_month():
    return get_budgets_missing_month_count()


# ==========================================================
# RECENT ACTIVITY
# ==========================================================

def get_recent_activity():
    return {
        'income': get_recent_income(),
        'expenses': get_recent_expenses(),
    }


# ==========================================================
# PAGE DATA
# ==========================================================

def load_analysis_page_data(
    selected_month=None,
    period_reference_date=None
):
    return get_analysis_data(
        selected_month=selected_month,
        period_reference_date=period_reference_date
    )
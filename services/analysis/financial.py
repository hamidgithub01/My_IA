
from datetime import date, datetime, timedelta

from database.queries import (
    get_all_income,
    get_all_expenses,
    get_all_budgets,
)


def get_total_income():
    """
    Calculate total income from all income records.
    """

    income_records = get_all_income()

    return sum(
        float(record['Amount'])
        for record in income_records
        if record.get('Amount') is not None
    )


def get_total_expenses():
    """
    Calculate total expenses from all expense records.
    """

    expense_records = get_all_expenses()

    return sum(
        float(record['Amount'])
        for record in expense_records
        if record.get('Amount') is not None
    )


def get_balance():
    """
    Calculate current balance.

    Balance = Total Income - Total Expenses
    """

    total_income = get_total_income()
    total_expenses = get_total_expenses()

    return total_income - total_expenses


def get_total_budget_limits():
    """
    Calculate the sum of all budget limits.
    """

    budgets = get_all_budgets()

    return sum(
        float(budget['Limit'])
        for budget in budgets
        if budget.get('Limit') is not None
    )


def get_financial_summary():
    """
    Return the main financial indicators.
    """

    total_income = get_total_income()
    total_expenses = get_total_expenses()
    balance = total_income - total_expenses
    total_budget_limits = get_total_budget_limits()

    return {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': balance,
        'total_budget_limits': total_budget_limits,
    }

def get_financial_period_summary(reference_date=None):
    """
    Calculate income, expenses, and balance for the
    financial period running from the 22nd to the 21st.

    The period containing reference_date is selected.
    Both start and end dates are inclusive.
    """

    if reference_date is None:
        reference_date = date.today()

    if isinstance(reference_date, datetime):
        reference_date = reference_date.date()

    if not isinstance(reference_date, date):
        raise TypeError("reference_date must be a date.")

    if reference_date.day >= 22:
        start_year = reference_date.year
        start_month = reference_date.month
    else:
        if reference_date.month == 1:
            start_year = reference_date.year - 1
            start_month = 12
        else:
            start_year = reference_date.year
            start_month = reference_date.month - 1

    start_date = date(start_year, start_month, 22)

    if start_month == 12:
        end_date = date(start_year + 1, 1, 21)
    else:
        end_date = date(start_year, start_month + 1, 21)

    income_records = get_all_income()
    expense_records = get_all_expenses()

    total_income = sum(
        float(record['Amount'])
        for record in income_records
        if record.get('Amount') is not None
        and record.get('Date') is not None
        and start_date <= record['Date'] <= end_date
    )

    total_expenses = sum(
        float(record['Amount'])
        for record in expense_records
        if record.get('Amount') is not None
        and record.get('Date') is not None
        and start_date <= record['Date'] <= end_date
    )

    return {
        'start_date': start_date,
        'end_date': end_date,
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': total_income - total_expenses,
    }


def get_financial_period_analysis(reference_date=None):
    """
    Return detailed financial analysis for a selected
    22nd-to-21st financial period, including comparison
    with the previous financial period.
    """

    current_period = get_financial_period_summary(
        reference_date=reference_date
    )

    start_date = current_period['start_date']
    end_date = current_period['end_date']

    # Previous financial period
    previous_period = get_financial_period_summary(
        reference_date=start_date - timedelta(days=1)
    )

    income_records = get_all_income()
    expense_records = get_all_expenses()

    expenses_by_category = {}
    daily_expenses = {}
    daily_income = {}

    def normalize_record_date(value):
        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        if isinstance(value, str):
            for date_format in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
                try:
                    return datetime.strptime(
                        value,
                        date_format
                    ).date()
                except ValueError:
                    continue

        return None

    # Income by day
    for record in income_records:
        record_date = normalize_record_date(
            record.get('Date')
        )

        if (
            record_date is None
            or not start_date <= record_date <= end_date
        ):
            continue

        amount = float(record.get('Amount') or 0)

        daily_income[record_date] = (
            daily_income.get(record_date, 0.0) + amount
        )

    # Expenses by category and day
    for record in expense_records:
        record_date = normalize_record_date(
            record.get('Date')
        )

        if (
            record_date is None
            or not start_date <= record_date <= end_date
        ):
            continue

        amount = float(record.get('Amount') or 0)
        category = record.get('Category') or 'Uncategorized'

        expenses_by_category[category] = (
            expenses_by_category.get(category, 0.0) + amount
        )

        daily_expenses[record_date] = (
            daily_expenses.get(record_date, 0.0) + amount
        )

    return {
        'summary': current_period,
        'previous_summary': previous_period,
        'expenses_by_category': dict(
            sorted(expenses_by_category.items())
        ),
        'daily_expenses': dict(sorted(daily_expenses.items())),
        'daily_income': dict(sorted(daily_income.items())),
    }


def get_recent_income(limit=5):
    """
    Return the most recent income records.
    """

    income_records = get_all_income()

    return income_records[:limit]


def get_recent_expenses(limit=5):
    """
    Return the most recent expense records.
    """

    expense_records = get_all_expenses()

    return expense_records[:limit]

def _get_year_month(value):
    """
    Normalize a date or date string into (year, month).
    """

    if isinstance(value, datetime):
        value = value.date()

    if isinstance(value, date):
        return value.year, value.month

    if isinstance(value, str):
        for date_format in ("%Y-%m-%d", "%Y-%m"):
            try:
                parsed = datetime.strptime(
                    value,
                    date_format
                )
                return parsed.year, parsed.month
            except ValueError:
                continue

    raise ValueError(
        "Month must be a date or a valid YYYY-MM / YYYY-MM-DD string."
    )


def get_budget_status(selected_month=None):
    """
    Return budget usage information.

    When selected_month is provided, only budgets
    belonging to that calendar month are returned.

    Matching is based on category, year, and month.

    Budgets without a month are excluded.
    Calling without an argument preserves the legacy
    behavior of returning all dated budgets.
    """

    budgets = get_all_budgets()
    expenses = get_all_expenses()

    selected_year_month = None

    if selected_month is not None:
        selected_year_month = _get_year_month(
            selected_month
        )

    results = []

    for budget in budgets:

        budget_month = budget.get('Month')

        # Exclude records with missing month.
        if budget_month is None:
            continue

        budget_year_month = _get_year_month(
            budget_month
        )

        # Apply the selected calendar month when provided.
        if (
            selected_year_month is not None
            and budget_year_month != selected_year_month
        ):
            continue

        budget_category = budget['Category']
        budget_limit = float(
            budget.get('Limit') or 0
        )

        spent = 0.0

        for expense in expenses:

            expense_date = expense.get('Date')

            if expense_date is None:
                continue

            if isinstance(expense_date, datetime):
                expense_date = expense_date.date()

            expense_year_month = (
                expense_date.year,
                expense_date.month
            )

            if expense.get('Category') != budget_category:
                continue

            if expense_year_month != budget_year_month:
                continue

            spent += float(
                expense.get('Amount') or 0
            )

        if budget_limit > 0:
            percentage = (
                spent / budget_limit
            ) * 100
        else:
            percentage = 0.0

        remaining = budget_limit - spent

        if spent == 0:
            status = 'No spending'

        elif percentage <= 80:
            status = 'On track'

        elif percentage <= 100:
            status = 'Near limit'

        else:
            status = 'Over budget'

        results.append({
            'Month': budget_month,
            'Category': budget_category,
            'Limit': budget_limit,
            'Spent': spent,
            'Remaining': remaining,
            'Percentage': percentage,
            'Status': status,
            'Notes': budget.get('Notes') or '',
        })

    return results

def get_budgets_missing_month_count():
    """
    Count budget records that have no assigned month.

    These records are excluded from monthly budget analysis
    and should be presented as data-quality warnings.
    """

    budgets = get_all_budgets()

    return sum(
        1
        for budget in budgets
        if budget.get('Month') is None
    )

def get_expenses_by_category():
    expenses = get_all_expenses()

    category_totals = {}

    for expense in expenses:
        category = expense['Category']
        amount = float(expense['Amount'])

        if category not in category_totals:
            category_totals[category] = 0.0

        category_totals[category] += amount

    return category_totals

def get_income_vs_expenses():
    income = get_all_income()
    expenses = get_all_expenses()

    total_income = sum(
        float(item['Amount'])
        for item in income
    )

    total_expenses = sum(
        float(item['Amount'])
        for item in expenses
    )

    return {
        'income': total_income,
        'expenses': total_expenses,
    }

def get_expenses_by_date():
    expenses = get_all_expenses()

    daily_totals = {}

    for expense in expenses:
        date = expense['Date']
        amount = float(expense['Amount'])

        if date not in daily_totals:
            daily_totals[date] = 0.0

        daily_totals[date] += amount

    return dict(sorted(daily_totals.items()))

def get_expenses_by_month():
    expenses = get_all_expenses()

    monthly_totals = {}

    for expense in expenses:
        date = expense['Date']
        month = date.strftime('%Y-%m')
        amount = float(expense['Amount'])

        if month not in monthly_totals:
            monthly_totals[month] = 0.0

        monthly_totals[month] += amount

    return dict(sorted(monthly_totals.items()))

def get_average_daily_expense():
    daily_expenses = get_expenses_by_date()

    if not daily_expenses:
        return 0.0

    total_expenses = sum(
        daily_expenses.values()
    )

    number_of_days = len(
        daily_expenses
    )

    return total_expenses / number_of_days

def get_expense_category_percentages():
    expenses_by_category = get_expenses_by_category()

    total_expenses = sum(
        expenses_by_category.values()
    )

    if total_expenses == 0:
        return {}

    return {
        category: (amount / total_expenses) * 100
        for category, amount in expenses_by_category.items()
    }


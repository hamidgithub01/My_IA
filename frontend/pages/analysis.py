from datetime import date
from nicegui import ui
from frontend.services.analysis_service import (
load_analysis_page_data,
)

from frontend.components import (
app_card,
metric_card,
section_title,
badge,
)

# ==========================================================

# ANALYSIS PAGE

# ==========================================================

def analysis_page():

    today = date.today()

    selected_period_date = {
        'value': today,
    }

    selected_budget_month = {
        'value': today.replace(day=1),
    }

    _page_header()

    @ui.refreshable
    def analysis_content():

        data = load_analysis_page_data(
            selected_month=selected_budget_month['value'],
            period_reference_date=selected_period_date['value'],
        )

        with ui.column().classes(
            'w-full '
            'min-w-0 '
            'gap-6'
        ):

            _overview_section(
                data.get('summary', {})
            )

            _financial_period_section(
                data.get('financial_period_analysis', {})
            )

            _period_category_chart(
                data.get('financial_period_analysis', {})
            )

            _period_daily_activity_chart(
                data.get('financial_period_analysis', {})
            )

            _income_expense_section(
                data.get('income_vs_expenses', {})
            )

            _category_section(
                data.get('expenses_by_category', {}),
                data.get(
                    'expense_category_percentages',
                    {},
                ),
            )

            _monthly_section(
                data.get('expenses_by_month', {})
            )

            _budget_section(
                data.get('budget_status', []),
                data.get('budgets_missing_month', 0),
            )

            _daily_average_section(
                data.get(
                    'average_daily_expense',
                    0,
                )
            )

            _recent_activity_section(
                data.get('recent_income', []),
                data.get('recent_expenses', []),
            )

    _analysis_filters(
        selected_period_date,
        selected_budget_month,
        analysis_content.refresh,
    )

    analysis_content()


# ==========================================================
# ANALYSIS FILTERS
# ==========================================================


def _analysis_filters(
    selected_period_date,
    selected_budget_month,
    refresh_analysis,
):

    with ui.element('div').classes(
        'grid grid-cols-1 lg:grid-cols-2 gap-4 w-full'
    ):

        with app_card(
            title='Financial Period',
            subtitle=(
                'Choose any date within the financial cycle '
                '(22nd to 21st)'
            ),
            icon='date_range',
        ):

            ui.date(
                value=selected_period_date['value'].isoformat(),
                on_change=lambda event: (
                    selected_period_date.update(
                        value=date.fromisoformat(event.value)
                    ),
                    refresh_analysis(),
                ),
            ).props(
                'outlined'
            ).classes('w-full')

            ui.label(
                'The selected date determines the financial period.'
            ).classes(
                'text-xs text-secondary-app'
            )

        with app_card(
            title='Budget Month',
            subtitle='Select a calendar month and year',
            icon='calendar_month',
        ):

            ui.date(
                value=selected_budget_month['value'].isoformat(),
                on_change=lambda event: (
                    selected_budget_month.update(
                        value=date.fromisoformat(event.value).replace(day=1)
                    ),
                    refresh_analysis(),
                ),
            ).props(
                'outlined default-view=Months mask=YYYY-MM-DD'
            ).classes('w-full')

            ui.label(
                'Budget analysis uses the selected calendar month, not the financial period.'
            ).classes(
                'text-xs text-secondary-app'
            )

# ==========================================================

# PAGE HEADER

# ==========================================================

def _page_header():


    with ui.row().classes(
        'w-full '
        'items-start '
        'justify-between '
        'gap-4 '
        'flex-wrap'
    ):

        with ui.column().classes(
            'gap-1 '
            'min-w-0'
        ):

            ui.label(
                'Analysis'
            ).classes(
                'text-2xl '
                'md:text-3xl '
                'font-bold '
                'text-primary-app'
            )

            ui.label(
                'Understand your financial activity, spending patterns, '
                'budgets, and overall financial position.'
            ).classes(
                'text-sm '
                'text-secondary-app'
            )

        with ui.row().classes(
            'items-center '
            'gap-2'
        ):

            badge(
                'Financial Analysis',
                variant='info',
                icon='analytics',
            )

            ui.button(
                'Refresh',
                icon='refresh',
                on_click=lambda: ui.navigate.reload(),
            ).props(
                'unelevated no-caps'
            ).classes(
                'app-button'
            )


    # ==========================================================

    # OVERVIEW

    # ==========================================================

def _overview_section(summary):


    with ui.column().classes(
        'w-full '
        'gap-3'
    ):

        section_title(
            'Financial Overview',
            'Main financial indicators',
        )

        with ui.element('div').classes(
            'grid '
            'grid-cols-1 '
            'sm:grid-cols-2 '
            'xl:grid-cols-4 '
            'gap-4 '
            'w-full'
        ):

            metric_card(
                title='Total Income',
                value=_money(
                    summary.get(
                        'total_income',
                        0,
                    )
                ),
                subtitle='All recorded income',
                icon='account_balance',
            )

            metric_card(
                title='Total Expenses',
                value=_money(
                    summary.get(
                        'total_expenses',
                        0,
                    )
                ),
                subtitle='All recorded expenses',
                icon='payments',
            )

            metric_card(
                title='Balance',
                value=_money(
                    summary.get(
                        'balance',
                        0,
                    )
                ),
                subtitle='Income minus expenses',
                icon='account_balance_wallet',
            )

            metric_card(
                title='Budget Limits',
                value=_money(
                    summary.get(
                        'total_budget_limits',
                        0,
                    )
                ),
                subtitle='Total configured budget limits',
                icon='savings',
            )

# ==========================================================

# INCOME VS EXPENSES

# ==========================================================

def _income_expense_section(data):


    income = _to_float(
        data.get(
            'income',
            0,
        )
    )

    expenses = _to_float(
        data.get(
            'expenses',
            0,
        )
    )

    balance = income - expenses

    with app_card(
        title='Income vs Expenses',
        subtitle='Cumulative financial activity',
        icon='compare_arrows',
    ):

        with ui.element('div').classes(
            'grid '
            'grid-cols-1 '
            'md:grid-cols-3 '
            'gap-4 '
            'w-full'
        ):

            _analysis_value(
                'Income',
                _money(income),
                'account_balance',
                'success',
            )

            _analysis_value(
                'Expenses',
                _money(expenses),
                'payments',
                'warning',
            )

            variant = (
                'success'
                if balance >= 0
                else 'danger'
            )

            _analysis_value(
                'Net Balance',
                _money(balance),
                'account_balance_wallet',
                variant,
            )


# ==========================================================
# SELECTED FINANCIAL PERIOD
# ==========================================================


def _financial_period_section(period_analysis):

    summary = period_analysis.get('summary', {})
    previous = period_analysis.get('previous_summary', {})


    income = _to_float(
        summary.get(
            'income',
            summary.get('total_income', 0),
        )
    )
    
    expenses = _to_float(
        summary.get(
            'expenses',
            summary.get('total_expenses', 0),
        )
    )

    balance = _to_float(
        summary.get('balance', income - expenses)
    )

    previous_income = _to_float(
        previous.get(
            'income',
            previous.get('total_income', 0),
        )
    )

    previous_expenses = _to_float(
        previous.get(
            'expenses',
            previous.get('total_expenses', 0),
        )
    )
    
    previous_balance = _to_float(
        previous.get(
            'balance',
            previous_income - previous_expenses,
        )
    )

    start = summary.get('start_date')
    end = summary.get('end_date')

    def comparison_text(current, previous_value, increase_is_good=True):

        difference = current - previous_value

        if previous_value == 0:

            if current == 0:
                return 'No change — no previous baseline', 'text-secondary-app'

            return 'New activity — percentage unavailable', 'text-secondary-app'

        percentage = (
            abs(difference) / abs(previous_value) * 100
        )

        if difference > 0:
            direction = '↑'
            color = (
                'text-green-600'
                if increase_is_good
                else 'text-red-600'
            )

        elif difference < 0:
            direction = '↓'
            color = (
                'text-red-600'
                if increase_is_good
                else 'text-green-600'
            )

        else:
            direction = '—'
            color = 'text-secondary-app'

        signed_difference = (
            f'+{_money(difference)}'
            if difference > 0
            else f'-{_money(abs(difference))}'
            if difference < 0
            else _money(0)
        )

        return (
            f'{direction} {signed_difference} ({percentage:.1f}%)',
            color,
        )

    income_change, income_color = comparison_text(
        income,
        previous_income,
        increase_is_good=True,
    )

    expenses_change, expenses_color = comparison_text(
        expenses,
        previous_expenses,
        increase_is_good=False,
    )

    balance_change, balance_color = comparison_text(
        balance,
        previous_balance,
        increase_is_good=True,
    )

    with ui.column().classes('w-full gap-3'):

        section_title(
            'Selected Financial Period',
            'Financial performance from the 22nd to the 21st',
        )

        with app_card(
            title='Financial Period Summary',
            subtitle=(
                f'{_period_date_label(start)} — '
                f'{_period_date_label(end)}'
            ),
            icon='calendar_month',
        ):

            with ui.element('div').classes(
                'grid grid-cols-1 sm:grid-cols-3 gap-4 w-full'
            ):

                metric_card(
                    title='Period Income',
                    value=_money(income),
                    subtitle='Income during this period',
                    icon='trending_up',
                )

                metric_card(
                    title='Period Expenses',
                    value=_money(expenses),
                    subtitle='Expenses during this period',
                    icon='trending_down',
                )

                metric_card(
                    title='Period Balance',
                    value=_money(balance),
                    subtitle='Income minus expenses',
                    icon='account_balance_wallet',
                )

        with app_card(
            title='Period Comparison',
            subtitle=(
                'Selected period compared with the previous '
                'financial period'
            ),
            icon='compare_arrows',
        ):

            ui.echart({
                'color': ['#16A34A', '#F59E0B'],
                'tooltip': {'trigger': 'axis'},
                'legend': {
                    'data': ['Income', 'Expenses'],
                },
                'grid': {
                    'left': '3%',
                    'right': '4%',
                    'bottom': '8%',
                    'containLabel': True,
                },
                'xAxis': {
                    'type': 'category',
                    'data': [
                        'Previous Period',
                        'Selected Period',
                    ],
                },
                'yAxis': {
                    'type': 'value',
                },
                'series': [
                    {
                        'name': 'Income',
                        'type': 'bar',
                        'barMaxWidth': 48,
                        'data': [
                            previous_income,
                            income,
                        ],
                        'itemStyle': {
                            'borderRadius': [6, 6, 0, 0],
                        },
                    },
                    {
                        'name': 'Expenses',
                        'type': 'bar',
                        'barMaxWidth': 48,
                        'data': [
                            previous_expenses,
                            expenses,
                        ],
                        'itemStyle': {
                            'borderRadius': [6, 6, 0, 0],
                        },
                    },
                ],
            }).classes('w-full h-80')

            ui.separator()

            section_title(
                'Period-to-Period Changes',
                'Absolute and percentage changes compared with the previous period',
            )

            comparisons = [
                ('Income Change', income_change, income_color),
                ('Expenses Change', expenses_change, expenses_color),
                ('Balance Change', balance_change, balance_color),
            ]

            with ui.element('div').classes(
                'grid grid-cols-1 md:grid-cols-3 gap-4 w-full'
            ):

                for title, value, color in comparisons:

                    with ui.element('div').classes(
                        'rounded-xl p-4 '
                        'border border-gray-200 '
                        'dark:border-gray-700 '
                        'bg-gray-50 dark:bg-gray-900'
                    ):

                        ui.label(title).classes(
                            'text-sm font-medium text-secondary-app'
                        )

                        ui.label(value).classes(
                            f'text-base font-bold mt-2 {color}'
                        )


def _period_date_label(value):

    if value is None:
        return 'Date unavailable'

    if hasattr(value, 'strftime'):
        return value.strftime('%b %d, %Y')

    try:
        return date.fromisoformat(str(value)[:10]).strftime('%b %d, %Y')

    except ValueError:
        return str(value)


# ==========================================================

# CATEGORY ANALYSIS

# ==========================================================

def _category_section(
    category_totals,
    category_percentages,
    ):


    with ui.column().classes(
        'w-full '
        'gap-3'
    ):

        section_title(
            'Spending by Category',
            'Where your recorded expenses are going',
        )

        if not category_totals:

            _empty_state(
                'No expense category data available.',
                'category',
            )

            return

        with ui.element('div').classes(
            'grid '
            'grid-cols-1 '
            'md:grid-cols-2 '
            'xl:grid-cols-3 '
            'gap-4 '
            'w-full'
        ):

            categories = sorted(
                category_totals.items(),
                key=lambda item: item[1],
                reverse=True,
            )

            for category, amount in categories:

                percentage = _to_float(
                    category_percentages.get(
                        category,
                        0,
                    )
                )

                with app_card(
                    title=str(category),
                    subtitle=f'{percentage:.1f}% of total expenses',
                    icon='category',
                ):

                    with ui.column().classes(
                        'w-full '
                        'gap-3'
                    ):

                        ui.label(
                            _money(amount)
                        ).classes(
                            'text-2xl '
                            'font-bold '
                            'text-primary-app'
                        )

                        ui.linear_progress(
                            value=max(
                                0,
                                min(
                                    percentage / 100,
                                    1,
                                ),
                            )
                        ).props(
                            'rounded'
                        ).classes(
                            'w-full'
                        )

                        ui.label(
                            f'{percentage:.1f}%'
                        ).classes(
                            'text-xs '
                            'text-secondary-app'
                        )


# ==========================================================
# FINANCIAL PERIOD CATEGORY CHART
# ==========================================================

def _period_category_chart(period_analysis):

    categories = period_analysis.get(
        'expenses_by_category',
        {},
    )

    with ui.column().classes('w-full gap-3'):

        section_title(
            'Period Spending Breakdown',
            'How your expenses are distributed across categories',
        )

        if not categories:

            _empty_state(
                'No expense data available for this financial period.',
                'pie_chart',
            )

            return

        items = sorted(
            categories.items(),
            key=lambda item: _to_float(item[1]),
            reverse=True,
        )

        with app_card(
            title='Expense Distribution',
            subtitle='Spending by category',
            icon='donut_large',
        ):

            ui.echart({
                'color': [
                    '#6366F1',
                    '#06B6D4',
                    '#F59E0B',
                    '#10B981',
                    '#EC4899',
                    '#8B5CF6',
                    '#F97316',
                    '#64748B',
                ],
                'tooltip': {
                    'trigger': 'item',
                    'formatter': '{b}: ${c} ({d}%)',
                },
                'legend': {
                    'orient': 'horizontal',
                    'bottom': 0,
                },
                'series': [
                    {
                        'name': 'Expenses',
                        'type': 'pie',
                        'radius': ['42%', '70%'],
                        'center': ['50%', '43%'],
                        'avoidLabelOverlap': True,
                        'itemStyle': {
                            'borderRadius': 8,
                            'borderColor': '#ffffff',
                            'borderWidth': 3,
                        },
                        'label': {
                            'show': True,
                            'formatter': '{b}\n{d}%',
                        },
                        'data': [
                            {
                                'name': str(category),
                                'value': _to_float(amount),
                            }
                            for category, amount in items
                            if _to_float(amount) > 0
                        ],
                    },
                ],
            }).classes('w-full h-96')

            ui.separator()

            total = sum(
                _to_float(amount)
                for _, amount in items
            )

            for category, amount in items:

                amount = _to_float(amount)

                percentage = (
                    amount / total * 100
                    if total > 0
                    else 0
                )

                with ui.row().classes(
                    'w-full items-center justify-between gap-3'
                ):

                    ui.label(str(category)).classes(
                        'text-sm font-medium text-primary-app'
                    )

                    with ui.row().classes(
                        'items-center gap-3'
                    ):

                        ui.label(
                            f'{percentage:.1f}%'
                        ).classes(
                            'text-xs text-secondary-app'
                        )

                        ui.label(
                            _money(amount)
                        ).classes(
                            'text-sm font-semibold text-primary-app'
                        )


# ==========================================================
# FINANCIAL PERIOD DAILY ACTIVITY CHART
# ==========================================================

def _period_daily_activity_chart(period_analysis):

    daily_expenses = period_analysis.get(
        'daily_expenses',
        {},
    )

    daily_income = period_analysis.get(
        'daily_income',
        {},
    )

    with ui.column().classes('w-full gap-3'):

        section_title(
            'Daily Financial Activity',
            'Income and expenses recorded during the selected financial period',
        )

        if not daily_expenses and not daily_income:

            _empty_state(
                'No daily financial activity available for this period.',
                'show_chart',
            )

            return

        all_dates = sorted(
            set(daily_expenses) | set(daily_income)
        )

        income_values = [
            _to_float(daily_income.get(day, 0))
            for day in all_dates
        ]

        expense_values = [
            _to_float(daily_expenses.get(day, 0))
            for day in all_dates
        ]

        labels = [
            date.fromisoformat(str(day)[:10]).strftime('%b %d')
            for day in all_dates
        ]

        with app_card(
            title='Daily Income vs Expenses',
            subtitle='Daily comparison across the selected financial period',
            icon='monitoring',
        ):

            ui.echart({
                'color': [
                    '#10B981',
                    '#F97316',
                ],
                'tooltip': {
                    'trigger': 'axis',
                },
                'legend': {
                    'data': [
                        'Income',
                        'Expenses',
                    ],
                },
                'grid': {
                    'left': '3%',
                    'right': '4%',
                    'bottom': '12%',
                    'containLabel': True,
                },
                'xAxis': {
                    'type': 'category',
                    'data': labels,
                    'axisLabel': {
                        'rotate': 35,
                    },
                },
                'yAxis': {
                    'type': 'value',
                },
                'series': [
                    {
                        'name': 'Income',
                        'type': 'line',
                        'smooth': True,
                        'symbolSize': 8,
                        'data': income_values,
                        'areaStyle': {
                            'opacity': 0.12,
                        },
                    },
                    {
                        'name': 'Expenses',
                        'type': 'line',
                        'smooth': True,
                        'symbolSize': 8,
                        'data': expense_values,
                        'areaStyle': {
                            'opacity': 0.12,
                        },
                    },
                ],
            }).classes('w-full h-96')

# ==========================================================

# MONTHLY ANALYSIS

# ==========================================================

def _monthly_section(monthly_data):


    with ui.column().classes(
        'w-full '
        'gap-3'
    ):

        section_title(
            'Monthly Spending',
            'Total expenses grouped by month',
        )

        if not monthly_data:

            _empty_state(
                'No monthly expense data available.',
                'calendar_month',
            )

            return

        with app_card(
            title='Expense Trend',
            subtitle='Monthly totals',
            icon='show_chart',
        ):

            with ui.column().classes(
                'w-full '
                'gap-3'
            ):

                items = list(
                    monthly_data.items()
                )

                max_value = max(
                    (
                        _to_float(value)
                        for _, value in items
                    ),
                    default=0,
                )

                for month, amount in items:

                    amount = _to_float(
                        amount
                    )

                    percentage = (
                        amount / max_value
                        if max_value > 0
                        else 0
                    )

                    with ui.row().classes(
                        'w-full '
                        'items-center '
                        'gap-3'
                    ):

                        ui.label(
                            str(month)
                        ).classes(
                            'w-24 '
                            'shrink-0 '
                            'text-sm '
                            'text-secondary-app'
                        )

                        ui.linear_progress(
                            value=percentage
                        ).props(
                            'rounded'
                        ).classes(
                            'flex-1'
                        )

                        ui.label(
                            _money(amount)
                        ).classes(
                            'w-28 '
                            'text-right '
                            'text-sm '
                            'font-medium '
                            'text-primary-app'
                        )

# ==========================================================

# BUDGET ANALYSIS

# ==========================================================


def _budget_section(
    budget_status,
    missing_month_count=0,
):

    with ui.column().classes(
        'w-full gap-3'
    ):

        section_title(
            'Budget Analysis',
            'Budget usage by month and category',
        )

        missing_month_count = int(
            _to_float(missing_month_count)
        )

        if missing_month_count > 0:

            with ui.element('div').classes(
                'w-full rounded-xl p-4 '
                'border border-amber-300 '
                'bg-amber-50 dark:bg-amber-950'
            ):

                with ui.row().classes(
                    'items-center gap-3'
                ):

                    ui.icon(
                        'warning_amber'
                    ).classes(
                        'text-amber-600 text-2xl'
                    )

                    with ui.column().classes('gap-1'):

                        ui.label(
                            'Budgets Missing a Month'
                        ).classes(
                            'font-semibold text-amber-800 '
                            'dark:text-amber-200'
                        )

                        ui.label(
                            f'{missing_month_count} budget record(s) '
                            'have no month assigned. '
                            'They are excluded from month-specific analysis.'
                        ).classes(
                            'text-sm text-amber-800 '
                            'dark:text-amber-200'
                        )

        if not budget_status:

            _empty_state(
                'No budgets have been configured for the selected calendar month.',
                'account_balance_wallet',
            )

            return

        with ui.element('div').classes(
            'grid grid-cols-1 xl:grid-cols-2 gap-4 w-full'
        ):

            for budget in budget_status:

                limit = _to_float(
                    budget.get('Limit', 0)
                )

                spent = _to_float(
                    budget.get('Spent', 0)
                )

                remaining = _to_float(
                    budget.get('Remaining', limit - spent)
                )

                percentage = _to_float(
                    budget.get('Percentage', 0)
                )

                status = budget.get(
                    'Status',
                    'Unknown',
                )

                variant = _budget_variant(status)

                with app_card(
                    title=str(
                        budget.get('Category', 'Budget')
                    ),
                    subtitle=_format_month(
                        budget.get('Month')
                    ),
                    icon='account_balance_wallet',
                ):

                    with ui.column().classes(
                        'w-full gap-3'
                    ):

                        with ui.row().classes(
                            'w-full items-center justify-between gap-3'
                        ):

                            ui.label(
                                _money(spent)
                            ).classes(
                                'text-xl font-bold text-primary-app'
                            )

                            badge(
                                status,
                                variant=variant,
                            )

                        ui.linear_progress(
                            value=max(
                                0,
                                min(percentage / 100, 1),
                            )
                        ).props(
                            'rounded'
                        ).classes('w-full')

                        with ui.row().classes(
                            'w-full justify-between gap-3 '
                            'text-xs text-secondary-app'
                        ):

                            ui.label(
                                f'Limit: {_money(limit)}'
                            )

                            ui.label(
                                f'{percentage:.1f}% used'
                            )

                            ui.label(
                                f'Remaining: {_money(remaining)}'
                            )


# ==========================================================

# DAILY AVERAGE

# ==========================================================

def _daily_average_section(value):


    value = _to_float(value)

    with app_card(
        title='Average Daily Expense',
        subtitle='Average across days with recorded expenses',
        icon='today',
    ):

        with ui.row().classes(
            'w-full '
            'items-center '
            'justify-between '
            'gap-4 '
            'flex-wrap'
        ):

            with ui.column().classes(
                'gap-1'
            ):

                ui.label(
                    _money(value)
                ).classes(
                    'text-3xl '
                    'font-bold '
                    'text-primary-app'
                )

                ui.label(
                    'per recorded expense day'
                ).classes(
                    'text-sm '
                    'text-secondary-app'
                )

            badge(
                'Calculated',
                variant='info',
                icon='calculate',
            )


# ==========================================================

# RECENT ACTIVITY

# ==========================================================

def _recent_activity_section(
recent_income,
recent_expenses,
):


    with ui.column().classes(
        'w-full '
        'gap-3'
    ):

        section_title(
            'Recent Financial Activity',
            'Latest recorded income and expenses',
        )

        with ui.element('div').classes(
            'grid '
            'grid-cols-1 '
            'xl:grid-cols-2 '
            'gap-4 '
            'w-full'
        ):

            _activity_card(
                title='Recent Income',
                records=recent_income,
                icon='trending_up',
                amount_variant='success',
                income=True,
            )

            _activity_card(
                title='Recent Expenses',
                records=recent_expenses,
                icon='trending_down',
                amount_variant='warning',
                income=False,
            )


# ==========================================================

# ACTIVITY CARD

# ==========================================================

def _activity_card(
*,
title,
records,
icon,
amount_variant,
income,
):

    with app_card(
        title=title,
        subtitle='Latest records',
        icon=icon,
    ):

        if not records:

            _empty_state(
                'No records available.',
                icon,
            )

            return

        with ui.column().classes(
            'w-full '
            'gap-0'
        ):

            for index, record in enumerate(
                records
            ):

                if index > 0:
                    ui.separator()

                date = record.get(
                    'Date',
                    '',
                )

                description = record.get(
                    'Description'
                )

                if not description:

                    description = (
                        record.get(
                            'Source'
                        )
                        if income
                        else record.get(
                            'Category'
                        )
                    )

                amount = _to_float(
                    record.get(
                        'Amount',
                        0,
                    )
                )

                with ui.row().classes(
                    'w-full '
                    'items-center '
                    'justify-between '
                    'gap-3 '
                    'py-3'
                ):

                    with ui.column().classes(
                        'gap-0 '
                        'min-w-0'
                    ):

                        ui.label(
                            str(
                                description
                                or 'Transaction'
                            )
                        ).classes(
                            'text-sm '
                            'font-medium '
                            'text-primary-app '
                            'truncate'
                        )

                        ui.label(
                            str(date)
                        ).classes(
                            'text-xs '
                            'text-secondary-app'
                        )

                    badge(
                        _money(amount),
                        variant=amount_variant,
                    )


# ==========================================================

# SMALL ANALYSIS VALUE

# ==========================================================

def _analysis_value(
label,
value,
icon,
variant,
):


    with ui.column().classes(
        'gap-2 '
        'p-4 '
        'rounded-xl '
        'bg-[var(--surface-soft)]'
    ):

        with ui.row().classes(
            'items-center '
            'gap-2'
        ):

            ui.icon(icon).classes(
                'text-lg'
            )

            ui.label(
                label
            ).classes(
                'text-sm '
                'text-secondary-app'
            )

        ui.label(
            value
        ).classes(
            'text-xl '
            'font-bold '
            'text-primary-app'
        )

        badge(
            'Positive' if variant == 'success'
            else 'Current',
            variant=variant,
        )


# ==========================================================

# EMPTY STATE

# ==========================================================

def _empty_state(
message,
icon='info',
):

    with ui.element('div').classes(
        'w-full '
        'flex flex-col '
        'items-center '
        'justify-center '
        'rounded-xl '
        'bg-[var(--surface-soft)] '
        'border border-dashed border-gray-200 '
        'text-center '
        'gap-2 '
        'py-10'
    ):

        ui.icon(icon).classes(
            'text-4xl text-gray-300'
        )

        ui.label(
            message
        ).classes(
            'text-sm '
            'text-secondary-app'
        )


# ==========================================================

# HELPERS

# ==========================================================

def _to_float(value):


    if value is None:
        return 0.0

    try:
        return float(value)

    except (
        TypeError,
        ValueError,
    ):

        return 0.0


def _money(value):


    return f'${_to_float(value):,.2f}'


def _budget_variant(status):

    normalized = str(
        status or ''
    ).lower()

    if normalized == 'on track':
        return 'success'

    if normalized == 'near limit':
        return 'warning'

    if normalized == 'over budget':
        return 'danger'

    if normalized == 'no spending':
        return 'neutral'

    return 'info'


def _format_month(value):


    if value is None:
        return 'No month'

    try:
        return value.strftime(
            '%B %Y'
        )

    except AttributeError:
        return str(value)

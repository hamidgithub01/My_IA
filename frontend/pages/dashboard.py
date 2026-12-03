from datetime import date, datetime, timedelta
from math import isfinite
from ml.targets.build import get_target_names
from ml.targets.registry import get_target_task
from ml.models.registry import get_active_model_version
from nicegui import ui

from frontend.services.prediction_service import (
    evaluate_pending_forecasts,
    generate_expense_forecast,
)

from database.queries import (
    get_all_days,
    get_all_health_records,
    get_all_sleep_records,
    get_all_activities,
    get_all_events,
    get_all_income,
    get_all_expenses,
)

from services.data.settings import get_setting_value

# ==========================================================
# DASHBOARD
# ==========================================================

_CURRENCY_CODE = None


def _load_currency():
    global _CURRENCY_CODE

    try:
        _CURRENCY_CODE = get_setting_value('Currency') or ''
    except Exception as exc:
        print(f'Dashboard currency loading error: {exc}')
        _CURRENCY_CODE = ''

def dashboard_page():
    """Render a unified life-intelligence dashboard from recorded data."""

    _load_currency()

    ui.add_head_html("""
    <style>
      .dashboard-page { max-width: 1440px; margin: 0 auto; }
      .dashboard-hero {
        background: linear-gradient(115deg, #3730a3 0%, #4f46e5 48%, #7c3aed 100%);
        color: white; border-radius: 22px; padding: 25px 28px;
        box-shadow: 0 14px 35px rgba(79,70,229,.18);
      }
      .dashboard-panel {
        background: #fff; border: 1px solid #e8eaf2;
        border-radius: 18px; box-shadow: 0 5px 18px rgba(31,41,55,.045);
      }
      .dashboard-metric {
        background: #fff; border: 1px solid #e8eaf2; border-radius: 18px;
        padding: 18px; min-width: 0; box-shadow: 0 5px 18px rgba(31,41,55,.04);
      }
      .dashboard-icon {
        width: 44px; height: 44px; display:flex; align-items:center;
        justify-content:center; border-radius: 14px; flex-shrink:0;
      }
      .dashboard-mini {
        border: 1px solid #e8eaf2; border-radius: 15px;
        padding: 14px; background: #fff; min-width: 0;
      }
      .dashboard-muted { color: #7b8497; }
      .dashboard-title { color: #172033; font-weight: 700; }
      .dashboard-value { color: #172033; font-size: 1.55rem; font-weight: 800; letter-spacing: -.03em; }
      .dashboard-pill {
        display:inline-flex; align-items:center; gap:6px; border-radius:999px;
        padding:5px 10px; font-size:11px; font-weight:700;
      }
      @media (max-width: 640px) {
        .dashboard-hero { padding: 20px; border-radius: 17px; }
        .dashboard-value { font-size: 1.3rem; }
      }
    </style>
    """)

    forecast_result = _load_forecast()
    forecast = forecast_result.get('forecast') or []
    life_predictions = _load_active_life_predictions()
    life_data = _load_life_data()

    with ui.column().classes('dashboard-page w-full gap-5'):
        _page_header()

        _financial_overview(life_data)

        _life_overview(life_data)

        with ui.grid().classes('w-full grid-cols-1 xl:grid-cols-3 gap-5'):
            _forecast_section(forecast=forecast)
            _ai_status_section(
                forecast_result=forecast_result,
                forecast=forecast,
            )

        _upcoming_predictions(forecast=forecast)
        _forecast_horizons(forecast=forecast)
        _life_predictions_section(life_predictions)

# ==========================================================
# REAL LIFE DATA
# ==========================================================

def _load_life_data():
    """Load real records from the application database."""
    loaders = {
        'days': get_all_days,
        'health': get_all_health_records,
        'sleep': get_all_sleep_records,
        'activities': get_all_activities,
        'events': get_all_events,
        'income': get_all_income,
        'expenses': get_all_expenses,
    }

    data = {}

    for key, loader in loaders.items():
        try:
            result = loader()
            data[key] = result if isinstance(result, list) else []
        except Exception:
            data[key] = []

    return data


def _record_date(record):
    value = record.get('Date')

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None

    return None


def _latest_record(records):
    valid = [
        record for record in records
        if isinstance(record, dict) and _record_date(record) is not None
    ]

    return max(valid, key=_record_date) if valid else None


def _display_value(value, suffix=''):
    if value is None or str(value).strip() == '':
        return 'Not recorded'

    return f'{value}{suffix}'


# ==========================================================
# FINANCIAL INTELLIGENCE
# ==========================================================

def _financial_overview(data):
    """Build financial indicators and charts from actual income/expense rows."""
    income_rows = [
        row for row in data.get('income', [])
        if isinstance(row, dict)
        and _record_date(row) is not None
        and _number(row.get('Amount')) is not None
    ]
    expense_rows = [
        row for row in data.get('expenses', [])
        if isinstance(row, dict)
        and _record_date(row) is not None
        and _number(row.get('Amount')) is not None
    ]

    total_income = sum(_number(row.get('Amount')) for row in income_rows)
    total_expenses = sum(_number(row.get('Amount')) for row in expense_rows)
    has_income = bool(income_rows)
    has_expenses = bool(expense_rows)
    has_both = has_income and has_expenses

    net_cash_flow = total_income - total_expenses if has_both else None
    savings_rate = (
        (net_cash_flow / total_income) * 100
        if net_cash_flow is not None and total_income > 0
        else None
    )

    with ui.column().classes('w-full gap-4'):
        with ui.row().classes('w-full items-center justify-between flex-wrap gap-2'):
            ui.label('Financial Intelligence').classes(
                'text-xl font-extrabold text-slate-900'
            )
            ui.label('Actual recorded transactions · all available history').classes(
                'text-xs dashboard-muted'
            )

        with ui.grid().classes(
            'w-full grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4'
        ):
            _life_metric(
                'Total Income', _money(total_income) if has_income else 'No records',
                f'{len(income_rows)} recorded income transactions',
                'payments', '#ecfdf5', '#059669',
            )
            _life_metric(
                'Total Expenses', _money(total_expenses) if has_expenses else 'No records',
                f'{len(expense_rows)} recorded expense transactions',
                'shopping_bag', '#fff7ed', '#ea580c',
            )
            _life_metric(
                'Net Cash Flow', _money(net_cash_flow) if has_both else 'Insufficient records',
                'Recorded income minus recorded expenses',
                'account_balance_wallet', '#eff6ff', '#2563eb',
            )
            _life_metric(
                'Savings Rate', f'{savings_rate:.1f}%' if savings_rate is not None else 'Not available',
                'Net cash flow as a share of recorded income',
                'savings', '#f5f3ff', '#7c3aed',
            )

        _financial_cycle_section(income_rows, expense_rows)

        with ui.grid().classes('w-full grid-cols-1 xl:grid-cols-2 gap-4'):
            _financial_monthly_chart(income_rows, expense_rows)
            _income_type_chart(income_rows)

        with ui.grid().classes('w-full grid-cols-1 xl:grid-cols-2 gap-4'):
            _expense_category_chart(expense_rows)
            _financial_insights(income_rows, expense_rows, total_income, total_expenses)


def _financial_cycle_section(income_rows, expense_rows):
    """Summarize the app's 22nd-to-21st financial cycle without inventing zeros."""
    today = date.today()
    if today.day >= 22:
        current_start = date(today.year, today.month, 22)
        if today.month == 12:
            current_end = date(today.year + 1, 1, 21)
        else:
            current_end = date(today.year, today.month + 1, 21)
    else:
        if today.month == 1:
            current_start = date(today.year - 1, 12, 22)
        else:
            current_start = date(today.year, today.month - 1, 22)
        current_end = date(today.year, today.month, 21)

    previous_end = current_start - timedelta(days=1)
    if previous_end.day >= 22:
        previous_start = date(previous_end.year, previous_end.month, 22)
    else:
        if previous_end.month == 1:
            previous_start = date(previous_end.year - 1, 12, 22)
        else:
            previous_start = date(previous_end.year, previous_end.month - 1, 22)

    def period_total(rows, start, end):
        selected = [
            row for row in rows
            if start <= _record_date(row) <= end
        ]
        if not selected:
            return None, 0
        return sum(_number(row.get('Amount')) for row in selected), len(selected)

    current_income, current_income_count = period_total(income_rows, current_start, current_end)
    current_expenses, current_expense_count = period_total(expense_rows, current_start, current_end)
    previous_income, previous_income_count = period_total(income_rows, previous_start, previous_end)
    previous_expenses, previous_expense_count = period_total(expense_rows, previous_start, previous_end)

    current_net = (
        current_income - current_expenses
        if current_income is not None and current_expenses is not None
        else None
    )

    def comparison(current, previous):
        if current is None or previous is None:
            return 'Comparison unavailable'
        change = current - previous
        if previous == 0:
            return f'{change:+,.2f} vs previous cycle' if current != 0 else 'No change vs previous cycle'
        percentage = (change / abs(previous)) * 100
        return f'{change:+,.2f} ({percentage:+.1f}%) vs previous cycle'

    with ui.column().classes('dashboard-panel w-full p-4 md:p-5 gap-3'):
        ui.label('Current Financial Cycle').classes('text-lg dashboard-title')
        ui.label(
            f'{_format_date(current_start)} – {_format_date(current_end)} · compared with '
            f'{_format_date(previous_start)} – {_format_date(previous_end)}'
        ).classes('text-xs dashboard-muted')
        with ui.grid().classes('w-full grid-cols-1 md:grid-cols-3 gap-3'):
            _life_metric(
                'Cycle Income', _money(current_income) if current_income is not None else 'No records',
                f'{current_income_count} transactions · {comparison(current_income, previous_income)}',
                'trending_up', '#ecfdf5', '#059669',
            )
            _life_metric(
                'Cycle Expenses', _money(current_expenses) if current_expenses is not None else 'No records',
                f'{current_expense_count} transactions · {comparison(current_expenses, previous_expenses)}',
                'trending_down', '#fff7ed', '#ea580c',
            )
            _life_metric(
                'Cycle Net Cash Flow', _money(current_net) if current_net is not None else 'Insufficient records',
                'Income minus expenses in this cycle',
                'account_balance_wallet', '#eff6ff', '#2563eb',
            )


def _financial_monthly_chart(income_rows, expense_rows):
    monthly_income = {}
    monthly_expenses = {}
    for row in income_rows:
        month = _record_date(row).strftime('%Y-%m')
        monthly_income[month] = monthly_income.get(month, 0.0) + _number(row.get('Amount'))
    for row in expense_rows:
        month = _record_date(row).strftime('%Y-%m')
        monthly_expenses[month] = monthly_expenses.get(month, 0.0) + _number(row.get('Amount'))

    months = sorted(set(monthly_income) | set(monthly_expenses))[-12:]
    with ui.column().classes('dashboard-panel w-full p-4 md:p-5 gap-3'):
        ui.label('Income vs Expenses').classes('text-lg dashboard-title')
        ui.label('Monthly recorded transactions · last 12 months').classes(
            'text-xs dashboard-muted'
        )
        if not months:
            _empty_state('No financial history', 'Income and expense transactions will appear here when recorded.', 'bar_chart')
            return

        option = {
            'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
            'legend': {'bottom': 0, 'textStyle': {'color': '#64748b'}},
            'grid': {'left': 12, 'right': 16, 'top': 22, 'bottom': 48, 'containLabel': True},
            'xAxis': {
                'type': 'category', 'data': months,
                'axisLabel': {'color': '#8992a5', 'hideOverlap': True},
                'axisLine': {'lineStyle': {'color': '#e5e7eb'}},
            },
            'yAxis': {
                'type': 'value', 'min': 0,
                'axisLabel': {'color': '#8992a5'},
                'splitLine': {'lineStyle': {'color': '#eef0f5', 'type': 'dashed'}},
            },
            'series': [
                {
                    'name': 'Income', 'type': 'bar', 'barMaxWidth': 28,
                    'data': [monthly_income.get(month) for month in months],
                    'itemStyle': {'color': '#10b981', 'borderRadius': [5, 5, 0, 0]},
                },
                {
                    'name': 'Expenses', 'type': 'bar', 'barMaxWidth': 28,
                    'data': [monthly_expenses.get(month) for month in months],
                    'itemStyle': {'color': '#f97316', 'borderRadius': [5, 5, 0, 0]},
                },
            ],
        }
        ui.echart(option).classes('w-full h-80')
        ui.label('A missing bar means no transaction of that type was recorded for that month; it is not proof of zero activity.').classes(
            'text-[10px] dashboard-muted'
        )


def _income_type_chart(income_rows):
    totals = {}
    for row in income_rows:
        label = str(row.get('Type') or row.get('Source') or 'Unspecified').strip()
        amount = _number(row.get('Amount'))
        if amount is not None:
            totals[label] = totals.get(label, 0.0) + amount

    with ui.column().classes('dashboard-panel w-full p-4 md:p-5 gap-3'):
        ui.label('Income Composition').classes('text-lg dashboard-title')
        ui.label('Recorded income grouped by type').classes('text-xs dashboard-muted')
        if not totals:
            _empty_state('No income breakdown', 'Record income with a type or source to see its composition.', 'pie_chart')
            return
        entries = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        option = {
            'tooltip': {'trigger': 'item', 'valueFormatter': '{value}'},
            'legend': {'type': 'scroll', 'orient': 'vertical', 'right': 4, 'top': 'center', 'textStyle': {'color': '#64748b'}},
            'series': [{
                'name': 'Income', 'type': 'pie', 'radius': ['42%', '70%'],
                'center': ['36%', '50%'], 'avoidLabelOverlap': True,
                'itemStyle': {'borderColor': '#fff', 'borderWidth': 3, 'borderRadius': 6},
                'label': {'show': True, 'formatter': '{d}%', 'color': '#475569'},
                'data': [{'name': name, 'value': round(value, 2)} for name, value in entries],
            }],
        }
        ui.echart(option).classes('w-full h-80')


def _expense_category_chart(expense_rows):
    totals = {}
    for row in expense_rows:
        label = str(row.get('Category') or 'Unspecified').strip()
        amount = _number(row.get('Amount'))
        if amount is not None:
            totals[label] = totals.get(label, 0.0) + amount

    with ui.column().classes('dashboard-panel w-full p-4 md:p-5 gap-3'):
        ui.label('Expense Composition').classes('text-lg dashboard-title')
        ui.label('Recorded expenses grouped by category').classes('text-xs dashboard-muted')
        if not totals:
            _empty_state('No expense breakdown', 'Expense categories will appear after transactions are recorded.', 'pie_chart')
            return
        entries = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        option = {
            'tooltip': {'trigger': 'item', 'valueFormatter': '{value}'},
            'legend': {'type': 'scroll', 'orient': 'vertical', 'right': 4, 'top': 'center', 'textStyle': {'color': '#64748b'}},
            'series': [{
                'name': 'Expenses', 'type': 'pie', 'radius': ['42%', '70%'],
                'center': ['36%', '50%'], 'avoidLabelOverlap': True,
                'itemStyle': {'borderColor': '#fff', 'borderWidth': 3, 'borderRadius': 6},
                'label': {'show': True, 'formatter': '{d}%', 'color': '#475569'},
                'data': [{'name': name, 'value': round(value, 2)} for name, value in entries],
            }],
        }
        ui.echart(option).classes('w-full h-80')


def _financial_insights(income_rows, expense_rows, total_income, total_expenses):
    with ui.column().classes('dashboard-panel w-full p-4 md:p-5 gap-3'):
        ui.label('Financial Snapshot').classes('text-lg dashboard-title')
        ui.label('What the recorded transactions currently tell us').classes('text-xs dashboard-muted')
        if not income_rows and not expense_rows:
            _empty_state('No financial records', 'Add income and expense transactions to unlock financial comparisons.', 'insights')
            return

        _detail_row('Income transactions', len(income_rows))
        _detail_row('Expense transactions', len(expense_rows))
        if income_rows:
            average_income = total_income / len(income_rows)
            _detail_row('Average income transaction', _money(average_income))
        if expense_rows:
            average_expense = total_expenses / len(expense_rows)
            _detail_row('Average expense transaction', _money(average_expense))

        income_sources = {}
        for row in income_rows:
            source = str(row.get('Source') or 'Unspecified').strip()
            amount = _number(row.get('Amount'))
            if amount is not None:
                income_sources[source] = income_sources.get(source, 0.0) + amount
        if income_sources:
            source, amount = max(income_sources.items(), key=lambda item: item[1])
            _detail_row('Largest recorded income source', source)
            _detail_row('Amount from that source', _money(amount))

        expense_categories = {}
        for row in expense_rows:
            category = str(row.get('Category') or 'Unspecified').strip()
            amount = _number(row.get('Amount'))
            if amount is not None:
                expense_categories[category] = expense_categories.get(category, 0.0) + amount
        if expense_categories:
            category, amount = max(expense_categories.items(), key=lambda item: item[1])
            _detail_row('Largest expense category', category)
            _detail_row('Amount in that category', _money(amount))


# ==========================================================
# LIFE OVERVIEW
# ==========================================================

def _life_overview(data):
    health = _latest_record(data['health'])
    sleep = _latest_record(data['sleep'])
    activity = _latest_record(data['activities'])
    day = _latest_record(data['days'])
    event = _latest_record(data['events'])

    with ui.column().classes('w-full gap-4'):
        with ui.row().classes('items-center justify-between w-full'):
            ui.label('Health, Sleep & Daily Life').classes(
                'text-xl font-extrabold text-slate-900'
            )
            ui.label('Only recorded information is shown').classes(
                'text-xs dashboard-muted'
            )

        with ui.grid().classes(
            'w-full grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4'
        ):
            _life_metric(
                'Health records', str(len(data['health'])),
                'Recorded health entries', 'health_and_safety',
                '#fff1f2', '#e11d48',
            )
            _life_metric(
                'Sleep records', str(len(data['sleep'])),
                'Recorded sleep entries', 'bedtime',
                '#eef2ff', '#4f46e5',
            )
            _life_metric(
                'Activities', str(len(data['activities'])),
                'Recorded activities', 'directions_run',
                '#ecfdf5', '#059669',
            )
            _life_metric(
                'Events', str(len(data['events'])),
                'Recorded events', 'event',
                '#fff7ed', '#ea580c',
            )

        with ui.grid().classes('w-full grid-cols-1 lg:grid-cols-2 gap-4'):
            _health_panel(health)
            _sleep_panel(sleep)

        with ui.grid().classes('w-full grid-cols-1 lg:grid-cols-3 gap-4'):
            _day_panel(day)
            _activity_panel(activity)
            _event_panel(event)


def _life_metric(title, value, subtitle, icon, bg, color):
    with ui.column().classes('dashboard-metric gap-3'):
        with ui.row().classes('w-full items-center justify-between'):
            ui.label(title).classes(
                'text-sm font-semibold dashboard-muted'
            )

            with ui.element('div').classes('dashboard-icon').style(
                f'background:{bg};color:{color};'
            ):
                ui.icon(icon).classes('text-2xl')

        ui.label(value).classes('dashboard-value')
        ui.label(subtitle).classes('text-xs dashboard-muted')


# ==========================================================
# HEALTH
# ==========================================================

def _health_panel(record):
    with ui.column().classes(
        'dashboard-panel w-full p-4 md:p-5 gap-3'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('health_and_safety').classes(
                'text-2xl text-rose-500'
            )
            ui.label('Health').classes(
                'text-lg dashboard-title'
            )

        if not record:
            _empty_state(
                'No health records',
                'Health information has not been recorded yet.',
                'monitor_heart',
            )
            return

        ui.label(
            f"Last record: {_format_date(record.get('Date'))}"
        ).classes('text-xs dashboard-muted')

        _detail_row(
            'Health status',
            _display_value(record.get('Health_Status')),
        )

        _detail_row(
            'Energy level',
            _display_value(record.get('Energy_Level'), ' / 10'),
        )

        _detail_row(
            'Severity',
            _display_value(record.get('Severity'), ' / 5'),
        )

        _detail_row(
            'Symptoms',
            _display_value(record.get('Symptoms')),
        )

        _detail_row(
            'Physical activity',
            _display_value(record.get('Physical_Activity')),
        )

        _detail_row(
            'Sugar intake',
            _display_value(record.get('Sugar_Intake')),
        )


# ==========================================================
# SLEEP
# ==========================================================

def _sleep_panel(record):
    with ui.column().classes(
        'dashboard-panel w-full p-4 md:p-5 gap-3'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('bedtime').classes(
                'text-2xl text-indigo-500'
            )
            ui.label('Sleep').classes(
                'text-lg dashboard-title'
            )

        if not record:
            _empty_state(
                'No sleep records',
                'Sleep information has not been recorded yet.',
                'bedtime',
            )
            return

        duration = _number(record.get('Duration_Minutes'))

        duration_text = (
            f'{duration / 60:.1f} hours'
            if duration is not None else 'Not recorded'
        )

        ui.label(
            f"Last record: {_format_date(record.get('Date'))}"
        ).classes('text-xs dashboard-muted')

        _detail_row('Duration', duration_text)

        _detail_row(
            'Sleep quality',
            _display_value(record.get('Sleep_Quality'), ' / 10'),
        )

        _detail_row(
            'Continuity',
            _display_value(record.get('Continuity')),
        )

        _detail_row(
            'Awakenings',
            _display_value(record.get('Awakenings')),
        )

        _detail_row(
            'Stress before sleep',
            _display_value(record.get('Stress_Before_Sleep')),
        )

        _detail_row(
            'Sleep type',
            _display_value(record.get('Sleep_Type')),
        )


# ==========================================================
# DAILY CONTEXT
# ==========================================================

def _day_panel(record):
    with ui.column().classes(
        'dashboard-panel w-full p-4 gap-3'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('today').classes(
                'text-xl text-blue-500'
            )
            ui.label('Daily Context').classes(
                'font-bold text-slate-800'
            )

        if not record:
            _empty_state(
                'No day records',
                'No daily context has been recorded.',
                'today',
            )
            return

        ui.label(
            _format_date(record.get('Date'))
        ).classes('text-xs dashboard-muted')

        _detail_row(
            'Day type',
            _display_value(record.get('Day_Type')),
        )

        _detail_row(
            'Work status',
            _display_value(record.get('Work_Status')),
        )

        _detail_row(
            'Stress level',
            _display_value(record.get('Stress_Level')),
        )

        _detail_row(
            'Health impact',
            _display_value(record.get('Health_Impact')),
        )

        _detail_row(
            'Travel',
            _display_value(record.get('Travel')),
        )

        _detail_row(
            'Location',
            _display_value(record.get('Location')),
        )


# ==========================================================
# ACTIVITIES
# ==========================================================

def _activity_panel(record):
    with ui.column().classes(
        'dashboard-panel w-full p-4 gap-3'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('directions_run').classes(
                'text-xl text-emerald-500'
            )
            ui.label('Latest Activity').classes(
                'font-bold text-slate-800'
            )

        if not record:
            _empty_state(
                'No activities',
                'No activities have been recorded.',
                'directions_run',
            )
            return

        ui.label(
            _format_date(record.get('Date'))
        ).classes('text-xs dashboard-muted')

        _detail_row(
            'Activity',
            _display_value(record.get('Activity_Type')),
        )

        _detail_row(
            'Duration',
            _display_value(record.get('Duration_Minutes'), ' min'),
        )

        _detail_row(
            'Actual',
            'Yes' if record.get('Actual') == 1 else 'No',
        )

        _detail_row(
            'Planned',
            'Yes' if record.get('Planned') == 1 else 'No',
        )

        _detail_row(
            'Location',
            _display_value(record.get('Location')),
        )


# ==========================================================
# EVENTS
# ==========================================================

def _event_panel(record):
    with ui.column().classes(
        'dashboard-panel w-full p-4 gap-3'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('event').classes(
                'text-xl text-orange-500'
            )
            ui.label('Latest Event').classes(
                'font-bold text-slate-800'
            )

        if not record:
            _empty_state(
                'No events',
                'No events have been recorded.',
                'event_busy',
            )
            return

        ui.label(
            _format_date(record.get('Date'))
        ).classes('text-xs dashboard-muted')

        _detail_row(
            'Event type',
            _display_value(record.get('Event_Type')),
        )

        _detail_row(
            'Time',
            _display_value(record.get('Time')),
        )

        _detail_row(
            'Description',
            _display_value(record.get('Description')),
        )


# ==========================================================
# SHARED DETAIL ROW
# ==========================================================

def _detail_row(label, value):
    with ui.row().classes(
        'w-full items-start justify-between gap-3'
    ):
        ui.label(label).classes('text-xs dashboard-muted')
        ui.label(str(value)).classes(
            'text-xs font-semibold text-slate-800 text-right'
        )


# ==========================================================
# DATA
# ==========================================================

def _load_forecast():
    """Evaluate completed forecasts, then request the next 30 days."""
    try:
        evaluation_result = evaluate_pending_forecasts()
        result = generate_expense_forecast(days=30)
        if not isinstance(result, dict):
            return {'status': 'invalid', 'forecast': [], 'error': 'Unexpected forecast response.'}
        result['historical_evaluation'] = evaluation_result
        return result
    except Exception as exc:
        return {'status': 'invalid', 'forecast': [], 'error': str(exc)}

def _load_active_life_predictions():
    """Load 30-day forecasts for every active daily target except expenses."""
    results = {}

    try:
        target_names = get_target_names()
    except Exception:
        return results

    for target_name in target_names:
        # Dashboard daily forecasts use 1-day target models only.
        if not target_name.endswith('_1D'):
            continue

        if target_name == 'Target_Expense_Total_1D':
            continue

        try:
            if not get_active_model_version(target_name):
                continue

            result = generate_expense_forecast(
                days=30,
                target_name=target_name,
                value_key='Predicted_Value',
            )

            if not isinstance(result, dict) or result.get('status') != 'valid':
                continue

            rows = result.get('forecast') or []

            if not rows:
                continue

            results[target_name] = {
                'forecast': rows,
                'task_type': get_target_task(target_name),
                'version': result.get('version'),
            }

        except Exception as exc:
            print(f'Dashboard prediction error for {target_name}: {exc}')

    return results

def _get_today_expense(analysis):
    """Sum only expense records dated today; do not infer missing records."""
    today = date.today()
    total = 0.0
    for expense in analysis.get('recent_expenses') or []:
        value = expense.get('Date')
        if isinstance(value, str):
            try:
                value = date.fromisoformat(value[:10])
            except ValueError:
                continue
        if isinstance(value, datetime):
            value = value.date()
        if value == today:
            amount = _number(expense.get('Amount'))
            if amount is not None:
                total += amount
    return total


# ==========================================================
# HEADER AND METRICS
# ==========================================================

def _page_header():
    with ui.row().classes('dashboard-hero w-full items-center justify-between gap-4 flex-wrap'):
        with ui.column().classes('gap-1'):
            ui.label('Personal Life Intelligence').classes('text-2xl md:text-3xl font-extrabold')
            ui.label('Understand your finances, health, sleep and daily patterns in one place.').classes(
                'text-sm md:text-base'
            ).style('color:rgba(255,255,255,.82)')
        ui.button(
            'Explore predictions',
            icon='trending_up',
            on_click=lambda: ui.navigate.to('/predictions'),
        ).props('unelevated no-caps').classes(
            'bg-white text-indigo-700 font-bold px-4 py-2 rounded-xl'
        )


def _key_metrics(*, summary, forecast, analysis):
    metrics = [
        ('Today', _money(_get_today_expense(analysis)), 'Actual spending', 'today',
         '#eef2ff', '#4f46e5'),
        ('Next 7 days', _money(_forecast_total(forecast[:7])), 'Predicted spending',
         'date_range', '#ecfdf5', '#059669'),
        ('Next 30 days', _money(_forecast_total(forecast[:30])), 'Forecast total',
         'calendar_month', '#fff7ed', '#ea580c'),
        ('Current balance', _money(summary.get('balance')), 'Income minus expenses',
         'account_balance_wallet', '#f5f3ff', '#7c3aed'),
    ]

    with ui.grid().classes('w-full grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4'):
        for title, value, subtitle, icon, bg, color in metrics:
            with ui.column().classes('dashboard-metric gap-3'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label(title).classes('text-sm font-semibold dashboard-muted')
                    with ui.element('div').classes('dashboard-icon').style(
                        f'background:{bg}; color:{color};'
                    ):
                        ui.icon(icon).classes('text-2xl')
                ui.label(value).classes('dashboard-value')
                ui.label(subtitle).classes('text-xs dashboard-muted')


# ==========================================================
# FORECAST CHART
# ==========================================================

def _forecast_section(*, forecast):
    with ui.column().classes('dashboard-panel xl:col-span-2 w-full p-4 md:p-5 gap-3'):
        with ui.row().classes('w-full items-center justify-between flex-wrap gap-2'):
            with ui.column().classes('gap-0'):
                ui.label('Expense forecast').classes('text-lg dashboard-title')
                ui.label('Daily predicted spending over the next 30 days').classes(
                    'text-xs dashboard-muted'
                )
            ui.button(
                'Full details', icon='arrow_forward',
                on_click=lambda: ui.navigate.to('/predictions'),
            ).props('flat no-caps').classes('text-indigo-600')

        if not forecast:
            _empty_state(
                'Forecast is unavailable',
                'The system could not generate a valid forecast at this time.',
                'show_chart',
            )
            return

        dates = [_chart_date(row.get('Date')) for row in forecast]
        values = [_safe_chart_number(row.get('Predicted_Expense')) for row in forecast]

        option = {
            'animation': True,
            'tooltip': {
                'trigger': 'axis',
                'valueFormatter': '{value}',
            },
            'grid': {'left': 12, 'right': 18, 'top': 24, 'bottom': 28, 'containLabel': True},
            'xAxis': {
                'type': 'category',
                'data': dates,
                'boundaryGap': False,
                'axisLine': {'lineStyle': {'color': '#e5e7eb'}},
                'axisLabel': {'color': '#8992a5', 'hideOverlap': True},
            },
            'yAxis': {
                'type': 'value',
                'min': 0,
                'axisLabel': {'color': '#8992a5'},
                'splitLine': {'lineStyle': {'color': '#eef0f5', 'type': 'dashed'}},
            },
            'series': [{
                'name': 'Predicted expense',
                'type': 'line',
                'smooth': True,
                'symbol': 'circle',
                'symbolSize': 7,
                'data': values,
                'lineStyle': {'width': 3, 'color': '#6366f1'},
                'itemStyle': {'color': '#6366f1', 'borderColor': '#fff', 'borderWidth': 2},
                'areaStyle': {
                    'color': {
                        'type': 'linear', 'x': 0, 'y': 0, 'x2': 0, 'y2': 1,
                        'colorStops': [
                            {'offset': 0, 'color': 'rgba(99,102,241,.25)'},
                            {'offset': 1, 'color': 'rgba(99,102,241,.015)'},
                        ],
                    },
                },
            }],
        }
        ui.echart(option).classes('w-full h-72 md:h-80')


# ==========================================================
# AI AND RELIABILITY STATUS
# ==========================================================

def _ai_status_section(*, forecast_result, forecast):
    valid = bool(forecast) and forecast_result.get('status') == 'valid'

    state_color = '#059669' if valid else '#d97706'
    state_bg = '#ecfdf5' if valid else '#fffbeb'
    state_text = 'Forecast available' if valid else 'Forecast unavailable'

    reliability_row = _best_reliability_row(forecast)

    with ui.column().classes(
        'dashboard-panel w-full p-4 md:p-5 gap-4'
    ):
        with ui.row().classes('items-center gap-3'):
            with ui.element('div').classes('dashboard-icon').style(
                'background:#eef2ff;color:#4f46e5;'
            ):
                ui.icon('psychology').classes('text-2xl')

            with ui.column().classes('gap-0'):
                ui.label('Prediction system').classes(
                    'text-lg dashboard-title'
                )
                ui.label('Active model monitoring').classes(
                    'text-xs dashboard-muted'
                )

        with ui.row().classes('items-center justify-between'):
            ui.label('Generation status').classes(
                'text-sm dashboard-muted'
            )
            ui.label(state_text).classes(
                'dashboard-pill'
            ).style(
                f'background:{state_bg};color:{state_color};'
            )

        ui.separator()

        ui.label('MODEL RELIABILITY').classes(
            'text-xs font-extrabold tracking-wider text-indigo-600'
        )

        if reliability_row:
            _render_prediction_reliability(
                reliability_row,
                compact=False,
            )
        else:
            _render_prediction_reliability(
                {},
                compact=False,
            )

        if forecast_result.get('error'):
            ui.label(
                'Forecast detail: ' + str(forecast_result['error'])
            ).classes('text-xs text-amber-700')
    


# ==========================================================
# UPCOMING DAYS
# ==========================================================

def _upcoming_predictions(*, forecast):
    with ui.column().classes('w-full gap-3'):
        with ui.row().classes('w-full items-end justify-between flex-wrap gap-2'):
            with ui.column().classes('gap-0'):
                ui.label('Coming up').classes('text-lg dashboard-title')
                ui.label('Individual daily forecasts for the next seven days').classes(
                    'text-xs dashboard-muted'
                )
            ui.button(
                'View all', icon='arrow_forward',
                on_click=lambda: ui.navigate.to('/predictions'),
            ).props('flat no-caps').classes('text-indigo-600')

        if not forecast:
            _empty_state('No daily forecasts', 'There are no forecast values to display.', 'event_busy')
            return

        with ui.grid().classes('w-full grid-cols-1 sm:grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3'):
            for index, row in enumerate(forecast[:7]):
                with ui.column().classes('gap-2 p-2'):
                    with ui.row().classes('w-full items-center justify-between'):
                        ui.label(_format_date(row.get('Date'))).classes(
                            'text-xs font-bold text-slate-700'
                        )
                        ui.icon('auto_awesome').classes(
                            'text-indigo-500' if index == 0 else 'text-slate-300'
                        )
                    ui.label(_money(row.get('Predicted_Expense'))).classes(
                        'text-lg font-extrabold text-slate-900'
                    )
                    _render_prediction_reliability(row, compact=True)


# ==========================================================
# HORIZONS
# ==========================================================

def _forecast_horizons(*, forecast):
    sections = [
        ('Days 1–7', 'Near-term outlook', 'calendar_today', forecast[:7], '#eef2ff', '#4f46e5'),
        ('Days 8–15', 'Mid-range outlook', 'date_range', forecast[7:15], '#ecfdf5', '#059669'),
        ('Days 16–30', 'Extended outlook', 'calendar_month', forecast[15:30], '#fff7ed', '#ea580c'),
    ]

    with ui.column().classes('w-full gap-3'):
        ui.label('Forecast horizons').classes('text-lg dashboard-title')
        ui.label('Predicted expense totals across different time windows').classes(
            'text-xs dashboard-muted'
        )
        with ui.grid().classes('w-full grid-cols-1 md:grid-cols-3 gap-4'):
            for title, subtitle, icon, rows, bg, color in sections:
                with ui.column().classes('p-3 gap-3'):
                    with ui.row().classes('items-center gap-3'):
                        with ui.element('div').classes('dashboard-icon').style(
                            f'background:{bg};color:{color};'
                        ):
                            ui.icon(icon).classes('text-xl')
                        with ui.column().classes('gap-0'):
                            ui.label(title).classes('font-bold text-slate-800')
                            ui.label(subtitle).classes('text-xs dashboard-muted')
                    ui.label(_money(_forecast_total(rows))).classes(
                        'text-2xl font-extrabold text-slate-900'
                    )
                    ui.label(f'{len(rows)} of {len(rows)} forecast days available').classes(
                        'text-xs dashboard-muted'
                    )


# ==========================================================
# RELIABILITY AND UTILITIES
# ==========================================================

def _best_reliability_row(rows):
    """Select an actual reliability result, never inventing one."""
    rows = rows or []

    evaluated = [
        row for row in rows
        if isinstance(row, dict)
        and row.get('reliability_available')
        and _number(row.get('relative_error')) is not None
    ]

    if evaluated:
        return evaluated[0]

    if rows:
        return max(
            rows,
            key=lambda row: _safe_int(
                row.get('reliability_sample_count')
            ),
        )

    return {}


def _reliability_details(row):
    """Build reliability wording from the model's evaluation evidence."""
    row = row or {}

    count = _safe_int(row.get('reliability_sample_count'))
    error = _number(row.get('relative_error'))
    available = bool(row.get('reliability_available'))

    if not available or error is None:
        return {
            'level': 'Not established',
            'color': '#b45309',
            'background': '#fffbeb',
            'error': None,
            'count': count,
            'description': (
                'Not enough evaluated predictions to establish reliability.'
                if count < 10
                else 'Reliability evaluation is not currently available.'
            ),
        }

    level = str(row.get('reliability_level') or '').lower()

    labels = {
        'excellent': ('Excellent', '#047857', '#ecfdf5'),
        'good': ('Good', '#15803d', '#f0fdf4'),
        'moderate': ('Moderate', '#b45309', '#fffbeb'),
        'low': ('Low', '#b91c1c', '#fef2f2'),
    }

    # Derive the label from the measured error if the service
    # did not provide a recognized reliability level.
    if level not in labels:
        if error <= 5:
            level = 'excellent'
        elif error <= 10:
            level = 'good'
        elif error <= 20:
            level = 'moderate'
        else:
            level = 'low'

    label, color, background = labels[level]

    return {
        'level': label,
        'color': color,
        'background': background,
        'error': error,
        'count': count,
        'description': 'Historical evaluation evidence',
    }


def _render_prediction_reliability(row, compact=False):
    details = _reliability_details(row)

    level = details['level']
    color = details['color']
    background = details['background']
    error = details['error']
    count = details['count']

    if compact:
        with ui.column().classes('w-full gap-1 mt-1'):
            ui.label(level).classes(
                'text-xs font-extrabold'
            ).style(f'color:{color}')

            ui.label(
                f'{error:.1f}% error' if error is not None
                else 'Reliability unknown'
            ).classes('text-[10px] dashboard-muted')

            ui.label(
                f'{count} evaluated samples'
                if count else 'No evaluation evidence yet'
            ).classes('text-[10px] dashboard-muted')

        return

    with ui.column().classes(
        'w-full rounded-xl p-4 gap-3'
    ).style(
        f'background:{background};'
        f'border:1px solid {color}33;'
    ):
        with ui.row().classes(
            'w-full items-center justify-between flex-wrap gap-2'
        ):
            with ui.column().classes('gap-0'):
                ui.label('Prediction reliability').classes(
                    'text-sm font-extrabold text-slate-800'
                )
                ui.label(
                    'Based on historical model evaluation'
                ).classes('text-xs dashboard-muted')

            ui.label(level).classes(
                'dashboard-pill'
            ).style(
                f'background:white;color:{color};'
                f'border:1px solid {color}55;'
                'font-size:12px;padding:7px 13px;'
            )

        if error is not None:
            with ui.row().classes(
                'w-full items-end justify-between flex-wrap gap-3'
            ):
                with ui.column().classes('gap-0'):
                    ui.label('Relative error').classes(
                        'text-xs dashboard-muted'
                    )
                    ui.label(f'{error:.2f}%').classes(
                        'text-2xl font-extrabold'
                    ).style(f'color:{color}')

                with ui.column().classes('gap-0'):
                    ui.label('Evaluation samples').classes(
                        'text-xs dashboard-muted'
                    )
                    ui.label(f'{count:,}').classes(
                        'text-2xl font-extrabold text-slate-800'
                    )

            ui.label(
                f'Based on {count} evaluated predictions.'
            ).classes('text-xs font-semibold').style(
                f'color:{color}'
            )

        else:
            ui.label(details['description']).classes(
                'text-sm font-semibold'
            ).style(f'color:{color}')

            ui.label(
                f'{count} evaluated predictions available.'
                if count else
                'Waiting for actual results to evaluate this model.'
            ).classes('text-xs dashboard-muted')

def _forecast_total(rows):
    return sum(
        value for row in rows
        if (value := _number(row.get('Predicted_Expense'))) is not None
    )


def _number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
        return result if isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _safe_chart_number(value):
    number = _number(value)
    return number if number is not None else 0


def _safe_int(value):
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _money(value):
    number = _number(value)

    if number is None:
        return '—'

    formatted = f'{number:,.2f}'

    if _CURRENCY_CODE:
        return f'{formatted} {_CURRENCY_CODE}'

    return formatted

    

def _format_date(value):
    if value is None:
        return 'Date unavailable'
    if hasattr(value, 'strftime'):
        return value.strftime('%d %b')
    try:
        return date.fromisoformat(str(value)[:10]).strftime('%d %b')
    except (TypeError, ValueError):
        return str(value)


def _chart_date(value):
    if value is None:
        return ''
    if hasattr(value, 'strftime'):
        return value.strftime('%d %b')
    try:
        return date.fromisoformat(str(value)[:10]).strftime('%d %b')
    except (TypeError, ValueError):
        return str(value)


def _empty_state(title, message, icon):
    with ui.column().classes('w-full items-center justify-center py-10 gap-2'):
        ui.icon(icon).classes('text-4xl text-slate-300')
        ui.label(title).classes('font-bold text-slate-700')
        ui.label(message).classes('text-sm dashboard-muted text-center')

def _prediction_domain(target_name):
    name = target_name.lower()

    if any(x in name for x in ('expense', 'income', 'balance', 'financial')):
        return 'Financial'

    if any(x in name for x in ('health', 'sleep', 'stress', 'energy')):
        return 'Health & Sleep'

    if any(x in name for x in ('activity', 'behavior', 'busy', 'working')):
        return 'Activities & Behavior'

    if 'event' in name:
        return 'Events'

    if 'location' in name:
        return 'Location'

    if 'travel' in name:
        return 'Travel'

    return 'Patterns & Other'


def _prediction_display_name(target_name):
    name = target_name.replace('Target_', '')

    for horizon in (
        '_1D', '_2D', '_3D', '_4D', '_5D', '_6D', '_7D',
        '_8_15D', '_16_30D', '_30D',
    ):
        if name.endswith(horizon):
            name = name[:-len(horizon)]
            break

    return name.replace('_', ' ')



def _format_prediction_value(value, task_type, target_name=None):
    if value is None:
        return 'Unavailable'

    if task_type == 'regression':
        number = _number(value)

        if number is None:
            return 'Unavailable'

        if target_name and target_name.startswith((
            'Target_Expense_Days_',
            'Target_Income_Days_',
        )):
            return f'{number:,.2f} (day-indicator)'

        if target_name and target_name.startswith((
            'Target_Expense_Total_',
            'Target_Income_Total_',
            'Target_Balance_',
        )):
            return _money(number)

        return f'{number:,.2f}'

    if task_type == 'classification':
        if isinstance(value, bool):
            return 'Yes' if value else 'No'

        number = _number(value)

        if number is not None:
            if number == 1:
                return 'Yes'
            if number == 0:
                return 'No'

        normalized = str(value).strip().lower()

        if normalized in ('true', 'yes'):
            return 'Yes'

        if normalized in ('false', 'no'):
            return 'No'

        if normalized in ('1', '1.0'):
            return 'Yes'

        if normalized in ('0', '0.0'):
            return 'No'

    if task_type == 'categorical':
        return str(value)

    return str(value)


def _life_predictions_section(predictions):

    with ui.column().classes('w-full gap-5'):

        ui.label('Life Intelligence Forecasts').classes(
            'text-xl font-extrabold text-slate-900'
        )

        ui.label(
            '30-day forecasts generated by currently active daily models'
        ).classes('text-xs dashboard-muted')

        if not predictions:
            _empty_state(
                'No active prediction models',
                'Train and activate models to see predictions across your life domains.',
                'psychology',
            )
            return

        grouped = {}

        for target_name, data in predictions.items():
            domain = _prediction_domain(target_name)
            grouped.setdefault(domain, []).append((target_name, data))

        for domain, items in grouped.items():

            ui.label(domain).classes(
                'text-lg font-bold text-slate-800'
            )

            for target_name, data in items:

                rows = data.get('forecast') or []
                task_type = data.get('task_type')
                version = data.get('version') or 'Unknown'
                title = _prediction_display_name(target_name)

                if not rows:
                    continue

                with ui.column().classes(
                    'dashboard-panel w-full p-4 md:p-5 gap-4'
                ):

                    with ui.row().classes(
                        'w-full items-center justify-between flex-wrap gap-2'
                    ):
                        with ui.column().classes('gap-0'):
                            ui.label(title).classes(
                                'text-lg font-bold text-slate-800'
                            )
                            ui.label(
                                f'Active model: {version} · {task_type}'
                            ).classes('text-xs dashboard-muted')

                            _render_prediction_reliability(
                                _best_reliability_row(rows),
                                compact=False,
                            )

                        ui.label('30 DAYS').classes(
                            'dashboard-pill'
                        ).style(
                            'background:#eef2ff;color:#4f46e5;'
                        )

                    
                    if task_type == 'regression':

                        is_money_target = target_name.startswith((
                            'Target_Expense_Total_',
                            'Target_Income_Total_',
                            'Target_Balance_',
                        ))

                        is_day_indicator = target_name.startswith((
                            'Target_Expense_Days_',
                            'Target_Income_Days_',
                        ))

                        values = [
                            _number(row.get('Predicted_Value'))
                            for row in rows
                        ]

                        valid_values = [
                            value for value in values
                            if value is not None
                        ]

                        if valid_values:

                            if is_money_target or is_day_indicator:

                                with ui.grid().classes(
                                    'w-full grid-cols-1 sm:grid-cols-2 gap-3'
                                ):
                                    for period, subset in (
                                        ('Next 7 days', rows[:7]),
                                        ('Next 30 days', rows[:30]),
                                    ):
                                        total = sum(
                                            value
                                            for row in subset
                                            if (
                                                value := _number(
                                                    row.get('Predicted_Value')
                                                )
                                            ) is not None
                                        )

                                        with ui.column().classes(
                                            'dashboard-mini gap-1'
                                        ):
                                            ui.label(period).classes(
                                                'text-xs dashboard-muted'
                                            )

                                            if is_money_target:
                                                ui.label(
                                                    _money(total)
                                                ).classes(
                                                    'text-xl font-extrabold text-indigo-700'
                                                )
                                            else:
                                                ui.label(
                                                    f'{total:,.2f}'
                                                ).classes(
                                                    'text-xl font-extrabold text-indigo-700'
                                                )

                                                ui.label(
                                                    'Predicted day-indicator total'
                                                ).classes(
                                                    'text-xs dashboard-muted'
                                                )

                            dates = [
                                _chart_date(row.get('Date'))
                                for row in rows
                            ]

                            chart_values = [
                                _safe_chart_number(
                                    row.get('Predicted_Value')
                                )
                                for row in rows
                            ]

                            if is_money_target:
                                unit_label = 'Currency'
                            elif is_day_indicator:
                                unit_label = 'Day-indicator scale'
                            else:
                                unit_label = 'Predicted value'

                            option = {
                                'tooltip': {'trigger': 'axis'},
                                'grid': {
                                    'left': 15,
                                    'right': 15,
                                    'top': 35,
                                    'bottom': 25,
                                    'containLabel': True,
                                },
                                'xAxis': {
                                    'type': 'category',
                                    'data': dates,
                                    'axisLabel': {
                                        'color': '#8992a5',
                                        'hideOverlap': True,
                                    },
                                },
                                'yAxis': {
                                    'type': 'value',
                                    'name': unit_label,
                                    'nameTextStyle': {
                                        'color': '#8992a5',
                                    },
                                    'axisLabel': {
                                        'color': '#8992a5',
                                    },
                                },
                                'series': [{
                                    'name': title,
                                    'type': 'line',
                                    'smooth': True,
                                    'data': chart_values,
                                    'symbolSize': 6,
                                    'lineStyle': {
                                        'width': 3,
                                        'color': '#6366f1',
                                    },
                                    'areaStyle': {'opacity': 0.10},
                                }],
                            }

                            ui.echart(option).classes('w-full h-64')



                    ui.label('Daily predictions').classes(
                        'text-sm font-bold text-slate-800'
                    )

                    with ui.grid().classes(
                        'w-full grid-cols-1 sm:grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3'
                    ):
                        for row in rows[:7]:

                            value = row.get('Predicted_Value')

                            with ui.column().classes(
                                'dashboard-mini gap-2'
                            ):
                                ui.label(
                                    _format_date(row.get('Date'))
                                ).classes('text-xs font-bold text-slate-700')

                                ui.label(
                                    _format_prediction_value(
                                        value,
                                        task_type,
                                        target_name,
                                    )
                                ).classes(
                                    'text-base font-extrabold text-indigo-700'
                                )

                                _render_prediction_reliability(
                                    row,
                                    compact=True,
                                )

                    ui.label(
                        f'{len(rows)} forecast entries · Model version {version}'
                    ).classes('text-xs dashboard-muted')



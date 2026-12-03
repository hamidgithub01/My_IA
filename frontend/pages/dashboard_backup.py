from datetime import date, datetime
from math import isfinite

from nicegui import ui

from frontend.services.analysis_service import get_analysis_data
from frontend.services.prediction_service import (
    evaluate_pending_forecasts,
    generate_expense_forecast,
)


# ==========================================================
# DASHBOARD
# ==========================================================

def dashboard_page():
    """Render the financial dashboard using real application data."""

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

    analysis = get_analysis_data() or {}
    forecast_result = _load_forecast()
    summary = analysis.get('summary') or {}
    forecast = forecast_result.get('forecast') or []

    with ui.column().classes('dashboard-page w-full gap-5'):
        _page_header()

        _key_metrics(
            summary=summary,
            forecast=forecast,
            analysis=analysis,
        )

        with ui.grid().classes('w-full grid-cols-1 xl:grid-cols-3 gap-5'):
            _forecast_section(forecast=forecast)
            _ai_status_section(forecast_result=forecast_result, forecast=forecast)

        _upcoming_predictions(forecast=forecast)
        _forecast_horizons(forecast=forecast)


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
            ui.label('Financial Overview').classes('text-2xl md:text-3xl font-extrabold')
            ui.label('A clear view of your spending today and what may come next.').classes(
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
    rows_with_evidence = [
        row for row in forecast
        if row.get('reliability_available') and row.get('relative_error') is not None
    ]
    sample_count = max(
        (_safe_int(row.get('reliability_sample_count')) for row in forecast),
        default=0,
    )

    with ui.column().classes('dashboard-panel w-full p-4 md:p-5 gap-4'):
        with ui.row().classes('items-center gap-3'):
            with ui.element('div').classes('dashboard-icon').style(
                'background:#eef2ff;color:#4f46e5;'
            ):
                ui.icon('psychology').classes('text-2xl')
            with ui.column().classes('gap-0'):
                ui.label('Prediction system').classes('text-lg dashboard-title')
                ui.label('Live forecast status').classes('text-xs dashboard-muted')

        state_color = '#059669' if valid else '#d97706'
        state_bg = '#ecfdf5' if valid else '#fffbeb'
        state_text = 'Forecast available' if valid else 'Forecast unavailable'
        with ui.row().classes('items-center justify-between'):
            ui.label('Generation status').classes('text-sm dashboard-muted')
            ui.label(state_text).classes('dashboard-pill').style(
                f'background:{state_bg};color:{state_color};'
            )

        ui.separator().style('background:#edf0f5')

        with ui.column().classes('gap-1'):
            ui.label('Reliability evidence').classes('text-sm font-bold text-slate-800')
            if rows_with_evidence:
                errors = [_number(row.get('relative_error')) for row in rows_with_evidence]
                errors = [value for value in errors if value is not None]
                average_error = sum(errors) / len(errors) if errors else None
                ui.label(
                    f'{len(rows_with_evidence)} forecast entries have evaluation evidence'
                ).classes('text-sm text-slate-700')
                if average_error is not None:
                    ui.label(f'Average relative error: {average_error:.1f}%').classes(
                        'text-sm font-semibold text-indigo-700'
                    )
            else:
                ui.label('Reliability is not established yet.').classes(
                    'text-sm font-semibold text-amber-700'
                )
                ui.label(
                    f'{sample_count} comparable evaluations currently available across forecast records.'
                ).classes('text-xs dashboard-muted')

        if forecast_result.get('error'):
            ui.label('Forecast detail: ' + str(forecast_result['error'])).classes(
                'text-xs text-amber-700'
            )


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
                with ui.column().classes('dashboard-mini gap-2'):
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
                with ui.column().classes('dashboard-panel p-4 gap-3'):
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

def _render_prediction_reliability(row, compact=False):
    level = str(row.get('reliability_level') or 'unknown').lower()
    available = bool(row.get('reliability_available'))
    count = _safe_int(row.get('reliability_sample_count'))
    error = _number(row.get('relative_error'))

    if not available or error is None:
        label, color = 'Not evaluated', '#8a93a5'
        detail = f'{count} evaluated samples' if count else 'Awaiting actual results'
    else:
        labels = {
            'excellent': ('Excellent', '#059669'),
            'good': ('Good', '#16a34a'),
            'moderate': ('Moderate', '#d97706'),
            'low': ('Low', '#dc2626'),
        }
        label, color = labels.get(level, ('Evaluated', '#4f46e5'))
        detail = f'{error:.1f}% avg. relative error · {count} samples'

    with ui.row().classes('items-center justify-between w-full gap-2'):
        ui.label(label).classes('text-xs font-bold').style(f'color:{color}')
        if not compact:
            ui.label(detail).classes('text-xs dashboard-muted')
    if compact:
        ui.label(detail).classes('text-[10px] dashboard-muted')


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
    return f'{number:,.2f}' if number is not None else '—'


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

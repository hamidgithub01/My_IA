
from datetime import date

from nicegui import ui

from frontend.components.cards import app_card

from services.data.days import get_day
from services.data.expenses import get_expenses_date
from services.data.income import get_income_date
from services.data.health import get_health_record_date
from services.data.sleep import get_sleep_records_date
from services.data.activities import get_activities_date
from services.data.events import get_events_date
from services.data.travel import get_travel_date

from services.data.daily_tracking import (
    get_daily_tracking_status,
    start_review,
    complete_review,
    confirm_none,
    mark_not_required,
)

SECTIONS = [
    {
        'key': 'days',
        'title': 'Days',
        'icon': 'calendar_today',
        'description': 'Daily context and general information.',
        'loader': get_day,
    },
    {
        'key': 'expenses',
        'title': 'Expenses',
        'icon': 'payments',
        'description': 'Expenses recorded for this date.',
        'loader': get_expenses_date,
    },
    {
        'key': 'income',
        'title': 'Income',
        'icon': 'account_balance',
        'description': 'Income recorded for this date.',
        'loader': get_income_date,
    },
    {
        'key': 'health',
        'title': 'Health',
        'icon': 'favorite',
        'description': 'Health information for this date.',
        'loader': get_health_record_date,
    },
    {
        'key': 'sleep',
        'title': 'Sleep',
        'icon': 'bedtime',
        'description': 'Sleep records for this date.',
        'loader': get_sleep_records_date,
    },
    {
        'key': 'activities',
        'title': 'Activities',
        'icon': 'directions_run',
        'description': 'Activities recorded for this date.',
        'loader': get_activities_date,
    },
    {
        'key': 'events',
        'title': 'Events',
        'icon': 'event',
        'description': 'Events recorded for this date.',
        'loader': get_events_date,
    },
    {
        'key': 'travel',
        'title': 'Travel',
        'icon': 'flight',
        'description': 'Trips overlapping this date.',
        'loader': get_travel_date,
    },
]


def format_field_name(name):
    return name.replace('_', ' ').replace('ID', 'ID').title()


def format_field_value(value):

    if value is None:
        return 'Not specified'

    if isinstance(value, bool):
        return 'Yes' if value else 'No'

    if hasattr(value, 'isoformat'):
        return value.isoformat()

    return str(value)


def normalize_records(data):

    if data is None:
        return []

    if isinstance(data, dict):
        return [data]

    if isinstance(data, (list, tuple)):
        return list(data)

    return []


def load_section_data(selected_date):

    results = {}
    errors = {}

    for section in SECTIONS:

        key = section['key']

        try:
            results[key] = normalize_records(
                section['loader'](selected_date)
            )

        except Exception as error:
            results[key] = []
            errors[key] = str(error)

    return results, errors


def daily_tracker_page():

    requested_date = (
        ui.context.client.request.query_params.get('date')
    )

    try:
        selected_date = (
            date.fromisoformat(requested_date)
            if requested_date
            else date.today()
        )
    except ValueError:
        selected_date = date.today()

    state = {
        'selected_date': selected_date,
        'records': {},
        'errors': {},
        'review_statuses': {},
    }

    with ui.column().classes('w-full gap-6'):

        with ui.column().classes('w-full gap-1'):

            ui.label('Daily Tracker').classes(
                'text-2xl font-bold text-primary-app'
            )

            ui.label(
                'Review your recorded information '
                'for any past or current date.'
            ).classes('text-sm text-secondary-app')

        with app_card(
            title='Select Date',
            subtitle='Choose a date to load its recorded information.',
            icon='calendar_month',
        ):

            selected_date_label = ui.label(
                state['selected_date'].strftime('%A, %B %d, %Y')
            ).classes(
                'text-sm font-medium text-primary-app mt-2'
            )

            def change_date(event):

                if not event.value:
                    return

                try:
                    state['selected_date'] = date.fromisoformat(
                        event.value
                    )

                    selected_date_label.set_text(
                        state['selected_date'].strftime(
                            '%A, %B %d, %Y'
                        )
                    )

                    load_selected_date()
                    render_sections()

                except Exception as error:
                    ui.notify(
                        f'Unable to load selected date: {error}',
                        type='negative',
                    )

            ui.date(
                value=state['selected_date'].isoformat(),
                on_change=change_date,
            ).props('outlined').classes('w-full')

        with app_card(
            title='Daily Review',
            subtitle='Recorded information from all eight sections.',
            icon='fact_check',
        ):

            ui.label(
                'Read-only mode: Daily review status tracking '
                'has not been activated yet.'
            ).classes(
                'text-sm text-secondary-app'
            )

            sections_container = ui.column().classes(
                'w-full gap-4'
            )

    def load_selected_date():

        (
            state['records'],
            state['errors'],
        ) = load_section_data(
            state['selected_date']
        )

        try:
            state['review_statuses'] = (
                get_daily_tracking_status(
                    state['selected_date']
                )
            )
            state['review_status_error'] = None

        except Exception as error:
            state['review_statuses'] = {}
            state['review_status_error'] = str(error)
    def save_review_status(section_key, action):

        try:
            action(
                state['selected_date'],
                section_key,
            )

            state['review_statuses'] = (
                get_daily_tracking_status(
                    state['selected_date']
                )
            )

            state['review_status_error'] = None

            ui.notify(
                'Review status updated successfully.',
                type='positive',
            )

            render_sections()

        except Exception as error:
            ui.notify(
                f'Unable to update review status: {error}',
                type='negative',
            )

    def start_section_review(section_key):

        try:
            selected_date = state['selected_date']

            start_review(
                selected_date,
                section_key,
            )

            routes = {
                'days': '/days',
                'expenses': '/expenses',
                'income': '/income',
                'health': '/health',
                'sleep': '/sleep',
                'activities': '/activities',
                'travel': '/travel',
                'events': '/events',
            }

            route = routes.get(section_key)

            print(
                f"DEBUG section_key={section_key!r}, "
                f"routes={list(routes.keys())!r}"
            )

            if not route:
                ui.notify(
                    'This section does not have an entry page configured yet.',
                    type='warning',
                )
                return

            ui.navigate.to(
                f'{route}?date={selected_date.isoformat()}'
                '&return_to=daily-tracker'
            )

        except Exception as error:
            ui.notify(
                f'Unable to start review: {error}',
                type='negative',
            )

    def confirm_none_dialog(section):

        key = section['key']

        with ui.dialog() as dialog, ui.card():

            ui.label(
                f'Confirm No {section["title"]}'
            ).classes('text-lg font-semibold')

            ui.label(
                f'Are you sure there were no {section["title"].lower()} '
                f'on {state["selected_date"]}?'
            )

            ui.label(
                'This records a tracking confirmation only. '
                'It does not create a financial transaction.'
            ).classes('text-sm text-secondary-app')

            with ui.row().classes(
                'w-full justify-end gap-2'
            ):

                ui.button(
                    'Cancel',
                    on_click=dialog.close,
                ).props('flat')

                ui.button(
                    'Confirm',
                    on_click=lambda: (
                        dialog.close(),
                        save_review_status(
                            key,
                            confirm_none,
                        ),
                    ),
                ).props('color=primary')

        dialog.open()

    def render_sections():

        sections_container.clear()

        with sections_container:

            for section in SECTIONS:

                key = section['key']
                records = state['records'].get(key, [])
                error = state['errors'].get(key)

                with ui.card().classes(
                    'w-full min-w-0 '
                    'border border-gray-200 '
                    'rounded-lg p-4'
                ):

                    with ui.row().classes(
                        'w-full items-center justify-between'
                    ):

                        with ui.row().classes(
                            'items-center gap-2'
                        ):

                            ui.icon(
                                section['icon']
                            ).classes(
                                'text-xl text-primary'
                            )

                            ui.label(
                                section['title']
                            ).classes(
                                'font-semibold text-primary-app'
                            )

                        if error:
                            ui.badge(
                                'Load Error',
                                color='negative',
                            )

                        else:
                            ui.badge(
                                f'{len(records)} Records',
                                color='secondary',
                            )

                        if state.get('review_status_error'):
                            ui.badge(
                                'Status Unavailable',
                                color='negative',
                            )

                        else:
                            review_status = (
                                state['review_statuses'].get(
                                    key,
                                    'NOT_STARTED',
                                )
                            )

                            status_display = {
                                'NOT_STARTED': (
                                    'Not Started',
                                    'secondary',
                                ),
                                'IN_PROGRESS': (
                                    'In Progress',
                                    'warning',
                                ),
                                'REVIEWED': (
                                    'Reviewed',
                                    'positive',
                                ),
                                'CONFIRMED_NONE': (
                                    'Confirmed None',
                                    'info',
                                ),
                                'NOT_REQUIRED': (
                                    'Not Required',
                                    'secondary',
                                ),
                            }

                            label, color = status_display.get(
                                review_status,
                                ('Unknown Status', 'negative'),
                            )

                            ui.badge(
                                label,
                                color=color,
                            )

                    ui.label(
                        section['description']
                    ).classes(
                        'text-xs text-secondary-app'
                    )

                    if error:

                        ui.label(
                            f'Unable to load this section: {error}'
                        ).classes(
                            'text-sm text-red-600 mt-2'
                        )

                    elif not records:

                        ui.label(
                            'No records found for this date.'
                        ).classes(
                            'text-sm text-secondary-app mt-2'
                        )

                    else:

                        for index, record in enumerate(
                            records,
                            start=1,
                        ):

                            with ui.expansion(
                                f'Record {index}',
                                icon='description',
                            ).classes('w-full'):

                                with ui.column().classes(
                                    'w-full gap-2 p-2'
                                ):

                                    for field, value in record.items():

                                        with ui.row().classes(
                                            'w-full items-start gap-2'
                                        ):

                                            ui.label(
                                                format_field_name(field)
                                            ).classes(
                                                'w-36 min-w-36 '
                                                'text-xs font-semibold '
                                                'text-secondary-app'
                                            )

                                            ui.label(
                                                format_field_value(value)
                                            ).classes(
                                                'flex-1 min-w-0 '
                                                'text-sm whitespace-pre-wrap '
                                                'break-words'
                                            )

                    if not state.get('review_status_error'):

                        review_status = (
                            state['review_statuses'].get(
                                key,
                                'NOT_STARTED',
                            )
                        )

                        with ui.row().classes(
                            'w-full flex-wrap gap-2 mt-3'
                        ):

                            if review_status == 'NOT_STARTED':

                                ui.button(
                                    'Start Review',
                                    icon='play_arrow',
                                    on_click=lambda k=key: (
                                        start_section_review(k)
                                    ),
                                ).props('color=primary')

                            elif review_status == 'IN_PROGRESS':

                                ui.button(
                                    'Resume Review',
                                    icon='play_arrow',
                                    on_click=lambda k=key: (
                                        start_section_review(k)
                                    ),
                                ).props('color=primary')

                                ui.button(
                                    'Complete Review',
                                    icon='check_circle',
                                    on_click=lambda k=key: (
                                        save_review_status(
                                            k,
                                            complete_review,
                                        )
                                    ),
                                ).props('color=positive')

                            else:

                                ui.button(
                                    'Reopen Review',
                                    icon='replay',
                                    on_click=lambda k=key: (
                                        start_section_review(k)
                                    ),
                                ).props('outline')

                            

                            

                            if key in ('expenses', 'income') and not records and not error:

                                if review_status != 'CONFIRMED_NONE':

                                    ui.button(
                                        'Confirm None',
                                        icon='check',
                                        on_click=lambda s=section: (
                                            confirm_none_dialog(s)
                                        ),
                                    ).props('outline color=info')

                            if review_status != 'NOT_REQUIRED':

                                ui.button(
                                    'Not Required',
                                    icon='block',
                                    on_click=lambda k=key: (
                                        save_review_status(
                                            k,
                                            mark_not_required,
                                        )
                                    ),
                                ).props('flat color=secondary')
    load_selected_date()
    render_sections()

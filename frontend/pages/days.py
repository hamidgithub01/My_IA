
from nicegui import ui

from services.data.days import (
    get_days,
    add_day,
    update_day,
    delete_day,
)

from services.data.daily_tracking import start_review

def days_page():
    requested_date = (
        ui.context.client.request.query_params.get('date')
    )

    return_to_tracker = (
        ui.context.client.request.query_params.get('return_to')
        == 'daily-tracker'
    )

    try:
        requested_date = (
            requested_date
            if requested_date
            else None
        )

        if requested_date:
            from datetime import date
            date.fromisoformat(requested_date)

    except ValueError:
        requested_date = None
        return_to_tracker = False
    state = {
        'days': [],
        'return_to_tracker': return_to_tracker,
        'return_date': requested_date,
        'search': '',
        'day_type': 'All',
        'work_status': 'All',
        'table': None,
        'count_label': None,
        'workday_label': None,
        'health_label': None,
        'day_type_select': None,
        'work_status_select': None,
        'dialog': None,
        'dialog_title': None,
        'dialog_description': None,
        'editing_day': None,
        'date_input': None,
        'day_type_input': None,
        'work_status_input': None,
        'health_impact_input': None,
        'health_impact_cards': {},
        'travel_input': None,
        'special_event_input': None,
        'stress_level_input': None,
        'notes_input': None,
        'sleep_hours_input': None,
        'social_activity_input': None,
        'location_input': None,
    }

    def normalize(value):
        return str(value or '').strip()

    def get_day_types():
        return sorted({
            normalize(day.get('Day_Type'))
            for day in state['days']
            if normalize(day.get('Day_Type'))
        })

    def get_work_statuses():
        return sorted({
            normalize(day.get('Work_Status'))
            for day in state['days']
            if normalize(day.get('Work_Status'))
        })

    def filtered_days():
        search = state['search'].strip().lower()
        day_type = state['day_type']
        work_status = state['work_status']

        result = []

        for day in state['days']:
            current_day_type = normalize(
                day.get('Day_Type')
            )

            current_work_status = normalize(
                day.get('Work_Status')
            )

            if (
                day_type != 'All'
                and current_day_type != day_type
            ):
                continue

            if (
                work_status != 'All'
                and current_work_status != work_status
            ):
                continue

            if search:
                searchable = ' '.join([
                    normalize(day.get('Date')),
                    current_day_type,
                    current_work_status,
                    normalize(day.get('Health_Impact')),
                    normalize(day.get('Travel')),
                    normalize(day.get('Special_Event')),
                    normalize(day.get('Notes')),
                    normalize(day.get('Social_Activity')),
                    normalize(day.get('Location')),
                ]).lower()

                if search not in searchable:
                    continue

            result.append(day)

        return result

    def format_number(value, decimals=1):
        if value is None or value == '':
            return ''

        try:
            return f'{float(value):.{decimals}f}'
        except (TypeError, ValueError):
            return str(value)

    def format_boolean(value):
        text = normalize(value).lower()

        if text in {'yes', 'true', '1', 'y'}:
            return 'Yes'

        if text in {'no', 'false', '0', 'n'}:
            return 'No'

        return normalize(value)

    def refresh_view():
        rows = []

        for day in filtered_days():
            rows.append({
                'date': normalize(day.get('Date')),
                'day_type': normalize(day.get('Day_Type')),
                'work_status': normalize(
                    day.get('Work_Status')
                ),
                'health_impact': normalize(
                    day.get('Health_Impact')
                ),
                'travel': format_boolean(
                    day.get('Travel')
                ),
                'special_event': format_boolean(
                    day.get('Special_Event')
                ),
                'stress_level': format_number(
                    day.get('Stress_Level'),
                    1,
                ),
                'sleep_hours': format_number(
                    day.get('Sleep_Hours'),
                    1,
                ),
                'social_activity': normalize(
                    day.get('Social_Activity')
                ),
                'location': normalize(
                    day.get('Location')
                ),
                'notes': normalize(
                    day.get('Notes')
                ),
            })

        if state['table'] is not None:
            state['table'].rows = rows
            state['table'].update()

        visible_days = filtered_days()

        if state['count_label'] is not None:
            state['count_label'].text = str(
                len(visible_days)
            )

        workday_count = sum(
            1
            for day in visible_days
            if normalize(
                day.get('Day_Type')
            ).lower() in {
                'workday',
                'working day',
            }
        )

        if state['workday_label'] is not None:
            state['workday_label'].text = str(
                workday_count
            )
        health_count = sum(
            1
            for day in visible_days
            if normalize(
                day.get('Health_Impact')
            ).lower() in {
                'low',
                'moderate',
                'high',
            }
        )

        if state['health_label'] is not None:
            state['health_label'].text = str(
                health_count
            )

    def update_filter_options():
        day_type_select = state['day_type_select']
        work_status_select = state['work_status_select']

        day_type_options = ['All'] + get_day_types()
        work_status_options = ['All'] + get_work_statuses()

        if state['day_type'] not in day_type_options:
            state['day_type'] = 'All'

        if state['work_status'] not in work_status_options:
            state['work_status'] = 'All'

        if day_type_select is not None:
            day_type_select.options = day_type_options
            day_type_select.value = state['day_type']
            day_type_select.update()

        if work_status_select is not None:
            work_status_select.options = work_status_options
            work_status_select.value = state['work_status']
            work_status_select.update()

    def load_days():
        try:
            state['days'] = get_days() or []

        except Exception as exc:
            state['days'] = []

            ui.notify(
                f'Unable to load days: {exc}',
                type='negative',
            )

        update_filter_options()
        refresh_view()

    def set_search(value):
        state['search'] = value or ''
        refresh_view()

    def set_day_type(value):
        state['day_type'] = value or 'All'
        refresh_view()

    def set_work_status(value):
        state['work_status'] = value or 'All'
        refresh_view()

    def clear_filters():
        state['search'] = ''
        state['day_type'] = 'All'
        state['work_status'] = 'All'

        search_input.value = ''
        search_input.update()

        update_filter_options()
        refresh_view()

    def set_health_impact(value):
        state['health_impact_input'].value = value

        for option, card in state[
            'health_impact_cards'
        ].items():
            if option == value:
                card.classes(
                    add='border-blue-500 bg-blue-50',
                    remove='border-gray-200 bg-white',
                )
            else:
                card.classes(
                    add='border-gray-200 bg-white',
                    remove='border-blue-500 bg-blue-50',
                )

    def open_day_dialog(day=None):
        state['editing_day'] = day

        editing = day is not None

        state['dialog_title'].text = (
            'Edit Day'
            if editing
            else 'Add Day'
        )

        state['dialog_description'].text = (
            'Update the information for this day.'
            if editing
            else 'Enter the details for your day.'
        )

        if editing:
            state['date_input'].value = normalize(
                day.get('Date')
            )

            state['day_type_input'].value = normalize(
                day.get('Day_Type')
            )

            state['work_status_input'].value = normalize(
                day.get('Work_Status')
            )

            state['health_impact_input'].value = normalize(
                day.get('Health_Impact')
            )

            state['travel_input'].value = normalize(
                day.get('Travel')
            )

            state['special_event_input'].value = normalize(
                day.get('Special_Event')
            )

            state['stress_level_input'].value = (
                day.get('Stress_Level')
            )

            state['notes_input'].value = normalize(
                day.get('Notes')
            )

            state['sleep_hours_input'].value = (
                day.get('Sleep_Hours')
            )

            state['social_activity_input'].value = normalize(
                day.get('Social_Activity')
            )

            state['location_input'].value = normalize(
                day.get('Location')
            )

        else:
            state['date_input'].value = ''
            state['day_type_input'].value = 'Workday'
            state['work_status_input'].value = 'Working'
            state['health_impact_input'].value = 'None'
            state['travel_input'].value = 'No'
            state['special_event_input'].value = 'No'
            state['stress_level_input'].value = None
            state['notes_input'].value = ''
            state['sleep_hours_input'].value = None
            state['social_activity_input'].value = 'Low'
            state['location_input'].value = ''

        set_health_impact(
            state['health_impact_input'].value
        )

        for key in (
            'date_input',
            'day_type_input',
            'work_status_input',
            'health_impact_input',
            'travel_input',
            'special_event_input',
            'stress_level_input',
            'notes_input',
            'sleep_hours_input',
            'social_activity_input',
            'location_input',
        ):
            control = state[key]

            if control is not None:
                control.update()

        state['dialog'].open()

    def save_day():
        date = normalize(
            state['date_input'].value
        )

        day_type = normalize(
            state['day_type_input'].value
        )

        work_status = normalize(
            state['work_status_input'].value
        )

        health_impact = normalize(
            state['health_impact_input'].value
        )

        travel = normalize(
            state['travel_input'].value
        )

        special_event = normalize(
            state['special_event_input'].value
        )

        if special_event not in ('No', 'Yes'):
            ui.notify(
                'Please select a valid Special Event value.',
                type='warning',
            )
            return

        stress_level = state[
            'stress_level_input'
        ].value

        notes = normalize(
            state['notes_input'].value
        )

        sleep_hours = state[
            'sleep_hours_input'
        ].value

        social_activity = normalize(
            state['social_activity_input'].value
        )

        location = normalize(
            state['location_input'].value
        )

        if not date:
            ui.notify(
                'Please select a date.',
                type='warning',
            )
            return

        if not day_type:
            ui.notify(
                'Please select a day type.',
                type='warning',
            )
            return

        if not work_status:
            ui.notify(
                'Please select a work status.',
                type='warning',
            )
            return

        try:
            if stress_level not in (None, ''):
                stress_level = float(
                    stress_level
                )

            if sleep_hours not in (None, ''):
                sleep_hours = float(
                    sleep_hours
                )

            day = state['editing_day']

            old_date = (
                normalize(day.get('Date'))
                if day is not None
                else None
            )

            if day is None:
                add_day(
                    date,
                    day_type,
                    work_status,
                    health_impact,
                    travel,
                    special_event,
                    stress_level,
                    notes,
                    sleep_hours,
                    social_activity,
                    location,
                )
                
                start_review(date, 'days')

                message = 'Day added successfully.'

            else:
                update_day(
                    old_date,
                    date,
                    day_type,
                    work_status,
                    health_impact,
                    travel,
                    special_event,
                    stress_level,
                    notes,
                    sleep_hours,
                    social_activity,
                    location,
                )

                start_review(old_date, 'days')

                if old_date != date:
                    start_review(date, 'days')

                message = 'Day updated successfully.'

            state['dialog'].close()
            state['editing_day'] = None

            load_days()

            ui.notify(
                message,
                type='positive',
            )

            if state['return_to_tracker']:
                ui.navigate.to(
                    f"/daily-tracker?date={state['return_date']}"
                )

        except Exception as exc:
            ui.notify(
                f'Unable to save day: {exc}',
                type='negative',
            )

    def find_day(row):
        row_date = row.get('date')

        for day in state['days']:
            if normalize(
                day.get('Date')
            ) == row_date:
                return day

        return None

    def confirm_delete(day):
        if day is None:
            return

        with ui.dialog() as dialog:
            with ui.card().classes(
                'w-full '
                'max-w-[420px] '
                'p-6 '
                'rounded-[var(--radius-md)]'
            ):
                with ui.column().classes(
                    'w-full gap-4'
                ):
                    ui.icon(
                        'delete_outline'
                    ).classes(
                        'text-3xl text-red-500'
                    )

                    ui.label(
                        'Delete Day'
                    ).classes(
                        'text-xl font-bold text-gray-900'
                    )

                    ui.label(
                        'Are you sure you want to delete this '
                        'day? This action cannot be undone.'
                    ).classes(
                        'text-sm text-gray-500'
                    )

                    with ui.row().classes(
                        'w-full justify-end gap-2 pt-2'
                    ):
                        ui.button(
                            'Cancel',
                            on_click=dialog.close,
                        ).props(
                            'flat no-caps'
                        )

                        ui.button(
                            'Delete',
                            icon='delete',
                            on_click=lambda: execute_delete(
                                dialog,
                                day,
                            ),
                        ).props(
                            'unelevated no-caps'
                        ).classes(
                            'bg-red-600 text-white'
                        )

        dialog.open()

    def execute_delete(dialog, day):
        try:
            day_date = normalize(
                day.get('Date')
            )

            delete_day(day_date)

            start_review(day_date, 'days')

            dialog.close()
            load_days()

            ui.notify(
                'Day deleted successfully.',
                type='positive',
            )

        except Exception as exc:
            ui.notify(
                f'Unable to delete day: {exc}',
                type='negative',
            )
     

    # ======================================================
    # DAY DIALOG
    # ======================================================

    with ui.dialog() as day_dialog:
        state['dialog'] = day_dialog

        with ui.card().classes(
            'w-full '
            'max-w-[760px] '
            'p-6 '
            'rounded-[var(--radius-md)]'
        ):
            with ui.column().classes(
                'w-full gap-5'
            ):
                with ui.row().classes(
                    'w-full items-start justify-between'
                ):
                    with ui.column().classes(
                        'gap-1'
                    ):
                        state['dialog_title'] = ui.label(
                            'Add Day'
                        ).classes(
                            'text-xl font-bold text-gray-900'
                        )

                        state['dialog_description'] = ui.label(
                            'Enter the details for your day.'
                        ).classes(
                            'text-sm text-gray-500'
                        )

                    ui.button(
                        icon='close',
                        on_click=day_dialog.close,
                    ).props(
                        'flat round dense'
                    ).classes(
                        'text-gray-500'
                    )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    state['date_input'] = ui.input(
                        'Date'
                    ).props(
                        'outlined type=date'
                    ).classes(
                        'flex-1 min-w-[220px]'
                    )

                    state['day_type_input'] = ui.select(
                        [
                            'Workday',
                            'Holiday',
                            'Weekend',
                        ],
                        value='Workday',
                        label='Day Type',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[220px]'
                    )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    state['work_status_input'] = ui.select(
                        [
                            'Working',
                            'Off',
                            'Leave',
                            'Vacation',
                        ],
                        value='Working',
                        label='Work Status',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[220px]'
                    )

                with ui.column().classes(
                    'w-full gap-2'
                ):
                    ui.label(
                        'Health Impact'
                    ).classes(
                        'text-base font-bold'
                    )

                    ui.label(
                        'How much did your health affect your day?'
                    ).classes(
                        'text-sm text-gray-500'
                    )

                    state['health_impact_input'] = ui.select(
                        [
                            'None',
                            'Low',
                            'Moderate',
                            'High',
                        ],
                        value='None',
                    ).classes(
                        'hidden'
                    )

                    health_impact_options = [
                        (
                            'None',
                            'check_circle',
                            'text-green-600',
                            'Your health did not affect your activities today.',
                        ),
                        (
                            'Low',
                            'info',
                            'text-blue-600',
                            'Minor symptoms or discomfort. You completed your usual activities with little or no change.',
                        ),
                        (
                            'Moderate',
                            'warning',
                            'text-orange-600',
                            'You had to reduce, postpone, or modify some activities because of your health.',
                        ),
                        (
                            'High',
                            'error',
                            'text-red-600',
                            'Your health prevented you from doing important activities or working.',
                        ),
                    ]

                    with ui.row().classes(
                        'w-full gap-3 flex-wrap'
                    ):
                        for option, icon_name, icon_color, description in health_impact_options:
                            with ui.card().classes(
                                'flex-1 min-w-[280px] p-4 cursor-pointer border-2 border-gray-200 bg-white rounded-xl shadow-sm hover:shadow-md transition-all'
                            ) as card:
                                state[
                                    'health_impact_cards'
                                ][option] = card

                                with ui.row().classes(
                                    'w-full items-center gap-2'
                                ):
                                    ui.icon(
                                        icon_name
                                    ).classes(
                                        f'{icon_color} text-xl'
                                    )

                                    ui.label(
                                        option
                                    ).classes(
                                        'font-bold text-base'
                                    )

                                ui.label(
                                    description
                                ).classes(
                                    'text-sm text-gray-600 leading-relaxed'
                                )

                            card.on(
                                'click',
                                lambda event, selected=option: set_health_impact(
                                    selected
                                ),
                            )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    state['travel_input'] = ui.select(
                        [
                            'No',
                            'Yes',
                        ],
                        value='No',
                        label='Travel',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[180px]'
                    )

                    state['special_event_input'] = ui.select(
                        ['No', 'Yes'],
                        value='No',
                        label='Special Event',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[180px]'
                    )

                    state['social_activity_input'] = ui.select(
                        [
                            'Low',
                            'Moderate',
                            'Medium',
                            'High',
                        ],
                        value='Low',
                        label='Social Activity',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[180px]'
                    )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    
                    
                    state['stress_level_input'] = ui.select(
                        {
                            0: '0 - No stress at all. I feel completely calm and at ease.',
                            1: '1 - I feel almost no stress. I am completely relaxed.',
                            2: '2 - I feel slightly uneasy, but it does not affect my mood or activities.',
                            3: '3 - I feel some tension, but I can easily ignore it and continue my day.',
                            4: '4 - I feel stressed at times, but I can manage it without difficulty.',
                            5: '5 - I keep thinking about things that worry me, but I can still handle my responsibilities.',
                            6: '6 - Stress occupies my mind and distracts me. I have to make an effort to stay focused.',
                            7: '7 - I feel strong pressure and find it difficult to relax or complete my tasks normally.',
                            8: '8 - Stress significantly affects my daily activities, concentration, and ability to make decisions.',
                            9: '9 - I feel overwhelmed by stress. Even simple tasks seem difficult to handle.',
                            10:'10 - I feel extremely overwhelmed. I struggle to cope with the pressure I am experiencing.',
                        },
                        label='Stress Level',
                    ).props(
                        'outlined clearable'
                    ).classes(
                        'flex-1 min-w-[220px]'
                    )



                    state['sleep_hours_input'] = ui.number(
                        'Sleep Hours',
                        min=0,
                        max=24,
                        step=0.1,
                    ).props(
                        'outlined clearable'
                    ).classes(
                        'flex-1 min-w-[220px]'
                    )

                state['location_input'] = ui.input(
                    'City',
                    placeholder='e.g. Rabat',
                ).props(
                    'outlined'
                ).classes(
                    'w-full'
                )

                state['notes_input'] = ui.textarea(
                    'Notes',
                    placeholder='Additional notes about this day...',
                ).props(
                    'outlined'
                ).classes(
                    'w-full'
                )

                with ui.row().classes(
                    'w-full justify-end gap-2 pt-2'
                ):
                    ui.button(
                        'Cancel',
                        on_click=day_dialog.close,
                    ).props(
                        'flat no-caps'
                    ).classes(
                        'text-gray-600'
                    )

                    ui.button(
                        'Save Day',
                        icon='check',
                        on_click=save_day,
                    ).props(
                        'unelevated no-caps'
                    ).classes(
                        'bg-primary text-white px-5'
                    )

    # ======================================================
    # PAGE
    # ======================================================

    with ui.column().classes(
        'w-full '
        'max-w-[1600px] '
        'mx-auto '
        'gap-6'
    ):
        with ui.row().classes(
            'w-full items-start justify-between '
            'gap-4 flex-wrap'
        ):
            with ui.column().classes('gap-1'):
                ui.label(
                    'Days'
                ).classes(
                    'text-2xl font-bold text-gray-900'
                )

                ui.label(
                    'Manage and review your daily behavioral context.'
                ).classes(
                    'text-sm text-gray-500'
                )

            ui.button(
                'Add Day',
                icon='add',
                on_click=lambda: open_day_dialog(),
            ).props(
                'unelevated no-caps'
            ).classes(
                'bg-primary '
                'text-white '
                'px-5 '
                'py-2.5 '
                'rounded-[var(--radius-md)]'
            )

        # ==================================================
        # SUMMARY
        # ==================================================

        with ui.row().classes(
            'w-full gap-4 flex-wrap'
        ):
            with ui.card().classes(
                'flex-1 min-w-[220px] p-4 '
                'rounded-[var(--radius-md)] '
                'shadow-none border border-gray-200'
            ):
                ui.label(
                    'Days'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['count_label'] = ui.label(
                    '0'
                ).classes(
                    'text-2xl font-bold text-gray-900 mt-1'
                )

            with ui.card().classes(
                'flex-1 min-w-[220px] p-4 '
                'rounded-[var(--radius-md)] '
                'shadow-none border border-gray-200'
            ):
                ui.label(
                    'Workdays'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['workday_label'] = ui.label(
                    '0'
                ).classes(
                    'text-2xl font-bold text-gray-900 mt-1'
                )

            with ui.card().classes(
                'flex-1 min-w-[220px] p-4 '
                'rounded-[var(--radius-md)] '
                'shadow-none border border-gray-200'
            ):
                ui.label(
                    'Health Impact Days'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['health_label'] = ui.label(
                    '0'
                ).classes(
                    'text-2xl font-bold text-gray-900 mt-1'
                )

        # ==================================================
        # FILTERS
        # ==================================================

        with ui.card().classes(
            'w-full p-4 '
            'rounded-[var(--radius-md)] '
            'shadow-none border border-gray-200'
        ):
            with ui.row().classes(
                'w-full items-end gap-3 flex-wrap'
            ):
                search_input = ui.input(
                    label='Search days',
                    placeholder=(
                        'Search date, notes, location, '
                        'status...'
                    ),
                    on_change=lambda e: set_search(
                        e.value or ''
                    ),
                ).props(
                    'outlined clearable'
                ).classes(
                    'flex-1 min-w-[280px]'
                )

                state['day_type_select'] = ui.select(
                    options=['All'],
                    value='All',
                    label='Day Type',
                    on_change=lambda e: set_day_type(
                        e.value or 'All'
                    ),
                ).props(
                    'outlined'
                ).classes(
                    'w-[210px]'
                )

                state['work_status_select'] = ui.select(
                    options=['All'],
                    value='All',
                    label='Work Status',
                    on_change=lambda e: set_work_status(
                        e.value or 'All'
                    ),
                ).props(
                    'outlined'
                ).classes(
                    'w-[210px]'
                )

                ui.button(
                    'Clear',
                    icon='refresh',
                    on_click=clear_filters,
                ).props(
                    'flat no-caps'
                ).classes(
                    'text-gray-600'
                )

        # ==================================================
        # TABLE
        # ==================================================

        with ui.card().classes(
            'w-full p-0 overflow-hidden '
            'rounded-[var(--radius-md)] '
            'shadow-none border border-gray-200'
        ):
            with ui.row().classes(
                'w-full items-center justify-between '
                'px-5 py-4 border-b border-gray-200'
            ):
                with ui.column().classes('gap-0'):
                    ui.label(
                        'Day Records'
                    ).classes(
                        'text-base font-semibold text-gray-900'
                    )

                    ui.label(
                        'Your recorded daily context'
                    ).classes(
                        'text-xs text-gray-500'
                    )

            columns = [
                {
                    'name': 'date',
                    'label': 'Date',
                    'field': 'date',
                    'align': 'left',
                },
                {
                    'name': 'day_type',
                    'label': 'Day Type',
                    'field': 'day_type',
                    'align': 'left',
                },
                {
                    'name': 'work_status',
                    'label': 'Work Status',
                    'field': 'work_status',
                    'align': 'left',
                },
                {
                    'name': 'health_impact',
                    'label': 'Health',
                    'field': 'health_impact',
                    'align': 'left',
                },
                {
                    'name': 'travel',
                    'label': 'Travel',
                    'field': 'travel',
                    'align': 'center',
                },
                {
                    'name': 'special_event',
                    'label': 'Event',
                    'field': 'special_event',
                    'align': 'center',
                },
                {
                    'name': 'stress_level',
                    'label': 'Stress',
                    'field': 'stress_level',
                    'align': 'right',
                },
                {
                    'name': 'sleep_hours',
                    'label': 'Sleep',
                    'field': 'sleep_hours',
                    'align': 'right',
                },
                {
                    'name': 'social_activity',
                    'label': 'Social',
                    'field': 'social_activity',
                    'align': 'left',
                },
                {
                    'name': 'location',
                    'label': 'City',
                    'field': 'location',
                    'align': 'left',
                },
                {
                    'name': 'actions',
                    'label': '',
                    'field': 'actions',
                    'align': 'right',
                },
            ]

            state['table'] = ui.table(
                columns=columns,
                rows=[],
                row_key='date',
            ).props(
                'flat separator=horizontal hide-pagination'
            ).classes(
                'w-full'
            )

            state['table'].add_slot(
                'body-cell-day_type',
                r'''
                <q-td :props="props">
                    <q-badge
                        color="grey-2"
                        text-color="grey-8"
                        class="px-2 py-1"
                    >
                        {{ props.value }}
                    </q-badge>
                </q-td>
                '''
            )

            state['table'].add_slot(
                'body-cell-work_status',
                r'''
                <q-td :props="props">
                    <q-badge
                        color="grey-2"
                        text-color="grey-8"
                        class="px-2 py-1"
                    >
                        {{ props.value }}
                    </q-badge>
                </q-td>
                '''
            )

            state['table'].add_slot(
                'body-cell-health_impact',
                r'''
                <q-td :props="props">
                    <span class="font-medium">
                        {{ props.value || 'None' }}
                    </span>
                </q-td>
                '''
            )

            state['table'].add_slot(
                'body-cell-actions',
                r'''
                <q-td :props="props">
                    <div class="row items-center justify-end no-wrap">
                        <q-btn
                            flat
                            round
                            dense
                            icon="edit"
                            color="grey-7"
                            @click="$parent.$emit(
                                'edit-day',
                                props.row
                            )"
                        />
                        <q-btn
                            flat
                            round
                            dense
                            icon="delete_outline"
                            color="grey-7"
                            @click="$parent.$emit(
                                'delete-day',
                                props.row
                            )"
                        />
                    </div>
                </q-td>
                '''
            )

            state['table'].on(
                'edit-day',
                lambda event: open_day_dialog(
                    find_day(event.args)
                ),
            )

            state['table'].on(
                'delete-day',
                lambda event: confirm_delete(
                    find_day(event.args)
                ),
            )

    load_days()

    if state['return_to_tracker'] and state['return_date']:
        selected_day = next(
            (
                day
                for day in state['days']
                if normalize(day.get('Date')) == state['return_date']
            ),
            None,
        )

        if selected_day is not None:
            open_day_dialog(selected_day)
        else:
            open_day_dialog()
            state['date_input'].value = state['return_date']

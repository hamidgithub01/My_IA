
from datetime import date
from nicegui import ui

from services.data.activities import (
    get_activities,
    get_activities_date,
    add_activity,
    update_activity,
    delete_activity,
)


def activities_page():
    # ======================================================
    # DAILY TRACKER CONTEXT
    # ======================================================

    query_params = ui.context.client.request.query_params

    return_date = query_params.get('date')
    return_to_tracker = (
        query_params.get('return_to') == 'daily-tracker'
    )

    if return_to_tracker and return_date:
        try:
            date.fromisoformat(return_date)
        except ValueError:
            return_to_tracker = False
            return_date = None
    else:
        return_to_tracker = False
        return_date = None

    # ======================================================
    # STATE
    # ======================================================

    state = {
        'return_to_tracker': return_to_tracker,
        'return_date': return_date,
        'activities': [],
        'search': '',
        'activity_type': 'All',
        'table': None,
        'count_label': None,
        'types_label': None,
        'type_select': None,
        'dialog': None,
        'dialog_title': None,
        'dialog_description': None,
        'editing_activity': None,
        'date_input': None,
        'activity_type_input': None,
        'duration_input': None,
        'planned_input': None,
        'actual_input': None,
        'location_input': None,
        'cost_input': None,
        'people_count_input': None,
        'notes_input': None,
    }

    # ======================================================
    # FILTERING
    # ======================================================

    def get_activity_types():
        return sorted({
            str(activity.get('Activity_Type', '')).strip()
            for activity in state['activities']
            if activity.get('Activity_Type')
        })

    def filtered_activities():
        search = state['search'].strip().lower()
        activity_type = state['activity_type']

        result = []

        for activity in state['activities']:
            current_type = str(
                activity.get('Activity_Type', '')
            ).strip()

            if (
                activity_type != 'All'
                and current_type != activity_type
            ):
                continue

            searchable = ' '.join([
                current_type,
                str(activity.get('Location', '') or ''),
                str(activity.get('Notes', '') or ''),
            ]).lower()

            if search and search not in searchable:
                continue

            result.append(activity)

        return result

    # ======================================================
    # TABLE
    # ======================================================

    def refresh_view():
        rows = []

        for activity in filtered_activities():
            rows.append({
                'id': activity.get('Activity_ID'),
                'date': str(activity.get('Date', '') or ''),
                'activity_type': str(
                    activity.get('Activity_Type', '') or ''
                ),
                'duration': activity.get('Duration_Minutes') or 0,
                'planned': (
                    'Yes' if activity.get('Planned') else 'No'
                ),
                'actual': (
                    'Yes' if activity.get('Actual') else 'No'
                ),
                'location': str(
                    activity.get('Location', '') or ''
                ),
                'cost': activity.get('Cost') or 0,
                'people_count': activity.get('People_Count') or 0,
            })

        if state['table'] is not None:
            state['table'].rows = rows
            state['table'].update()

        if state['count_label'] is not None:
            state['count_label'].text = str(
                len(filtered_activities())
            )

        if state['types_label'] is not None:
            state['types_label'].text = str(
                len(get_activity_types())
            )

    def update_type_options():
        select = state['type_select']

        if select is None:
            return

        options = ['All'] + get_activity_types()

        if state['activity_type'] not in options:
            state['activity_type'] = 'All'

        select.options = options
        select.value = state['activity_type']
        select.update()

    # ======================================================
    # DATA
    # ======================================================

    def load_activities():
        try:
            if (
                state['return_to_tracker']
                and state['return_date']
            ):
                state['activities'] = (
                    get_activities_date(state['return_date']) or []
                )
            else:
                state['activities'] = get_activities() or []

        except Exception as exc:
            state['activities'] = []

            ui.notify(
                f'Unable to load activities: {exc}',
                type='negative',
            )

        update_type_options()
        refresh_view()

    def set_search(value):
        state['search'] = value or ''
        refresh_view()

    def set_activity_type(value):
        state['activity_type'] = value or 'All'
        refresh_view()

    def clear_filters():
        state['search'] = ''
        state['activity_type'] = 'All'

        search_input.value = ''
        search_input.update()

        update_type_options()
        refresh_view()

    # ======================================================
    # ADD / EDIT DIALOG
    # ======================================================

    def open_activity_dialog(activity=None):
        state['editing_activity'] = activity

        editing = activity is not None

        state['dialog_title'].text = (
            'Edit Activity' if editing else 'Add Activity'
        )

        state['dialog_description'].text = (
            'Update the activity information below.'
            if editing
            else 'Enter the details of your activity.'
        )

        if editing:
            state['date_input'].value = str(
                activity.get('Date', '') or ''
            )

            state['activity_type_input'].value = str(
                activity.get('Activity_Type', '') or ''
            )

            state['duration_input'].value = (
                activity.get('Duration_Minutes') or 0
            )

            state['planned_input'].value = bool(
                activity.get('Planned')
            )

            state['actual_input'].value = bool(
                activity.get('Actual')
            )

            state['location_input'].value = str(
                activity.get('Location', '') or ''
            )

            state['cost_input'].value = (
                float(activity.get('Cost') or 0)
            )

            state['people_count_input'].value = (
                activity.get('People_Count') or 0
            )

            state['notes_input'].value = str(
                activity.get('Notes', '') or ''
            )

        else:
            state['date_input'].value = (
                state['return_date'] or ''
            )

            state['activity_type_input'].value = ''
            state['duration_input'].value = 0
            state['planned_input'].value = False
            state['actual_input'].value = True
            state['location_input'].value = ''
            state['cost_input'].value = 0
            state['people_count_input'].value = 0
            state['notes_input'].value = ''

        for key in (
            'date_input',
            'activity_type_input',
            'duration_input',
            'planned_input',
            'actual_input',
            'location_input',
            'cost_input',
            'people_count_input',
            'notes_input',
        ):
            state[key].update()

        state['dialog'].open()

    # ======================================================
    # SAVE
    # ======================================================

    def save_activity():
        record_date = (
            state['date_input'].value or ''
        ).strip()

        activity_type = (
            state['activity_type_input'].value or ''
        ).strip()

        if not record_date:
            ui.notify(
                'Please select a date.',
                type='warning',
            )
            return

        try:
            date.fromisoformat(record_date)
        except ValueError:
            ui.notify(
                'Please enter a valid date.',
                type='warning',
            )
            return

        if not activity_type:
            ui.notify(
                'Please enter an activity type.',
                type='warning',
            )
            return

        try:
            duration = int(
                state['duration_input'].value or 0
            )

            people_count = int(
                state['people_count_input'].value or 0
            )

            cost = float(
                state['cost_input'].value or 0
            )

            if duration < 0 or people_count < 0 or cost < 0:
                raise ValueError(
                    'Duration, people count, and cost cannot be negative.'
                )

        except (TypeError, ValueError) as exc:
            ui.notify(
                f'Please check the numeric fields: {exc}',
                type='warning',
            )
            return

        planned = bool(state['planned_input'].value)
        actual = bool(state['actual_input'].value)

        location = (
            state['location_input'].value or ''
        ).strip() or None

        notes = (
            state['notes_input'].value or ''
        ).strip() or None

        try:
            activity = state['editing_activity']

            if activity is None:
                add_activity(
                    record_date,
                    activity_type,
                    duration,
                    planned,
                    actual,
                    location,
                    cost,
                    people_count,
                    notes,
                )

                message = 'Activity added successfully.'

            else:
                update_activity(
                    activity.get('Activity_ID'),
                    record_date,
                    activity_type,
                    duration,
                    planned,
                    actual,
                    location,
                    cost,
                    people_count,
                    notes,
                )

                message = 'Activity updated successfully.'

            state['dialog'].close()
            state['editing_activity'] = None

            ui.notify(
                message,
                type='positive',
            )

            if (
                state['return_to_tracker']
                and state['return_date']
            ):
                ui.navigate.to(
                    f"/daily-tracker?date={state['return_date']}"
                )
            else:
                load_activities()

        except Exception as exc:
            ui.notify(
                f'Unable to save activity: {exc}',
                type='negative',
            )

    # ======================================================
    # FIND RECORD
    # ======================================================

    def find_activity(row):
        activity_id = row.get('id')

        for activity in state['activities']:
            if activity.get('Activity_ID') == activity_id:
                return activity

        return None

    # ======================================================
    # DELETE
    # ======================================================

    def confirm_delete(activity):
        if activity is None:
            return

        with ui.dialog() as dialog:
            with ui.card().classes(
                'w-full '
                'max-w-[420px] '
                'p-6 '
                'rounded-[var(--radius-md)]'
            ):
                with ui.column().classes('w-full gap-4'):
                    ui.icon(
                        'delete_outline'
                    ).classes(
                        'text-3xl text-red-500'
                    )

                    ui.label(
                        'Delete Activity'
                    ).classes(
                        'text-xl font-bold text-gray-900'
                    )

                    ui.label(
                        'Are you sure you want to delete this '
                        'activity? This action cannot be undone.'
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
                                activity,
                            ),
                        ).props(
                            'unelevated no-caps'
                        ).classes(
                            'bg-red-600 text-white'
                        )

        dialog.open()

    def execute_delete(dialog, activity):
        try:
            delete_activity(
                activity.get('Activity_ID')
            )

            dialog.close()
            load_activities()

            ui.notify(
                'Activity deleted successfully.',
                type='positive',
            )

        except Exception as exc:
            ui.notify(
                f'Unable to delete activity: {exc}',
                type='negative',
            )

    # ======================================================
    # DIALOG UI
    # ======================================================

    with ui.dialog() as activity_dialog:
        state['dialog'] = activity_dialog

        with ui.card().classes(
            'w-full '
            'max-w-[700px] '
            'p-6 '
            'rounded-[var(--radius-md)]'
        ):
            with ui.column().classes('w-full gap-5'):

                with ui.row().classes(
                    'w-full items-start justify-between'
                ):
                    with ui.column().classes('gap-1'):
                        state['dialog_title'] = ui.label(
                            'Add Activity'
                        ).classes(
                            'text-xl font-bold text-gray-900'
                        )

                        state['dialog_description'] = ui.label(
                            'Enter the details of your activity.'
                        ).classes(
                            'text-sm text-gray-500'
                        )

                    ui.button(
                        icon='close',
                        on_click=activity_dialog.close,
                    ).props(
                        'flat round dense'
                    ).classes(
                        'text-gray-500'
                    )

                state['date_input'] = ui.input(
                    'Date'
                ).props(
                    'outlined type=date'
                ).classes('w-full')

                state['activity_type_input'] = ui.input(
                    'Activity Type',
                    placeholder='e.g. Work, Exercise, Study',
                ).props(
                    'outlined'
                ).classes('w-full')

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    state['duration_input'] = ui.number(
                        'Duration (minutes)',
                        value=0,
                        min=0,
                        step=1,
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[180px]'
                    )

                    state['people_count_input'] = ui.number(
                        'People Count',
                        value=0,
                        min=0,
                        step=1,
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[180px]'
                    )

                    state['cost_input'] = ui.number(
                        'Cost',
                        value=0,
                        min=0,
                        step=0.01,
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[180px]'
                    )

                with ui.row().classes(
                    'w-full gap-6 flex-wrap'
                ):
                    state['planned_input'] = ui.checkbox(
                        'Planned'
                    )

                    state['actual_input'] = ui.checkbox(
                        'Actually performed',
                        value=True,
                    )

                state['location_input'] = ui.input(
                    'Location',
                    placeholder='Where did the activity take place?',
                ).props(
                    'outlined'
                ).classes('w-full')

                state['notes_input'] = ui.textarea(
                    'Notes',
                    placeholder='Additional details...',
                ).props(
                    'outlined'
                ).classes('w-full')

                with ui.row().classes(
                    'w-full justify-end gap-2 pt-2'
                ):
                    ui.button(
                        'Cancel',
                        on_click=activity_dialog.close,
                    ).props(
                        'flat no-caps'
                    ).classes(
                        'text-gray-600'
                    )

                    ui.button(
                        'Save Activity',
                        icon='check',
                        on_click=save_activity,
                    ).props(
                        'unelevated no-caps'
                    ).classes(
                        'bg-primary text-white px-5'
                    )

    # ======================================================
    # PAGE HEADER
    # ======================================================

    with ui.column().classes(
        'w-full '
        'max-w-[1600px] '
        'mx-auto '
        'gap-6'
    ):
        with ui.row().classes(
            'w-full items-start justify-between gap-4 flex-wrap'
        ):
            with ui.column().classes('gap-1'):
                ui.label(
                    'Activities'
                ).classes(
                    'text-2xl font-bold text-gray-900'
                )

                ui.label(
                    'Manage, review, and organize your activities.'
                ).classes(
                    'text-sm text-gray-500'
                )

            ui.button(
                'Add Activity',
                icon='add',
                on_click=lambda: open_activity_dialog(),
            ).props(
                'unelevated no-caps'
            ).classes(
                'bg-primary text-white px-5 py-2.5 '
                'rounded-[var(--radius-md)]'
            )

        # ==================================================
        # SUMMARY
        # ==================================================

        with ui.row().classes('w-full gap-4 flex-wrap'):
            with ui.card().classes(
                'flex-1 min-w-[220px] p-4 '
                'rounded-[var(--radius-md)] '
                'shadow-none border border-gray-200'
            ):
                ui.label(
                    'Activities'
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
                    'Activity Types'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['types_label'] = ui.label(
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
                    label='Search activities',
                    placeholder='Search type, location, or notes...',
                    on_change=lambda e: set_search(
                        e.value or ''
                    ),
                ).props(
                    'outlined clearable'
                ).classes(
                    'flex-1 min-w-[260px]'
                )

                state['type_select'] = ui.select(
                    options=['All'],
                    value='All',
                    label='Activity Type',
                    on_change=lambda e: set_activity_type(
                        e.value or 'All'
                    ),
                ).props(
                    'outlined'
                ).classes(
                    'w-[220px]'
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
        # RECORDS TABLE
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
                        'Activity Records'
                    ).classes(
                        'text-base font-semibold text-gray-900'
                    )

                    ui.label(
                        'Your recorded activities'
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
                    'name': 'activity_type',
                    'label': 'Activity',
                    'field': 'activity_type',
                    'align': 'left',
                },
                {
                    'name': 'duration',
                    'label': 'Minutes',
                    'field': 'duration',
                    'align': 'left',
                },
                {
                    'name': 'planned',
                    'label': 'Planned',
                    'field': 'planned',
                    'align': 'left',
                },
                {
                    'name': 'actual',
                    'label': 'Actual',
                    'field': 'actual',
                    'align': 'left',
                },
                {
                    'name': 'location',
                    'label': 'Location',
                    'field': 'location',
                    'align': 'left',
                },
                {
                    'name': 'cost',
                    'label': 'Cost',
                    'field': 'cost',
                    'align': 'left',
                },
                {
                    'name': 'people_count',
                    'label': 'People',
                    'field': 'people_count',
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
                row_key='id',
            ).props(
                'flat separator=horizontal hide-pagination'
            ).classes('w-full')

            state['table'].add_slot(
                'body-cell-activity_type',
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
                                'edit-activity',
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
                                'delete-activity',
                                props.row
                            )"
                        />
                    </div>
                </q-td>
                '''
            )

            state['table'].on(
                'edit-activity',
                lambda event: open_activity_dialog(
                    find_activity(event.args)
                ),
            )

            state['table'].on(
                'delete-activity',
                lambda event: confirm_delete(
                    find_activity(event.args)
                ),
            )

    # ======================================================
    # INITIAL LOAD
    # ======================================================

    load_activities()

    if (
        state['return_to_tracker']
        and state['return_date']
    ):
        if len(state['activities']) == 0:
            open_activity_dialog()

        elif len(state['activities']) == 1:
            open_activity_dialog(state['activities'][0])

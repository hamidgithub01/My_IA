
from datetime import date
from nicegui import ui

from services.data.travel import (
    get_travel,
    get_travel_date,
    get_travel_record,
    add_travel,
    update_travel,
    delete_travel,
)


def travel_page():

    query_params = ui.context.client.request.query_params

    requested_date = query_params.get('date')
    return_to = query_params.get('return_to')

    return_date = None

    if return_to == 'daily-tracker' and requested_date:
        try:
            return_date = date.fromisoformat(requested_date).isoformat()
        except ValueError:
            return_date = None

    return_to_tracker = return_date is not None

    state = {
        'return_to_tracker': return_to_tracker,
        'return_date': return_date,
        'travel': [],
        'search': '',
        'purpose': 'All',
        'table': None,
        'count_label': None,
        'destinations_label': None,
        'purpose_select': None,
        'dialog': None,
        'dialog_title': None,
        'dialog_description': None,
        'editing_travel': None,
        'start_date_input': None,
        'end_date_input': None,
        'destination_input': None,
        'purpose_input': None,
        'transport_input': None,
        'planned_input': None,
        'actual_input': None,
        'expected_cost_input': None,
        'actual_cost_input': None,
        'notes_input': None,
    }

    # ======================================================
    # FILTERS
    # ======================================================

    def get_purposes():
        return sorted({
            str(record.get('Purpose')).strip()
            for record in state['travel']
            if record.get('Purpose')
            and str(record.get('Purpose')).strip()
        })

    def filtered_travel():
        records = state['travel']

        if state['purpose'] != 'All':
            records = [
                record for record in records
                if record.get('Purpose') == state['purpose']
            ]

        search = state['search'].lower().strip()

        if search:
            records = [
                record for record in records
                if search in ' '.join([
                    str(record.get('Destination') or ''),
                    str(record.get('Purpose') or ''),
                    str(record.get('Transport') or ''),
                    str(record.get('Notes') or ''),
                ]).lower()
            ]

        return records

    # ======================================================
    # VIEW
    # ======================================================

    def refresh_view():

        records = filtered_travel()

        rows = []

        for record in records:
            end_date = record.get('End_Date')

            actual_cost = record.get('Actual_Cost')

            rows.append({
                'id': record.get('Travel_ID'),
                'start_date': str(record.get('Start_Date') or ''),
                'end_date': (
                    str(end_date)
                    if end_date
                    else 'Ongoing'
                ),
                'destination': record.get('Destination') or '',
                'purpose': record.get('Purpose') or '—',
                'transport': record.get('Transport') or '—',
                'planned': (
                    'Yes' if record.get('Planned') else 'No'
                ),
                'actual': (
                    'Yes' if record.get('Actual') else 'No'
                ),
                'expected_cost': (
                    f"{float(record.get('Expected_Cost') or 0):,.2f}"
                ),
                'actual_cost': (
                    f'{float(actual_cost):,.2f}'
                    if actual_cost is not None
                    else '—'
                ),
            })

        state['table'].rows = rows
        state['table'].update()

        state['count_label'].text = str(len(state['travel']))

        destinations = {
            str(record.get('Destination') or '').strip()
            for record in state['travel']
            if record.get('Destination')
        }

        state['destinations_label'].text = str(len(destinations))

    def update_purpose_options():

        if state['purpose_select'] is None:
            return

        options = ['All'] + get_purposes()

        state['purpose_select'].options = options

        if state['purpose'] not in options:
            state['purpose'] = 'All'

        state['purpose_select'].value = state['purpose']
        state['purpose_select'].update()

    # ======================================================
    # LOAD
    # ======================================================

    def load_travel():

        try:
            if state['return_to_tracker']:
                records = get_travel_date(state['return_date'])
            else:
                records = get_travel()

            state['travel'] = records or []

            update_purpose_options()
            refresh_view()

        except Exception as exc:
            ui.notify(
                f'Unable to load travel records: {exc}',
                type='negative',
            )

    # ======================================================
    # FILTER CALLBACKS
    # ======================================================

    def set_search(value):
        state['search'] = value or ''
        refresh_view()

    def set_purpose(value):
        state['purpose'] = value or 'All'
        refresh_view()

    def clear_filters():

        state['search'] = ''
        state['purpose'] = 'All'

        search_input.value = ''
        search_input.update()

        state['purpose_select'].value = 'All'
        state['purpose_select'].update()

        refresh_view()

    # ======================================================
    # OPEN DIALOG
    # ======================================================

    def open_travel_dialog(record=None):

        state['editing_travel'] = record

        editing = record is not None

        state['dialog_title'].text = (
            'Edit Travel' if editing else 'Add Travel'
        )

        state['dialog_description'].text = (
            'Update the travel information below.'
            if editing
            else 'Enter the details of your trip.'
        )

        if editing:

            state['start_date_input'].value = str(
                record.get('Start_Date') or ''
            )[:10]

            end_date = record.get('End_Date')

            state['end_date_input'].value = (
                str(end_date)[:10]
                if end_date
                else ''
            )

            state['destination_input'].value = str(
                record.get('Destination') or ''
            )

            state['purpose_input'].value = str(
                record.get('Purpose') or ''
            )

            state['transport_input'].value = str(
                record.get('Transport') or ''
            )

            state['planned_input'].value = bool(
                record.get('Planned')
            )

            state['actual_input'].value = bool(
                record.get('Actual')
            )

            state['expected_cost_input'].value = float(
                record.get('Expected_Cost') or 0
            )

            actual_cost = record.get('Actual_Cost')

            state['actual_cost_input'].value = (
                float(actual_cost)
                if actual_cost is not None
                else None
            )

            state['notes_input'].value = str(
                record.get('Notes') or ''
            )

        else:

            state['start_date_input'].value = (
                state['return_date'] or ''
            )

            state['end_date_input'].value = ''
            state['destination_input'].value = ''
            state['purpose_input'].value = ''
            state['transport_input'].value = ''
            state['planned_input'].value = False
            state['actual_input'].value = False
            state['expected_cost_input'].value = 0
            state['actual_cost_input'].value = None
            state['notes_input'].value = ''

        for key in (
            'start_date_input',
            'end_date_input',
            'destination_input',
            'purpose_input',
            'transport_input',
            'planned_input',
            'actual_input',
            'expected_cost_input',
            'actual_cost_input',
            'notes_input',
        ):
            state[key].update()

        state['dialog'].open()

    # ======================================================
    # SAVE
    # ======================================================

    def save_travel():

        start_date = (
            state['start_date_input'].value or ''
        ).strip()

        end_date = (
            state['end_date_input'].value or ''
        ).strip() or None

        destination = (
            state['destination_input'].value or ''
        ).strip()

        if not start_date:
            ui.notify(
                'Please select a start date.',
                type='warning',
            )
            return

        try:
            start_date = date.fromisoformat(start_date).isoformat()

            if end_date:
                end_date = date.fromisoformat(end_date).isoformat()

                if end_date < start_date:
                    raise ValueError(
                        'End date cannot be before start date.'
                    )

        except ValueError as exc:
            ui.notify(
                f'Please check the travel dates: {exc}',
                type='warning',
            )
            return

        if not destination:
            ui.notify(
                'Please enter a destination.',
                type='warning',
            )
            return

        try:
            expected_cost = float(
                state['expected_cost_input'].value or 0
            )

            actual_cost_value = state['actual_cost_input'].value

            actual_cost = (
                float(actual_cost_value)
                if actual_cost_value not in (None, '')
                else None
            )

            if expected_cost < 0:
                raise ValueError(
                    'Expected cost cannot be negative.'
                )

            if actual_cost is not None and actual_cost < 0:
                raise ValueError(
                    'Actual cost cannot be negative.'
                )

        except (TypeError, ValueError) as exc:
            ui.notify(
                f'Please check the cost fields: {exc}',
                type='warning',
            )
            return

        purpose = (
            state['purpose_input'].value or ''
        ).strip() or None

        transport = (
            state['transport_input'].value or ''
        ).strip() or None

        planned = bool(state['planned_input'].value)
        actual = bool(state['actual_input'].value)

        notes = (
            state['notes_input'].value or ''
        ).strip() or None

        try:

            record = state['editing_travel']

            if record is None:

                add_travel(
                    start_date,
                    end_date,
                    destination,
                    purpose,
                    transport,
                    planned,
                    actual,
                    expected_cost,
                    actual_cost,
                    notes,
                )

                message = 'Travel record added successfully.'

            else:

                update_travel(
                    record.get('Travel_ID'),
                    start_date,
                    end_date,
                    destination,
                    purpose,
                    transport,
                    planned,
                    actual,
                    expected_cost,
                    actual_cost,
                    notes,
                )

                message = 'Travel record updated successfully.'

            state['dialog'].close()
            state['editing_travel'] = None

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
                load_travel()

        except Exception as exc:
            ui.notify(
                f'Unable to save travel record: {exc}',
                type='negative',
            )

    # ======================================================
    # FIND RECORD
    # ======================================================

    def find_travel(row):

        travel_id = row.get('id')

        for record in state['travel']:
            if record.get('Travel_ID') == travel_id:
                return record

        return None

    # ======================================================
    # DELETE
    # ======================================================

    def confirm_delete(record):

        if record is None:
            return

        with ui.dialog() as dialog:

            with ui.card().classes(
                'w-full max-w-[420px] p-6 '
                'rounded-[var(--radius-md)]'
            ):

                with ui.column().classes('w-full gap-4'):

                    ui.icon(
                        'delete_outline'
                    ).classes(
                        'text-3xl text-red-500'
                    )

                    ui.label(
                        'Delete Travel Record'
                    ).classes(
                        'text-xl font-bold text-gray-900'
                    )

                    ui.label(
                        'Are you sure you want to delete this '
                        'travel record? This action cannot be undone.'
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
                                record,
                            ),
                        ).props(
                            'unelevated no-caps'
                        ).classes(
                            'bg-red-600 text-white'
                        )

        dialog.open()

    def execute_delete(dialog, record):

        try:

            delete_travel(
                record.get('Travel_ID')
            )

            dialog.close()
            load_travel()

            ui.notify(
                'Travel record deleted successfully.',
                type='positive',
            )

        except Exception as exc:
            ui.notify(
                f'Unable to delete travel record: {exc}',
                type='negative',
            )

    # ======================================================
    # DIALOG UI
    # ======================================================

    with ui.dialog() as travel_dialog:

        state['dialog'] = travel_dialog

        with ui.card().classes(
            'w-full max-w-[700px] p-6 '
            'rounded-[var(--radius-md)]'
        ):

            with ui.column().classes('w-full gap-5'):

                with ui.row().classes(
                    'w-full items-start justify-between'
                ):

                    with ui.column().classes('gap-1'):

                        state['dialog_title'] = ui.label(
                            'Add Travel'
                        ).classes(
                            'text-xl font-bold text-gray-900'
                        )

                        state['dialog_description'] = ui.label(
                            'Enter the details of your trip.'
                        ).classes(
                            'text-sm text-gray-500'
                        )

                    ui.button(
                        icon='close',
                        on_click=travel_dialog.close,
                    ).props(
                        'flat round dense'
                    ).classes(
                        'text-gray-500'
                    )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):

                    state['start_date_input'] = ui.input(
                        'Start Date'
                    ).props(
                        'outlined type=date'
                    ).classes(
                        'flex-1 min-w-[200px]'
                    )

                    state['end_date_input'] = ui.input(
                        'End Date (optional)'
                    ).props(
                        'outlined type=date'
                    ).classes(
                        'flex-1 min-w-[200px]'
                    )

                state['destination_input'] = ui.input(
                    'Destination',
                    placeholder='Where are you going?',
                ).props(
                    'outlined'
                ).classes('w-full')

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):

                    state['purpose_input'] = ui.input(
                        'Purpose',
                        placeholder='e.g. Work, Vacation, Family',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[200px]'
                    )

                    state['transport_input'] = ui.input(
                        'Transport',
                        placeholder='e.g. Car, Train, Bus',
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[200px]'
                    )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):

                    state['expected_cost_input'] = ui.number(
                        'Expected Cost',
                        value=0,
                        min=0,
                        step=0.01,
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[200px]'
                    )

                    state['actual_cost_input'] = ui.number(
                        'Actual Cost (optional)',
                        value=None,
                        min=0,
                        step=0.01,
                    ).props(
                        'outlined'
                    ).classes(
                        'flex-1 min-w-[200px]'
                    )

                with ui.row().classes(
                    'w-full gap-6 flex-wrap'
                ):

                    state['planned_input'] = ui.checkbox(
                        'Planned'
                    )

                    state['actual_input'] = ui.checkbox(
                        'Trip actually happened'
                    )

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
                        on_click=travel_dialog.close,
                    ).props(
                        'flat no-caps'
                    ).classes(
                        'text-gray-600'
                    )

                    ui.button(
                        'Save Travel',
                        icon='check',
                        on_click=save_travel,
                    ).props(
                        'unelevated no-caps'
                    ).classes(
                        'bg-primary text-white px-5'
                    )

    # ======================================================
    # PAGE HEADER
    # ======================================================

    with ui.column().classes(
        'w-full max-w-[1600px] mx-auto gap-6'
    ):

        with ui.row().classes(
            'w-full items-start justify-between gap-4 flex-wrap'
        ):

            with ui.column().classes('gap-1'):

                ui.label(
                    'Travel'
                ).classes(
                    'text-2xl font-bold text-gray-900'
                )

                ui.label(
                    'Manage, review, and organize your trips.'
                ).classes(
                    'text-sm text-gray-500'
                )

            ui.button(
                'Add Travel',
                icon='add',
                on_click=lambda: open_travel_dialog(),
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
                    'Travel Records'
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
                    'Destinations'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['destinations_label'] = ui.label(
                    '0'
                ).classes(
                    'text-2xl font-bold text-gray-900 mt-1'
                )

        # ==================================================
        # FILTERS
        # ==================================================

        with ui.card().classes(
            'w-full p-4 rounded-[var(--radius-md)] '
            'shadow-none border border-gray-200'
        ):

            with ui.row().classes(
                'w-full items-end gap-3 flex-wrap'
            ):

                search_input = ui.input(
                    label='Search travel',
                    placeholder='Search destination, purpose, transport, or notes...',
                    on_change=lambda e: set_search(
                        e.value or ''
                    ),
                ).props(
                    'outlined clearable'
                ).classes(
                    'flex-1 min-w-[260px]'
                )

                state['purpose_select'] = ui.select(
                    options=['All'],
                    value='All',
                    label='Purpose',
                    on_change=lambda e: set_purpose(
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
                        'Travel Records'
                    ).classes(
                        'text-base font-semibold text-gray-900'
                    )

                    ui.label(
                        'Your recorded trips'
                    ).classes(
                        'text-xs text-gray-500'
                    )

            columns = [
                {
                    'name': 'start_date',
                    'label': 'Start Date',
                    'field': 'start_date',
                    'align': 'left',
                },
                {
                    'name': 'end_date',
                    'label': 'End Date',
                    'field': 'end_date',
                    'align': 'left',
                },
                {
                    'name': 'destination',
                    'label': 'Destination',
                    'field': 'destination',
                    'align': 'left',
                },
                {
                    'name': 'purpose',
                    'label': 'Purpose',
                    'field': 'purpose',
                    'align': 'left',
                },
                {
                    'name': 'transport',
                    'label': 'Transport',
                    'field': 'transport',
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
                    'name': 'expected_cost',
                    'label': 'Expected Cost',
                    'field': 'expected_cost',
                    'align': 'left',
                },
                {
                    'name': 'actual_cost',
                    'label': 'Actual Cost',
                    'field': 'actual_cost',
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
                'body-cell-destination',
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
                                'edit-travel',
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
                                'delete-travel',
                                props.row
                            )"
                        />
                    </div>
                </q-td>
                '''
            )

            state['table'].on(
                'edit-travel',
                lambda event: open_travel_dialog(
                    find_travel(event.args)
                ),
            )

            state['table'].on(
                'delete-travel',
                lambda event: confirm_delete(
                    find_travel(event.args)
                ),
            )

    # ======================================================
    # INITIAL LOAD
    # ======================================================

    load_travel()

    if state['return_to_tracker']:

        if len(state['travel']) == 0:
            open_travel_dialog()

        elif len(state['travel']) == 1:
            open_travel_dialog(state['travel'][0])

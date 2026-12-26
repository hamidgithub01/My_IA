
from nicegui import ui
from services.data.daily_tracking import start_review

from services.data.health import (
    get_health_records,
    get_health_record_date,
    add_health_record,
    update_health_record,
    delete_health_record,
)


HEALTH_STATUS_OPTIONS = {
    'Healthy — No health problem currently affecting me': 'Healthy',
    'Sick — I currently have an illness or symptoms': 'Sick',
    'Recovering — I am recovering from a recent illness': 'Recovering',
    'Monitoring — I am watching a health issue that needs follow-up': 'Monitoring',
}

ENERGY_OPTIONS = {
    'I could not do most of my daily activities because of exhaustion': 0,
    'I was very tired and could only manage essential tasks': 2,
    'I completed some activities but needed frequent rest': 4,
    'I managed my usual activities, with some tiredness': 6,
    'I was active and completed my activities without noticeable tiredness': 8,
    'I felt very energetic and could do extra activities easily': 10,
}

SEVERITY_OPTIONS = {
    'I had no symptoms': 0,
    'I noticed symptoms, but they did not affect my day': 1,
    'I felt some discomfort, but continued my day normally': 2,
    'I had to reduce some activities or take breaks': 3,
    'My symptoms prevented me from doing some usual activities': 4,
    'My symptoms prevented me from doing most daily activities': 5,
}

PHYSICAL_ACTIVITY_OPTIONS = {
    'Sedentary — Mostly sitting or lying down; movement only for essential daily needs': 'sedentary',

    'Very Light — Brief, occasional movement; short, slow walks or standing for short periods': 'very_light',

    'Light — Frequent easy movement or 30–90 minutes of light activity; breathing stays normal': 'light',

    'Moderate — 30–60 minutes of moderate activity, such as brisk walking; breathing becomes faster, but conversation remains comfortable': 'moderate',

    'High — 60–120 minutes of moderate activity, OR several hours of light-to-moderate physical work, such as standing, walking repeatedly, and manual work': 'high',

    'Very High — Prolonged strenuous activity, heavy lifting, or intense physical work requiring substantial muscular effort and noticeably increased breathing': 'very_high',
}


SUGAR_INTAKE_OPTIONS = {
    'None — 0 g/day; no added or free sugars': 'none',

    'Very Low — 1–5 g/day; approximately ¼–1 teaspoon': 'very_low',

    'Low — 6–15 g/day; approximately 1½–4 teaspoons': 'low',

    'Moderate — 16–25 g/day; approximately 4–6 teaspoons': 'moderate',

    'High — 26–50 g/day; approximately 7–12 teaspoons': 'high',

    'Very High — More than 50 g/day; more than 12 teaspoons': 'very_high',
}


SLEEP_QUALITY_OPTIONS = {
    '1 — Very Poor: I slept very badly. I woke up many times or had great difficulty falling asleep. I feel exhausted.': '1',

    '2 — Poor: I had trouble sleeping. I woke up several times and did not feel well-rested.': '2',

    '3 — Fair: My sleep was acceptable, but I woke up at least once or did not feel fully rested.': '3',

    '4 — Good: I slept well with few interruptions. I woke up feeling mostly rested.': '4',

    '5 — Excellent: I slept comfortably through the night. I woke up refreshed and fully rested.': '5',
}

WATER_INTAKE_OPTIONS = {
    f'{value / 100:.2f} L': f'{value / 100:.2f}'
    for value in range(0, 501, 25)
}

SUGAR_INTAKE_ALIASES = {
    'none': 'none',
    'no sugar': 'none',
    'no added sugar': 'none',
    'very low': 'very_low',
    'low': 'low',
    'medium': 'moderate',
    'moderate': 'moderate',
    'high': 'high',
    'very high': 'very_high',
}


PHYSICAL_ACTIVITY_ALIASES = {
    'sedentary': 'sedentary',
    'very light': 'very_light',
    'light': 'light',
    'medium': 'moderate',
    'moderate': 'moderate',
    'high': 'high',
    'very high': 'very_high',
}

def _select_options(options):
    return {
        value: label
        for label, value in options.items()
    }

def _option_label(options, value):
    for label, option_value in options.items():
        if _same_option_value(option_value, value):
            return label
    return f'Existing value: {value}'


def _same_option_value(left, right):
    if str(left) == str(right):
        return True
    try:
        return float(left) == float(right)
    except (TypeError, ValueError):
        return False


def _options_with_legacy_value(options, value):
    result = dict(options)
    if value is not None and not any(
        _same_option_value(value, option_value)
        for option_value in options.values()
    ):
        result[f'Existing value: {value} (legacy)'] = value
    return result

def _normalize_category_value(options, value, aliases):
    if value is None:
        return None

    raw_value = str(value).strip()

    if not raw_value:
        return None

    for option_value in options.values():
        if str(option_value).casefold() == raw_value.casefold():
            return option_value

    return aliases.get(raw_value.casefold(), raw_value)


def _category_label(options, aliases, value):
    normalized = _normalize_category_value(
        options,
        value,
        aliases,
    )

    if normalized is None:
        return ''

    return _option_label(options, normalized)

def health_page():
    query = ui.context.client.request.query_params

    return_date = query.get('date')
    return_to_tracker = (
        query.get('return_to') == 'daily-tracker'
    )

    if return_to_tracker:
        try:
            from datetime import date
            return_date = date.fromisoformat(return_date)
        except (TypeError, ValueError):
            return_to_tracker = False
            return_date = None

    ui.add_head_html('''
    <style>
        .health-choice-popup .q-item {
            min-height: 48px;
            padding: 10px 16px;
        }

        .health-choice-popup .q-item__label {
            font-size: 14px;
            font-weight: 500;
            line-height: 1.6;
            color: #1f2937;
            white-space: normal;
        }

        .health-choice-popup .q-item--active {
            background: #eef2ff;
        }

        .health-choice-popup .q-item--active .q-item__label {
            color: #3730a3;
            font-weight: 600;
        }
    </style>
    ''')
    state = {
        'records': [],
        'return_to_tracker': return_to_tracker,
        'return_date': return_date,
        'search': '',
        'status': 'All',
        'table': None,
        'total_label': None,
        'count_label': None,
        'healthy_label': None,
        'severity_label': None,
        'status_select': None,
        'dialog': None,
        'dialog_title': None,
        'dialog_description': None,
        'editing_record': None,
        'date_input': None,
        'status_input': None,
        'energy_input': None,
        'symptoms_input': None,
        'severity_input': None,
        'treatment_input': None,
        'physical_activity_input': None,
        'sugar_intake_input': None,
        'sleep_quality_input': None,
        'water_intake_input': None,
        'notes_input': None,
    }

    def get_statuses():
        return sorted({
            str(record.get('Health_Status', '')).strip()
            for record in state['records']
            if record.get('Health_Status')
        })

    def filtered_records():
        search = state['search'].strip().lower()
        status = state['status']

        result = []

        for record in state['records']:
            record_status = str(
                record.get('Health_Status', '')
            ).strip()

            if status != 'All' and record_status != status:
                continue

            if search:
                searchable = ' '.join([
                    record_status,
                    str(record.get('Symptoms', '') or ''),
                    str(record.get('Treatment', '') or ''),
                    str(record.get('Physical_Activity', '') or ''),
                    str(record.get('Sugar_Intake', '') or ''),
                    str(record.get('Sleep_Quality', '') or ''),
                    str(record.get('Water_Intake', '') or ''),
                    str(record.get('Notes', '') or ''),
                ]).lower()

                if search not in searchable:
                    continue

            result.append(record)

        return result

    def format_date(value):
        if value is None or value == '':
            return ''

        if hasattr(value, 'strftime'):
            return value.strftime('%Y-%m-%d')

        return str(value)

    def format_number(value):
        if value is None or value == '':
            return ''

        try:
            return f'{float(value):.2f}'
        except (TypeError, ValueError):
            return str(value)

    def refresh_view():
        rows = []

        for record in filtered_records():
            rows.append({
                'id': record.get('Health_ID'),
                'date': format_date(record.get('Date')),
                'status': str(
                    record.get('Health_Status', '') or ''
                ),
                'energy': (
                    _option_label(ENERGY_OPTIONS, record.get('Energy_Level'))
                    if record.get('Energy_Level') is not None
                    else ''
                ),
                'symptoms': str(
                    record.get('Symptoms', '') or ''
                ),
                'severity': (
                    _option_label(SEVERITY_OPTIONS, record.get('Severity'))
                    if record.get('Severity') is not None
                    else ''
                ),
                'treatment': str(
                    record.get('Treatment', '') or ''
                ),
                'physical_activity': _category_label(
                    PHYSICAL_ACTIVITY_OPTIONS,
                    PHYSICAL_ACTIVITY_ALIASES,
                    record.get('Physical_Activity'),
                ),

                'sugar_intake': _category_label(
                    SUGAR_INTAKE_OPTIONS,
                    SUGAR_INTAKE_ALIASES,
                    record.get('Sugar_Intake'),
                ),
                'sleep_quality': str(
                    record.get('Sleep_Quality', '') or ''
                ),
                'water_intake': str(
                    record.get('Water_Intake', '') or ''
                ),
                'notes': str(
                    record.get('Notes', '') or ''
                ),
            })

        if state['table'] is not None:
            state['table'].rows = rows
            state['table'].update()

        records = filtered_records()

        if state['count_label'] is not None:
            state['count_label'].text = str(len(records))

        if state['total_label'] is not None:
            state['total_label'].text = (
                f'{len(state["records"])}'
            )

        healthy_count = sum(
            1
            for record in records
            if str(
                record.get('Health_Status', '')
            ).strip().lower()
            in {
                'healthy',
                'good',
                'normal',
                'well',
            }
        )

        if state['healthy_label'] is not None:
            state['healthy_label'].text = str(
                healthy_count
            )

        severity_values = [
            int(record.get('Severity') or 0)
            for record in records
        ]

        average_severity = (
            sum(severity_values) / len(severity_values)
            if severity_values
            else 0
        )

        if state['severity_label'] is not None:
            state['severity_label'].text = (
                f'{average_severity:.1f}'
            )

    def update_status_options():
        select = state['status_select']

        if select is None:
            return

        options = ['All'] + get_statuses()

        if state['status'] not in options:
            state['status'] = 'All'

        select.options = options
        select.value = state['status']
        select.update()

    def load_records():
        try:
            if (
                state['return_to_tracker']
                and state['return_date']
            ):
                record = get_health_record_date(
                    state['return_date']
                )

                state['records'] = (
                    [record] if record else []
                )
            else:
                state['records'] = (
                    get_health_records() or []
                )

        except Exception as exc:
            state['records'] = []

            ui.notify(
                f'Unable to load health records: {exc}',
                type='negative',
            )

        update_status_options()
        refresh_view()

    def set_search(value):
        state['search'] = value or ''
        refresh_view()

    def set_status(value):
        state['status'] = value or 'All'
        refresh_view()

    def clear_filters():
        state['search'] = ''
        state['status'] = 'All'

        search_input.value = ''
        search_input.update()

        update_status_options()
        refresh_view()

    def open_health_dialog(record=None):
        state['editing_record'] = record

        editing = record is not None

        state['dialog_title'].text = (
            'Edit Health Record'
            if editing
            else 'Add Health Record'
        )

        state['dialog_description'].text = (
            'Update the health information below.'
            if editing
            else 'Enter the details of your health record.'
        )

        if editing:
            state['date_input'].value = format_date(
                record.get('Date')
            )

            existing_status = str(
                record.get('Health_Status', '') or ''
            )
            state['status_input'].options = _select_options(
                _options_with_legacy_value(
                    HEALTH_STATUS_OPTIONS, existing_status
                )
            )
            state['status_input'].value = existing_status

            existing_energy = record.get('Energy_Level')
            state['energy_input'].options = _select_options(
                _options_with_legacy_value(ENERGY_OPTIONS, existing_energy)
            )
            state['energy_input'].value = (
                float(existing_energy)
                if existing_energy is not None
                else None
            )

            state['symptoms_input'].value = str(
                record.get('Symptoms', '') or ''
            )

            existing_severity = record.get('Severity')
            state['severity_input'].options = _select_options(
                _options_with_legacy_value(SEVERITY_OPTIONS, existing_severity)
            )
            state['severity_input'].value = (
                int(existing_severity)
                if existing_severity is not None
                else None
            )

            state['treatment_input'].value = str(
                record.get('Treatment', '') or ''
            )

            existing_activity = _normalize_category_value(
                PHYSICAL_ACTIVITY_OPTIONS,
                record.get('Physical_Activity'),
                PHYSICAL_ACTIVITY_ALIASES,
            )

            state['physical_activity_input'].options = _select_options(
                _options_with_legacy_value(
                    PHYSICAL_ACTIVITY_OPTIONS,
                    existing_activity,
                )
            )
            state['physical_activity_input'].value = existing_activity


            existing_sugar = _normalize_category_value(
                SUGAR_INTAKE_OPTIONS,
                record.get('Sugar_Intake'),
                SUGAR_INTAKE_ALIASES,
            )

            state['sugar_intake_input'].options = _select_options(
                _options_with_legacy_value(
                    SUGAR_INTAKE_OPTIONS,
                    existing_sugar,
                )
            )
            state['sugar_intake_input'].value = existing_sugar

            existing_sleep = str(
                record.get('Sleep_Quality', '') or ''
            ).strip()

            state['sleep_quality_input'].options = _select_options(
                _options_with_legacy_value(
                    SLEEP_QUALITY_OPTIONS,
                    existing_sleep,
                )
            )

            state['sleep_quality_input'].value = existing_sleep or None

            existing_water = str(
                    record.get('Water_Intake', '') or ''
                ).strip()

            state['water_intake_input'].options = _select_options(
                    _options_with_legacy_value(
                        WATER_INTAKE_OPTIONS,
                        existing_water,
                    )
            )

            state['water_intake_input'].value = existing_water or None

            state['notes_input'].value = str(
                record.get('Notes', '') or ''
            )

        else:
            state['date_input'].value = (
                state['return_date'].isoformat()
                if state['return_to_tracker']
                and state['return_date']
                else ''
            )
            state['status_input'].options = _select_options(HEALTH_STATUS_OPTIONS)
            state['status_input'].value = None
            state['energy_input'].options = _select_options(ENERGY_OPTIONS)
            state['energy_input'].value = None
            state['symptoms_input'].value = ''
            state['severity_input'].options = _select_options(SEVERITY_OPTIONS)
            state['severity_input'].value = None
            state['treatment_input'].value = ''
            state['physical_activity_input'].options = _select_options(PHYSICAL_ACTIVITY_OPTIONS)
            state['physical_activity_input'].value = None
            state['sugar_intake_input'].options = _select_options( SUGAR_INTAKE_OPTIONS)
            state['sugar_intake_input'].value = None
            state['sleep_quality_input'].value = ''
            state['water_intake_input'].options = _select_options(
                WATER_INTAKE_OPTIONS
            )
            state['water_intake_input'].value = None
            state['notes_input'].value = ''

        for key in (
            'date_input',
            'status_input',
            'energy_input',
            'symptoms_input',
            'severity_input',
            'treatment_input',
            'physical_activity_input',
            'sugar_intake_input',
            'sleep_quality_input',
            'water_intake_input',
            'notes_input',
        ):
            state[key].update()

        state['dialog'].open()

    def save_health_record():
        date = (
            state['date_input'].value or ''
        ).strip()

        health_status = (
            state['status_input'].value or ''
        ).strip()

        energy_level = state['energy_input'].value

        symptoms = (
            state['symptoms_input'].value or ''
        ).strip()

        severity = state['severity_input'].value

        treatment = (
            state['treatment_input'].value or ''
        ).strip()

        physical_activity = (
            state['physical_activity_input'].value or ''
        ).strip()

        sugar_intake = (
            state['sugar_intake_input'].value or ''
        ).strip()

        sleep_quality = (
            state['sleep_quality_input'].value or ''
        ).strip()

        water_intake = (
            state['water_intake_input'].value or ''
        ).strip()

        notes = (
            state['notes_input'].value or ''
        ).strip()

        if not date:
            ui.notify(
                'Please select a date.',
                type='warning',
            )
            return

        if not health_status:
            ui.notify(
                'Please select a health status.',
                type='warning',
            )
            return

        try:
            record = state['editing_record']

            if energy_level in ('', None):
                energy_level = None
            else:
                energy_level = float(energy_level)
                allowed_energy = set(ENERGY_OPTIONS.values())
                legacy_energy_unchanged = (
                    record is not None
                    and record.get('Energy_Level') is not None
                    and float(record.get('Energy_Level')) == energy_level
                )
                if energy_level not in allowed_energy and not legacy_energy_unchanged:
                    ui.notify(
                        'Please choose one of the available energy descriptions.',
                        type='warning',
                    )
                    return

            if severity in ('', None):
                severity = None
            else:
                severity = int(severity)
                allowed_severity = set(SEVERITY_OPTIONS.values())
                legacy_severity_unchanged = (
                    record is not None
                    and record.get('Severity') is not None
                    and int(record.get('Severity')) == severity
                )
                if severity not in allowed_severity and not legacy_severity_unchanged:
                    ui.notify(
                        'Please choose one of the available symptom-impact descriptions.',
                        type='warning',
                    )
                    return

            if record is None:
                add_health_record(
                    date,
                    health_status,
                    energy_level,
                    symptoms,
                    severity,
                    treatment,
                    physical_activity,
                    sugar_intake,
                    sleep_quality,
                    water_intake,
                    notes,
                )

                start_review(date, 'health')

                message = (
                    'Health record added successfully.'
                )

            else:
                update_health_record(
                    record.get('Health_ID'),
                    date,
                    health_status,
                    energy_level,
                    symptoms,
                    severity,
                    treatment,
                    physical_activity,
                    sugar_intake,
                    sleep_quality,
                    water_intake,
                    notes,
                )

                old_date = str(
                    record.get('Date') or ''
                ).strip()

                start_review(old_date, 'health')

                if old_date != date:
                    start_review(date, 'health')

                message = (
                    'Health record updated successfully.'
                )

            state['dialog'].close()
            state['editing_record'] = None

            ui.notify(
                message,
                type='positive',
            )

            if state['return_to_tracker']:
                ui.navigate.to(
                    '/daily-tracker?date='
                    f'{state["return_date"].isoformat()}'
                )
            else:
                load_records()

        except Exception as exc:
            ui.notify(
                f'Unable to save health record: {exc}',
                type='negative',
            )

    def find_record(row):
        health_id = row.get('id')

        for record in state['records']:
            if record.get('Health_ID') == health_id:
                return record

        return None

    def confirm_delete(record):
        if record is None:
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
                        'Delete Health Record'
                    ).classes(
                        'text-xl font-bold text-gray-900'
                    )

                    ui.label(
                        'Are you sure you want to delete this '
                        'health record? This action cannot be undone.'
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
            record_date = str(
                record.get('Date') or ''
            ).strip()

            delete_health_record(
                record.get('Health_ID')
            )

            start_review(record_date, 'health')

            dialog.close()
            load_records()

            ui.notify(
                'Health record deleted successfully.',
                type='positive',
            )

        except Exception as exc:
            ui.notify(
                f'Unable to delete health record: {exc}',
                type='negative',
            )

    with ui.dialog() as health_dialog:
        state['dialog'] = health_dialog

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
                            'Add Health Record'
                        ).classes(
                            'text-xl font-bold text-gray-900'
                        )

                        state['dialog_description'] = ui.label(
                            'Enter the details of your health record.'
                        ).classes(
                            'text-sm text-gray-500'
                        )

                    ui.button(
                        icon='close',
                        on_click=health_dialog.close,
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
                        'flex-1 min-w-[200px]'
                    )

                    state['status_input'] = ui.select(
                        options=_select_options(HEALTH_STATUS_OPTIONS),
                        label='How would you describe your overall health today?',
                    ).props(
                        'outlined clearable'
                    ).classes(
                        'flex-1 min-w-[260px]'
                    )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    state['energy_input'] = ui.select(
                        options=_select_options(ENERGY_OPTIONS),
                        label='How active and energetic did you feel today?',
                    ).props(
                        'outlined clearable popup-content-class=health-choice-popup'
                    ).classes(
                        'flex-1 min-w-[280px]'
                    )

                    state['severity_input'] = ui.select(
                        options=_select_options(SEVERITY_OPTIONS),
                        label='How much did your symptoms affect your day?',
                    ).props(
                        'outlined clearable popup-content-class=health-choice-popup'
                    ).classes(
                        'flex-1 min-w-[280px]'
                    )

                state['symptoms_input'] = ui.input(
                    'Symptoms',
                    placeholder='Describe symptoms...',
                ).props(
                    'outlined'
                ).classes(
                    'w-full'
                )

                state['treatment_input'] = ui.input(
                    'Treatment',
                    placeholder='Treatment or medication...',
                ).props(
                    'outlined'
                ).classes(
                    'w-full'
                )

                with ui.row().classes('w-full gap-3 flex-wrap'):

                    with ui.column().classes('flex-1 min-w-[220px] gap-1'):
                        state['physical_activity_input'] = ui.select(
                            _select_options(PHYSICAL_ACTIVITY_OPTIONS),
                            label='Physical Activity',
                            value=None,
                        ).props(
                            'outlined popup-content-class=health-choice-popup'
                        ).classes('w-full')

                        ui.label(
                            'Consider your entire day, including work, walking, household tasks, and exercise. '
                            'Several hours of standing, repeated walking, and manual work can count as High activity.'
                        ).classes(
                            'text-xs text-gray-500 leading-relaxed'
                        )

                        with ui.column().classes('flex-1 min-w-[220px] gap-1'):
                            state['sugar_intake_input'] = ui.select(
                                _select_options(SUGAR_INTAKE_OPTIONS),
                                label='Sugar Intake',
                                value=None,
                            ).props(
                                'outlined popup-content-class=health-choice-popup'
                            ).classes('w-full')

                            ui.label(
                                'Estimate your total daily free sugar intake. Include added sugar, honey, syrups, '
                                'sweetened drinks, and fruit juice. Do not count sugar in whole fruit.'
                            ).classes(
                                'text-xs text-gray-500 leading-relaxed'
                            )

                with ui.row().classes(
                    'w-full gap-3 flex-wrap'
                ):
                    state['sleep_quality_input'] = ui.select(
                        options=_select_options(SLEEP_QUALITY_OPTIONS),
                        label='Sleep Quality',
                        value=None,
                    ).props(
                        'outlined clearable popup-content-class=health-choice-popup'
                    ).classes(
                        'flex-1 min-w-[280px]'
                    )

                    state['water_intake_input'] = ui.select(
                        options=_select_options(WATER_INTAKE_OPTIONS),
                        label='Water Intake (L)',
                        value=None,
                    ).props(
                        'outlined clearable popup-content-class=health-choice-popup'
                    ).classes(
                        'flex-1 min-w-[280px]'
                    )

                state['notes_input'] = ui.textarea(
                    'Notes',
                    placeholder='Additional notes...',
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
                        on_click=health_dialog.close,
                    ).props(
                        'flat no-caps'
                    ).classes(
                        'text-gray-600'
                    )

                    ui.button(
                        'Save Health Record',
                        icon='check',
                        on_click=save_health_record,
                    ).props(
                        'unelevated no-caps'
                    ).classes(
                        'bg-primary text-white px-5'
                    )

    with ui.column().classes(
        'w-full '
        'max-w-[1600px] '
        'mx-auto '
        'gap-6'
    ):
        with ui.row().classes(
            'w-full items-start justify-between gap-4 flex-wrap'
        ):
            with ui.column().classes(
                'gap-1'
            ):
                ui.label(
                    'Health'
                ).classes(
                    'text-2xl font-bold text-gray-900'
                )

                ui.label(
                    'Track, review, and manage your health records.'
                ).classes(
                    'text-sm text-gray-500'
                )

            ui.button(
                'Add Health Record',
                icon='add',
                on_click=lambda: open_health_dialog(),
            ).props(
                'unelevated no-caps'
            ).classes(
                'bg-primary '
                'text-white '
                'px-5 '
                'py-2.5 '
                'rounded-[var(--radius-md)]'
            )

        with ui.row().classes(
            'w-full gap-4 flex-wrap'
        ):
            with ui.card().classes(
                'flex-1 min-w-[220px] p-4 '
                'rounded-[var(--radius-md)] '
                'shadow-none border border-gray-200'
            ):
                ui.label(
                    'Total Records'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['total_label'] = ui.label(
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
                    'Filtered Records'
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
                    'Healthy Days'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['healthy_label'] = ui.label(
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
                    'Average Symptom Impact'
                ).classes(
                    'text-xs font-medium text-gray-500'
                )

                state['severity_label'] = ui.label(
                    '0.0'
                ).classes(
                    'text-2xl font-bold text-gray-900 mt-1'
                )

        with ui.card().classes(
            'w-full p-4 '
            'rounded-[var(--radius-md)] '
            'shadow-none border border-gray-200'
        ):
            with ui.row().classes(
                'w-full items-end gap-3 flex-wrap'
            ):
                search_input = ui.input(
                    label='Search health records',
                    placeholder=(
                        'Search status, symptoms, treatment, '
                        'activity, or notes...'
                    ),
                    on_change=lambda e: set_search(
                        e.value or ''
                    ),
                ).props(
                    'outlined clearable'
                ).classes(
                    'flex-1 min-w-[280px]'
                )

                state['status_select'] = ui.select(
                    options=['All'],
                    value='All',
                    label='Health Status',
                    on_change=lambda e: set_status(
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

        with ui.card().classes(
            'w-full p-0 overflow-hidden '
            'rounded-[var(--radius-md)] '
            'shadow-none border border-gray-200'
        ):
            with ui.row().classes(
                'w-full items-center justify-between '
                'px-5 py-4 border-b border-gray-200'
            ):
                with ui.column().classes(
                    'gap-0'
                ):
                    ui.label(
                        'Health Records'
                    ).classes(
                        'text-base font-semibold text-gray-900'
                    )

                    ui.label(
                        'Your recorded health information'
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
                    'name': 'status',
                    'label': 'Status',
                    'field': 'status',
                    'align': 'left',
                },
                {
                    'name': 'energy',
                    'label': 'Energy',
                    'field': 'energy',
                    'align': 'right',
                },
                {
                    'name': 'symptoms',
                    'label': 'Symptoms',
                    'field': 'symptoms',
                    'align': 'left',
                },
                {
                    'name': 'severity',
                    'label': 'Severity',
                    'field': 'severity',
                    'align': 'right',
                },
                {
                    'name': 'physical_activity',
                    'label': 'Activity',
                    'field': 'physical_activity',
                    'align': 'left',
                },
                {
                    'name': 'sleep_quality',
                    'label': 'Sleep',
                    'field': 'sleep_quality',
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
            ).classes(
                'w-full'
            )

            state['table'].add_slot(
                'body-cell-status',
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
                'body-cell-energy',
                r'''
                <q-td :props="props">
                    <span class="font-semibold text-gray-900">
                        {{ props.value || '—' }}
                    </span>
                </q-td>
                '''
            )

            state['table'].add_slot(
                'body-cell-severity',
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
                                'edit-health',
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
                                'delete-health',
                                props.row
                            )"
                        />
                    </div>
                </q-td>
                '''
            )

            state['table'].on(
                'edit-health',
                lambda event: open_health_dialog(
                    find_record(event.args)
                ),
            )

            state['table'].on(
                'delete-health',
                lambda event: confirm_delete(
                    find_record(event.args)
                ),
            )

    load_records()

    if (
        state['return_to_tracker']
        and state['return_date']
    ):
        health_count = len(state['records'])

        if health_count == 0:
            open_health_dialog()

        elif health_count == 1:
            open_health_dialog(
                state['records'][0]
            )

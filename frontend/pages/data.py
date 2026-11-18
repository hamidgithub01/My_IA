

from nicegui import ui

from frontend.components import (
    app_card,
    metric_card,
    section_title,
    badge,
    empty_chart,
)

from frontend.services.data_service import (
    load_data_page_data,
    load_table_explorer_data,
)

# ==========================================================
# DATA PAGE
# ==========================================================

# ==========================================================
# DATA PAGE
# ==========================================================

DATA_SOURCE_TABLES = {
    'expenses': ('expenses',),
    'income': ('income',),
    'days': ('days',),
    'events': ('events',),
    'health': ('health_records',),
    'sleep': ('sleep',),
    'budgets': ('budgets',),
    'context': (
        'settings',
        'activities',
        'goals',
        'model_history',
        'plans',
        'prediction_feedback',
        'recurring',
        'travel',
    ),
}


def data_page():

    explorer_state = {
        'source': None,
        'table': None,
        'page': 1,
        'page_size': 25,
        'search': '',
    }

    @ui.refreshable
    def render_page():
        try:
            data = load_data_page_data()
            error_message = None
        except Exception as exc:
            data = None
            error_message = str(exc)

        with ui.column().classes('data-page w-full min-w-0 gap-6'):
            _page_header(render_page.refresh)

            if data is None:
                with app_card(
                    title='Data unavailable',
                    subtitle='The database counts could not be loaded',
                    icon='database',
                ):
                    ui.label(
                        'Check the database connection, then use Refresh.'
                    ).classes('text-sm text-secondary-app')

                    ui.label(error_message or 'Unknown error').classes(
                        'text-xs text-secondary-app'
                    )
            else:
                _development_notice()
                _overview_section(data)

                _data_sources_section(
                    data,
                    explorer_state['source'],
                    select_source,
                )

                _data_explorer_section(
                    explorer_state,
                    select_table,
                    apply_search,
                    change_page,
                    change_page_size,
                )

            _data_quality_section()
            _activity_section()

    def select_source(source):
        explorer_state['source'] = source
        explorer_state['table'] = None
        explorer_state['page'] = 1
        explorer_state['search'] = ''
        render_page.refresh()

    def select_table(table):
        explorer_state['table'] = table
        explorer_state['page'] = 1
        explorer_state['search'] = ''
        render_page.refresh()

    def apply_search(search):
        explorer_state['search'] = str(search or '').strip()
        explorer_state['page'] = 1
        render_page.refresh()

    def change_page(page):
        explorer_state['page'] = page
        render_page.refresh()

    def change_page_size(page_size):
        explorer_state['page_size'] = int(page_size)
        explorer_state['page'] = 1
        render_page.refresh()

    render_page()


# ==========================================================
# PAGE HEADER
# ==========================================================

def _page_header(on_refresh):

    with ui.row().classes(
        'w-full items-start justify-between gap-4 flex-wrap'
    ):
        with ui.column().classes('gap-1 min-w-0'):
            ui.label('Data').classes(
                'text-2xl md:text-3xl font-bold text-primary-app'
            )

            ui.label(
                'Your personal data foundation for analysis and AI.'
            ).classes('text-sm text-secondary-app')

        with ui.row().classes('items-center gap-2 flex-wrap'):
            badge(
                'Connected',
                variant='success',
                icon='database',
            )

            ui.button(
                'Refresh',
                icon='refresh',
                on_click=on_refresh,
            ).props('unelevated no-caps').classes('app-button')


# ==========================================================
# DEVELOPMENT DATA NOTICE
# ==========================================================

def _development_notice():

    with ui.element('div').classes('data-development-notice w-full'):
        with ui.element('div').classes('data-development-notice-icon'):
            ui.icon('science').classes('text-xl')

        with ui.column().classes('gap-1 min-w-0'):
            ui.label('Development Dataset').classes(
                'text-sm font-bold text-blue-900'
            )

            ui.label(
                'The current database contains synthetic test records. '
                'These records are for development and testing, '
                'not evidence of real personal behavior or AI performance.'
            ).classes(
                'text-xs text-blue-800 leading-relaxed'
            )

# ==========================================================
# OVERVIEW
# ==========================================================


def _overview_section(data):

    with ui.column().classes('w-full gap-3'):
        section_title(
            'Data Overview',
            'A breakdown of the information stored in the database',
        )

        with ui.element('div').classes(
            'grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 '
            'gap-4 w-full'
        ):
            _overview_card(
                'Total Database Records',
                data['total_records'],
                'Records across all tables',
                'database',
                'blue',
            )

            _overview_card(
                'Personal Data Records',
                data['personal_data_records'],
                'Personal and contextual records',
                'person',
                'green',
            )

            _overview_card(
                'System Records',
                data['system_records'],
                'Application settings',
                'settings',
                'orange',
            )

            _overview_card(
                'AI Records',
                data['ai_records'],
                'Model and prediction records',
                'psychology',
                'purple',
            )

            _overview_card(
                'Expenses',
                data['expenses'],
                'Expense records',
                'payments',
                'pink',
            )

            _overview_card(
                'Income',
                data['income'],
                'Income and earnings records',
                'account_balance',
                'cyan',
            )


def _overview_card(title, value, subtitle, icon, tone):

    with ui.card().classes(
        f'data-metric-card data-tone-{tone} w-full min-w-0'
    ):
        with ui.row().classes(
            'w-full items-start justify-between gap-3'
        ):
            with ui.column().classes('gap-2 min-w-0'):
                ui.label(title).classes('data-metric-label')

                ui.label(f'{value:,}').classes(
                    'data-metric-value'
                )

                ui.label(subtitle).classes(
                    'data-metric-subtitle'
                )

            with ui.element('div').classes('data-metric-icon shrink-0'):
                ui.icon(icon).classes('text-2xl')


# ==========================================================
# DATA SOURCES
# ==========================================================

# ==========================================================
# DATA SOURCES
# ==========================================================

def _data_sources_section(
    data,
    selected_source,
    on_select,
):

    counts = data['table_counts']

    context_tables = DATA_SOURCE_TABLES['context']

    context_count = sum(
        counts.get(table, 0)
        for table in context_tables
    )

    with ui.column().classes('w-full gap-3'):
        section_title(
            'Data Sources',
            'Select a source to explore its underlying tables',
        )

        with ui.element('div').classes(
            'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 '
            'xl:grid-cols-4 gap-4 w-full'
        ):
            _source_card(
                'Expenses',
                'Financial spending records',
                'payments',
                counts.get('expenses', 0),
                'expenses',
                on_select,
                selected_source == 'expenses',
            )

            _source_card(
                'Income',
                'Income and earnings records',
                'account_balance',
                counts.get('income', 0),
                'income',
                on_select,
                selected_source == 'income',
            )

            _source_card(
                'Days',
                'Daily life and activity data',
                'today',
                counts.get('days', 0),
                'days',
                on_select,
                selected_source == 'days',
            )

            _source_card(
                'Events',
                'Important events and context',
                'event',
                counts.get('events', 0),
                'events',
                on_select,
                selected_source == 'events',
            )

            _source_card(
                'Health',
                'Health-related personal data',
                'favorite',
                counts.get('health_records', 0),
                'health',
                on_select,
                selected_source == 'health',
            )

            _source_card(
                'Sleep',
                'Sleep and recovery information',
                'bedtime',
                counts.get('sleep', 0),
                'sleep',
                on_select,
                selected_source == 'sleep',
            )

            _source_card(
                'Budgets',
                'Financial planning information',
                'account_balance_wallet',
                counts.get('budgets', 0),
                'budgets',
                on_select,
                selected_source == 'budgets',
            )

            _source_card(
                'Context',
                'Other context and system records (8 tables)',
                'psychology',
                context_count,
                'context',
                on_select,
                selected_source == 'context',
            )

# ==========================================================
# SOURCE CARD
# ==========================================================


def _source_card(
    title,
    description,
    icon,
    count,
    source_key,
    on_select,
    selected=False,
):

    tones = {
        'Expenses': ('pink', '#db2777', '#fdf2f8'),
        'Income': ('green', '#059669', '#ecfdf5'),
        'Days': ('blue', '#2563eb', '#eff6ff'),
        'Events': ('orange', '#ea580c', '#fff7ed'),
        'Health': ('purple', '#7c3aed', '#f5f3ff'),
        'Sleep': ('cyan', '#0891b2', '#ecfeff'),
        'Budgets': ('blue', '#2563eb', '#eff6ff'),
        'Context': ('purple', '#7c3aed', '#f5f3ff'),
    }

    _, color, background = tones.get(
        title,
        ('blue', '#2563eb', '#eff6ff'),
    )

    card_classes = (
        'data-source-card w-full min-w-0 cursor-pointer '
        'transition-all duration-200 hover:shadow-md'
    )

    if selected:
        card_classes += ' ring-2 ring-blue-500'

    with ui.card().classes(card_classes).on(
        'click',
        lambda: on_select(source_key),
    ):
        with ui.row().classes(
            'w-full items-center gap-3'
        ):
            with ui.element('div').classes(
                'data-source-icon shrink-0'
            ).style(
                f'background: {background}; color: {color};'
            ):
                ui.icon(icon).classes('text-xl')

            with ui.column().classes('gap-0 min-w-0 flex-1'):
                ui.label(title).classes(
                    'text-sm font-bold text-gray-800'
                )

                ui.label(description).classes(
                    'text-xs text-gray-500'
                )

        with ui.row().classes(
            'w-full items-center justify-between mt-4'
        ):
            ui.label('Stored Records').classes(
                'text-xs text-gray-500'
            )

            ui.label(f'{count:,}').classes(
                'data-source-count'
            )

        with ui.row().classes(
            'w-full justify-end items-center mt-1'
        ):
            ui.label('Explore data').classes(
                'text-xs font-semibold'
            ).style(f'color: {color}')

            ui.icon('arrow_forward').classes(
                'text-sm'
            ).style(f'color: {color}')

# ==========================================================
# DATA QUALITY
# ==========================================================

def _data_quality_section():

    with ui.column().classes('w-full gap-3'):
        section_title(
            'Data Quality',
            'Data validation and readiness indicators',
        )

        with ui.card().classes(
            'app-card w-full min-w-0 p-4'
        ):
            with ui.row().classes(
                'w-full items-center gap-2 mb-4'
            ):
                ui.icon('verified_user').classes(
                    'text-xl text-indigo-600'
                )

                ui.label('Quality Assessment').classes(
                    'text-base font-bold text-gray-800'
                )

            with ui.element('div').classes(
                'grid grid-cols-1 sm:grid-cols-2 '
                'lg:grid-cols-4 gap-3 w-full'
            ):
                _quality_card(
                    'Data Status',
                    'Test dataset',
                    'science',
                    'blue',
                )

                _quality_card(
                    'Completeness',
                    'Not measured',
                    'pie_chart',
                    'orange',
                )

                _quality_card(
                    'Consistency',
                    'Not measured',
                    'fact_check',
                    'purple',
                )

                _quality_card(
                    'AI Readiness',
                    'Not assessed',
                    'psychology',
                    'green',
                )


def _quality_card(title, value, icon, tone):

    colors = {
        'blue': ('#2563eb', '#eff6ff'),
        'orange': ('#ea580c', '#fff7ed'),
        'purple': ('#7c3aed', '#f5f3ff'),
        'green': ('#059669', '#ecfdf5'),
    }

    color, background = colors[tone]

    with ui.element('div').classes('data-quality-card'):
        with ui.row().classes('items-center gap-2'):
            with ui.element('div').style(
                f'color: {color}; background: {background}; '
                'width: 34px; height: 34px; border-radius: 10px; '
                'display: flex; align-items: center; '
                'justify-content: center;'
            ):
                ui.icon(icon)

            with ui.column().classes('gap-0 min-w-0'):
                ui.label(title).classes(
                    'data-quality-label'
                )

                ui.label(value).classes(
                    'data-quality-value'
                )

# ==========================================================
# QUALITY ITEM
# ==========================================================

def _quality_item(label, value, variant='neutral'):

    with ui.column().classes('gap-1 min-w-0'):
        ui.label(label).classes(
            'text-xs text-secondary-app'
        )

        badge(
            value,
            variant=variant,
        )


# ==========================================================
# ACTIVITY
# ==========================================================

def _activity_section():

    with ui.column().classes('w-full gap-3'):
        section_title(
            'Data Activity',
            'Recent changes and incoming information',
        )

        with app_card(
            title='Recent Data',
            subtitle='Latest records added to the system',
            icon='history',
        ):
            empty_chart(
                title='No data available',
                message=(
                    'Records will appear here automatically '
                    'when real data is added to the database.'
                ),
                icon='database',
                height='260px',
            )

# ==========================================================
# DATA EXPLORER — TABLE SELECTION AND RECORDS
# ==========================================================

def _data_explorer_section(
    state,
    on_select_table,
    on_search,
    on_page_change,
    on_page_size_change,
):

    source = state['source']

    if not source:
        return

    tables = DATA_SOURCE_TABLES.get(source, ())

    with ui.column().classes('w-full gap-3'):
        section_title(
            'Data Explorer',
            'Explore database tables and inspect stored records',
        )

        with app_card(
            title='Available Tables',
            subtitle=f'{len(tables)} table(s) in this data source',
            icon='table_chart',
        ):
            with ui.row().classes('w-full gap-2 flex-wrap'):
                for table in tables:
                    selected = state['table'] == table

                    button = ui.button(
                        table.replace('_', ' ').title(),
                        icon='table_view',
                        on_click=lambda name=table: on_select_table(name),
                    ).props('no-caps')

                    if selected:
                        button.props('unelevated color=primary')
                    else:
                        button.props('outline color=primary')

        if not state['table']:
            return

        # --------------------------------------------------
        # LOAD SELECTED TABLE
        # --------------------------------------------------

        try:
            result = load_table_explorer_data(
                table_name=state['table'],
                page=state['page'],
                page_size=state['page_size'],
                search=state['search'],
            )

        except Exception as exc:
            with app_card(
                title='Unable to load table',
                subtitle=f"Table: {state['table']}",
                icon='error',
            ):
                ui.label(str(exc)).classes(
                    'text-sm text-secondary-app'
                )

            return

        state['page'] = result['page']

        # --------------------------------------------------
        # TABLE HEADER
        # --------------------------------------------------

        with app_card(
            title=state['table'].replace('_', ' ').title(),
            subtitle='Database records and table structure',
            icon='database',
        ):

            with ui.row().classes(
                'w-full items-center justify-between gap-3 flex-wrap'
            ):
                with ui.column().classes('gap-0'):
                    ui.label('Total Records').classes(
                        'text-xs text-secondary-app'
                    )

                    ui.label(
                        f"{result['total']:,}"
                    ).classes(
                        'text-2xl font-bold text-primary-app'
                    )

                badge(
                    f"{len(result['columns'])} Columns",
                    variant='info',
                    icon='view_column',
                )

            # ----------------------------------------------
            # SEARCH AND PAGE SIZE
            # ----------------------------------------------

            with ui.row().classes(
                'w-full items-end gap-2 flex-wrap'
            ):
                search_input = ui.input(
                    label='Search records',
                    value=state['search'],
                    placeholder='Enter a search term...',
                ).classes('flex-1 min-w-48')

                ui.button(
                    'Search',
                    icon='search',
                    on_click=lambda: on_search(
                        search_input.value
                    ),
                ).props('unelevated no-caps')

                ui.button(
                    'Clear',
                    icon='clear',
                    on_click=lambda: on_search(''),
                ).props('outline no-caps')

                ui.select(
                    [25, 50, 100],
                    value=state['page_size'],
                    label='Rows per page',
                    on_change=lambda event: on_page_size_change(
                        event.value
                    ),
                ).classes('w-36')

            # ----------------------------------------------
            # TABLE STRUCTURE
            # ----------------------------------------------

            ui.label('Table Structure').classes(
                'text-sm font-bold text-primary-app mt-3'
            )

            schema_rows = [
                {
                    'name': column['name'],
                    'type': column['type'],
                    'key': column['key'] or '—',
                    'nullable': (
                        'Yes'
                        if column['nullable']
                        else 'No'
                    ),
                }
                for column in result['columns']
            ]

            schema_columns = [
                {
                    'name': 'name',
                    'label': 'Column',
                    'field': 'name',
                    'align': 'left',
                },
                {
                    'name': 'type',
                    'label': 'Data Type',
                    'field': 'type',
                    'align': 'left',
                },
                {
                    'name': 'key',
                    'label': 'Key',
                    'field': 'key',
                    'align': 'left',
                },
                {
                    'name': 'nullable',
                    'label': 'Nullable',
                    'field': 'nullable',
                    'align': 'left',
                },
            ]

            ui.table(
                columns=schema_columns,
                rows=schema_rows,
                row_key='name',
            ).classes('w-full')

            # ----------------------------------------------
            # RECORDS
            # ----------------------------------------------

            ui.label('Stored Records').classes(
                'text-sm font-bold text-primary-app mt-4'
            )

            if not result['records']:
                with ui.column().classes(
                    'w-full items-center py-8 gap-2'
                ):
                    ui.icon(
                        'search_off'
                    ).classes(
                        'text-4xl text-gray-400'
                    )

                    ui.label(
                        'No records found'
                    ).classes(
                        'text-sm font-semibold text-secondary-app'
                    )

                    ui.label(
                        'Try another search term or clear the search.'
                    ).classes(
                        'text-xs text-secondary-app'
                    )

            else:
                table_columns = [
                    {
                        'name': column['name'],
                        'label': column['name'].replace('_', ' '),
                        'field': column['name'],
                        'align': 'left',
                    }
                    for column in result['columns']
                ]

                table_rows = []

                for index, record in enumerate(
                    result['records']
                ):
                    row = {
                        '_row_key': (
                            f"{result['page']}-{index}"
                        )
                    }

                    for column in result['columns']:
                        name = column['name']
                        value = record.get(name)

                        if value is None:
                            display_value = '—'

                        elif isinstance(value, bytes):
                            display_value = value.decode(
                                'utf-8',
                                errors='replace',
                            )

                        elif hasattr(value, 'isoformat'):
                            display_value = value.isoformat()

                        else:
                            display_value = str(value)

                        if len(display_value) > 120:
                            display_value = (
                                display_value[:120] + '…'
                            )

                        row[name] = display_value

                    table_rows.append(row)

                with ui.element('div').classes(
                    'w-full overflow-x-auto'
                ):
                    ui.table(
                        columns=table_columns,
                        rows=table_rows,
                        row_key='_row_key',
                    ).classes('w-full')

            # ----------------------------------------------
            # PAGINATION
            # ----------------------------------------------

            with ui.row().classes(
                'w-full items-center justify-between gap-3 flex-wrap mt-4'
            ):
                ui.label(
                    f"Page {result['page']} of "
                    f"{result['total_pages']}"
                ).classes(
                    'text-sm text-secondary-app'
                )

                with ui.row().classes('items-center gap-2'):
                    previous_button = ui.button(
                        'Previous',
                        icon='chevron_left',
                        on_click=lambda: on_page_change(
                            result['page'] - 1
                        ),
                    ).props('outline no-caps')

                    if result['page'] <= 1:
                        previous_button.disable()

                    next_button = ui.button(
                        'Next',
                        icon='chevron_right',
                        on_click=lambda: on_page_change(
                            result['page'] + 1
                        ),
                    ).props('outline no-caps')

                    if result['page'] >= result['total_pages']:
                        next_button.disable()
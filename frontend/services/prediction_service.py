import math
from datetime import date, datetime, timedelta
from ml.targets.registry import get_target_task

from database.queries import (
    save_forecast_prediction,
    get_all_prediction_feedback,
    update_prediction_feedback_actual,
    get_evaluated_forecast_feedback,
)
from ml.preparation.preparation import get_prepared_dataset

from ml.prediction.monitoring import (
    calculate_relative_error,
    classify_reliability,
)

from ml.features.build import build_feature_row

from ml.models.registry import (
    REGISTRY_VALID,
    REGISTRY_NOT_FOUND,
    REGISTRY_INVALID,
    get_active_model_version,
    load_active_model,
    load_registered_model,
    list_model_versions,
)


# ==========================================================
# PREDICTION STATUS
# ==========================================================

PREDICTION_VALID = 'valid'
PREDICTION_INVALID = 'invalid'
PREDICTION_MODEL_NOT_FOUND = 'model_not_found'


# ==========================================================
# DEFAULT TARGET
# ==========================================================

DEFAULT_TARGET_NAME = (
    'Target_Expense_Total_1D'
)


# ==========================================================
# BASIC VALIDATION
# ==========================================================

def _validate_target_name(
    target_name,
):
    """
    Validate target name.
    """

    if not isinstance(
        target_name,
        str,
    ):

        raise ValueError(
            'target_name must be a string.'
        )

    target_name = target_name.strip()

    if not target_name:

        raise ValueError(
            'target_name cannot be empty.'
        )

    return target_name


def _validate_features(
    features,
):
    """
    Validate the feature container.

    Features must be supplied as a dictionary:

        {
            'feature_a': 10.0,
            'feature_b': 5.0,
        }
    """

    if features is None:

        raise ValueError(
            'features are required.'
        )

    if not isinstance(
        features,
        dict,
    ):

        raise ValueError(
            'features must be a dictionary.'
        )

    if not features:

        raise ValueError(
            'features cannot be empty.'
        )

    return features



def _validate_numeric_feature(
    value,
    feature_name,
    allow_nan=False,
):
    """
    Validate one numeric feature.

    NaN is accepted only when the registered model
    contains an imputer.

    Infinity is always rejected.
    """

    if isinstance(value, bool):
        raise ValueError(
            f'Feature "{feature_name}" must be numeric.'
        )

    try:
        numeric_value = float(value)

    except (TypeError, ValueError) as exc:
        raise ValueError(
            f'Feature "{feature_name}" must be numeric.'
        ) from exc

    if math.isnan(numeric_value):
        if allow_nan:
            return numeric_value

        raise ValueError(
            f'Feature "{feature_name}" must be finite.'
        )

    if not math.isfinite(numeric_value):
        raise ValueError(
            f'Feature "{feature_name}" must be finite.'
        )

    return numeric_value


def evaluate_pending_forecasts():
    """
    Evaluate pending forecasts only when their target dates
    have valid tracked-day records.
    """

    target_columns = {
        'Target_Expense_Total_1D': 'Expense_Total',
        'Target_Income_Total_1D': 'Income_Total',
    }

    prepared_data = get_prepared_dataset()

    actuals_by_date = {}

    for row in prepared_data:

        raw_date = row.get('Date')

        if isinstance(raw_date, datetime):
            row_date = raw_date.date()

        elif isinstance(raw_date, date):
            row_date = raw_date

        else:
            continue

        has_day_record = row.get('Has_Day_Record')

        if has_day_record not in (True, 1):
            continue

        actuals_by_date[row_date] = row

    feedback_records = get_all_prediction_feedback()

    evaluated_count = 0

    for record in feedback_records:

        if record.get('Actual_Value') is not None:
            continue

        target_name = record.get('Target_Name')

        actual_column = target_columns.get(
            target_name
        )

        if actual_column is None:
            continue

        raw_prediction_date = record.get(
            'Prediction_Date'
        )

        if isinstance(raw_prediction_date, datetime):
            prediction_date = raw_prediction_date.date()

        elif isinstance(raw_prediction_date, date):
            prediction_date = raw_prediction_date

        else:
            continue

        if prediction_date > date.today():
            continue

        actual_row = actuals_by_date.get(
            prediction_date
        )

        if actual_row is None:
            continue

        actual_value = actual_row.get(
            actual_column
        )

        if actual_value is None:
            continue

        updated = update_prediction_feedback_actual(
            feedback_id=record['Feedback_ID'],
            actual_value=actual_value,
        )

        if updated:
            evaluated_count += 1

    return {
        'status': 'completed',
        'evaluated_count': evaluated_count,
    }

# ==========================================================
# FEATURE SCHEMA VALIDATION
# ==========================================================

def validate_feature_schema(
    features,
    feature_names,
):
    """
    Validate that the supplied features exactly match
    the feature schema stored with the active registered model.

    This is intentionally strict.

    Missing features are rejected.

    Unexpected features are rejected.

    Feature order is determined exclusively by
    feature_names from the registered model.
    """

    features = _validate_features(
        features
    )

    if feature_names is None:

        raise ValueError(
            'feature_names are required.'
        )

    if not isinstance(
        feature_names,
        list,
    ):

        raise ValueError(
            'feature_names must be a list.'
        )

    if not feature_names:

        raise ValueError(
            'feature_names cannot be empty.'
        )

    normalized_feature_names = []

    for index, name in enumerate(
        feature_names
    ):

        if not isinstance(
            name,
            str,
        ):

            raise ValueError(
                'Feature name must be a string. '
                f'Index: {index}'
            )

        name = name.strip()

        if not name:

            raise ValueError(
                'Feature name cannot be empty. '
                f'Index: {index}'
            )

        normalized_feature_names.append(
            name
        )

    # ------------------------------------------------------
    # Duplicate feature names are not allowed.
    # ------------------------------------------------------

    if len(
        normalized_feature_names
    ) != len(
        set(normalized_feature_names)
    ):

        duplicates = sorted({
            name
            for name in normalized_feature_names
            if normalized_feature_names.count(name) > 1
        })

        raise ValueError(
            'Duplicate feature names are not allowed: '
            f'{duplicates}'
        )

    expected = set(
        normalized_feature_names
    )

    provided = set(
        features.keys()
    )

    missing = sorted(
        expected - provided
    )

    unexpected = sorted(
        provided - expected
    )

    if missing:

        raise ValueError(
            'Missing required features: '
            f'{missing}'
        )

    if unexpected:

        raise ValueError(
            'Unexpected features supplied: '
            f'{unexpected}'
        )

    return True


# ==========================================================
# BUILD FEATURE VECTOR
# ==========================================================


def build_feature_vector(
    features,
    feature_names,
    allow_nan=False,
):
    """
    Build the exact feature vector expected by the model.

    NaN is allowed only when the model has an imputer.
    """

    validate_feature_schema(
        features,
        feature_names,
    )

    vector = []

    for feature_name in feature_names:

        value = _validate_numeric_feature(
            features[feature_name],
            feature_name,
            allow_nan=allow_nan,
        )

        vector.append(value)

    return [vector]


# ==========================================================
# LOAD ACTIVE REGISTERED MODEL
# ==========================================================

def generate_expense_forecast(
    days=30,
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
):
    """
    Generate a multi-day expense forecast.

    Future feature rows are constructed from the prepared
    dataset and historical rows.

    No training is performed.
    """

    if not isinstance(days, int) or days <= 0:
        raise ValueError(
            'days must be a positive integer.'
        )

    model_info = load_active_registered_model(
        target_name=target_name,
        registry_dir=registry_dir,
    )

    if model_info['status'] != PREDICTION_VALID:

        return {
            'status':
                model_info['status'],

            'forecast':
                [],

            'error':
                model_info.get(
                    'error'
                ),

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    metadata = model_info.get(
        'metadata'
    )

    if not isinstance(
        metadata,
        dict,
    ):

        return {
            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Registered model metadata is invalid.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    feature_names = metadata.get(
        'feature_names'
    )

    if not isinstance(
        feature_names,
        list,
    ) or not feature_names:

        return {
            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Registered model feature_names are invalid.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    # ------------------------------------------------------
    # Load prepared historical / known-future data
    # ------------------------------------------------------

    prepared_dataset = get_prepared_dataset()

    if not isinstance(
        prepared_dataset,
        list,
    ) or not prepared_dataset:

        return {
            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Prepared dataset is empty.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    # ------------------------------------------------------
    # Sort by date
    # ------------------------------------------------------

    prepared_dataset = sorted(
        prepared_dataset,
        key=lambda row: row['Date'],
    )

    # ------------------------------------------------------
    # Historical rows available before the first forecast day
    # ------------------------------------------------------

    historical_rows = list(
        prepared_dataset
    )

    last_known_date = historical_rows[-1][
        'Date'
    ]

    start_date = (
        last_known_date + timedelta(days=1)
    )

    forecast = []

    # ------------------------------------------------------
    # Generate future predictions sequentially.
    #
    # Each future day becomes available to the history
    # for the next prediction.
    #
    # IMPORTANT:
    # The predicted Expense_Total is NOT inserted into
    # the target row as an actual outcome.
    # ------------------------------------------------------

    for offset in range(days):

        forecast_date = (
            start_date
            + timedelta(days=offset)
        )

        # --------------------------------------------------
        # Build a future target row.
        #
        # Start with a neutral row containing the fields
        # expected by the feature-building pipeline.
        # --------------------------------------------------

        target_row = {
            key: None
            for key in historical_rows[-1].keys()
        }

        target_row['Date'] = forecast_date

        # --------------------------------------------------
        # Future actual outcomes are unknown.
        #
        # Numeric actual fields are initialized to zero
        # only because this row is a structural future row;
        # these values must NOT become prediction features.
        # --------------------------------------------------

        for key in (
            'Expense_Total',
            'Expense_Count',
            'Income_Total',
            'Income_Count',
            'Event_Count',
            'Health_Record_Count',
            'Max_Health_Severity',
            'Avg_Energy_Level',
            'Activity_Count',
            'Activity_Duration_Minutes',
            'Activity_Cost',
            'Sleep_Record_Count',
            'Sleep_Duration_Minutes',
            'Avg_Sleep_Quality',
            'Total_Awakenings',
        ):

            if key in target_row:

                target_row[key] = 0.0

        # --------------------------------------------------
        # Known future information can be inherited from
        # the prepared dataset only when the exact future
        # date exists there.
        #
        # Otherwise keep unknown fields as None.
        # --------------------------------------------------

        prepared_by_date = {
            row['Date']: row
            for row in prepared_dataset
        }

        known_future_row = prepared_by_date.get(
            forecast_date
        )

        if known_future_row is not None:

            for key in (
                'Day_Type',
                'Work_Status',
                'Health_Impact',
                'Travel',
                'Special_Event',
                'Stress_Level',
                'Notes',
                'Sleep_Hours',
                'Social_Activity',
                'Location',
                'Plan_Count',
                'Plan_Expected_Cost',
                'Plan_Duration_Days',
                'High_Importance_Plan_Count',
                'Active_Plan_Count',
                'Active_Plan_Expected_Cost',
                'Active_High_Importance_Plan_Count',
                'Recurring_Count',
                'Recurring_Amount',
                'Recurring_Expense_Amount',
                'Recurring_Income_Amount',
                'Fixed_Recurring_Amount',
            ):

                if key in known_future_row:

                    target_row[key] = (
                        known_future_row[key]
                    )

        # --------------------------------------------------
        # Build features using ONLY:
        #
        #   target_row
        #   previous historical rows
        #
        # build_feature_row() itself guarantees that target
        # day actual outcomes are not used as historical
        # features.
        # --------------------------------------------------

        features = build_feature_row(
            target_row=target_row,
            previous_rows=historical_rows,
        )

        # --------------------------------------------------
        # Keep only the model's registered feature schema.
        #
        # Date and any auxiliary fields generated by the
        # feature builder are excluded unless registered.
        # --------------------------------------------------

        model_features = {}

        for feature_name in feature_names:

            if feature_name not in features:

                return {
                    'status':
                        PREDICTION_INVALID,

                    'forecast':
                        forecast,

                    'error':
                        (
                            'Feature generated by '
                            f'build_feature_row is missing: '
                            f'{feature_name}'
                        ),

                    'target_name':
                        target_name,

                    'version':
                        model_info.get(
                            'version'
                        ),
                }

            model_features[
                feature_name
            ] = features[
                feature_name
            ]

        # --------------------------------------------------
        # Predict
        # --------------------------------------------------

        result = predict_from_registered_model(
            features=model_features,
            target_name=target_name,
            registry_dir=registry_dir,
        )

        if result['status'] != PREDICTION_VALID:

            return {
                'status':
                    PREDICTION_INVALID,

                'forecast':
                    forecast,

                'error':
                    result.get(
                        'error'
                    ),

                'target_name':
                    target_name,

                'version':
                    model_info.get(
                        'version'
                    ),
            }

        prediction = result[
            'prediction'
        ]

        forecast.append({

            'Date':
                forecast_date + timedelta(days=1),

            'Forecast_Origin_Date':
                today,

            value_key:
                prediction,
        })
        
        # --------------------------------------------------
        # IMPORTANT:
        #
        # The prediction is NOT added to target_row as
        # Expense_Total.
        #
        # This prevents predicted values from becoming
        # fake historical observations.
        #
        # The target row itself is therefore NOT appended
        # to historical_rows.
        # --------------------------------------------------

    return {
        'status':
            PREDICTION_VALID,

        'forecast':
            forecast,

        'target_name':
            target_name,

        'version':
            model_info.get(
                'version'
            ),
    }


# ==========================================================
# EXPLICIT ACTIVE MODEL API
# ==========================================================

def load_latest_registered_model(
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
):
    """
    Load the active registered model for a target.

    The historical function name is preserved for
    backward compatibility.

    Prediction always uses the ACTIVE registered model.
    """

    target_name = _validate_target_name(
        target_name
    )

    version = get_active_model_version(
        target_name,
        registry_dir,
    )

    if version is None:
        return {
            'status': PREDICTION_MODEL_NOT_FOUND,
            'target_name': target_name,
            'version': None,
            'model': None,
            'metadata': None,
            'model_path': None,
            'metadata_path': None,
        }

    result = load_active_model(
        target_name,
        registry_dir,
    )

    if result['status'] == REGISTRY_VALID:
        return {
            'status': PREDICTION_VALID,
            'target_name': target_name,
            'version': result.get(
                'version',
                version,
            ),
            'model': result['model'],
            'metadata': result['metadata'],
            'model_path': result['model_path'],
            'metadata_path': result['metadata_path'],
        }

    if result['status'] == REGISTRY_NOT_FOUND:
        return {
            'status': PREDICTION_MODEL_NOT_FOUND,
            'target_name': target_name,
            'version': result.get(
                'version',
                version,
            ),
            'model': None,
            'metadata': result.get('metadata'),
            'model_path': result.get('model_path'),
            'metadata_path': result.get(
                'metadata_path'
            ),
        }

    return {
        'status': PREDICTION_INVALID,
        'target_name': target_name,
        'version': result.get(
            'version',
            version,
        ),
        'model': None,
        'metadata': result.get('metadata'),
        'model_path': result.get('model_path'),
        'metadata_path': result.get(
            'metadata_path'
        ),
        'error': result.get('error'),
    }


def load_active_registered_model(
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
):
    """
    Explicit public API for loading the active registered model.

    This is the preferred name for new callers.

    The older load_latest_registered_model() name is preserved
    for backward compatibility and now also loads ACTIVE.
    """

    return load_latest_registered_model(
        target_name=target_name,
        registry_dir=registry_dir,
    )


# ==========================================================
# REGISTERED MODEL PREDICTION
# ==========================================================

def predict_from_registered_model(
    features,
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
    model_version=None,
):
    """
    Generate a prediction using the active registered model.

    Pipeline:

        Load active registered model
              ↓
        Load metadata
              ↓
        Validate feature schema
              ↓
        Build feature vector
              ↓
        Predict

    No training is performed.
    """

    target_name = _validate_target_name(
        target_name
    )

    features = _validate_features(
        features
    )

    if model_version is None:
        model_info = load_active_registered_model(
            target_name=target_name,
            registry_dir=registry_dir,
        )
    else:
        model_version = str(model_version).strip()
        if model_version not in list_model_versions(target_name, registry_dir):
            return {
                'status': PREDICTION_MODEL_NOT_FOUND,
                'target_name': target_name,
                'version': model_version,
                'prediction': None,
                'error': 'Requested model version is not registered.',
            }
        loaded = load_registered_model(target_name, model_version, registry_dir)
        model_info = {
            'status': PREDICTION_VALID if loaded.get('status') == REGISTRY_VALID else PREDICTION_INVALID,
            'target_name': target_name,
            'version': model_version,
            'model': loaded.get('model'),
            'metadata': loaded.get('metadata'),
            'model_path': loaded.get('model_path'),
            'metadata_path': loaded.get('metadata_path'),
            'error': loaded.get('error'),
        }

    if model_info[
        'status'
    ] != PREDICTION_VALID:

        return {

            'status':
                model_info[
                    'status'
                ],

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),

            'prediction':
                None,

            'metadata':
                model_info.get(
                    'metadata'
                ),

            'model_path':
                model_info.get(
                    'model_path'
                ),

            'metadata_path':
                model_info.get(
                    'metadata_path'
                ),

            'error':
                model_info.get(
                    'error'
                ),
        }

    model = model_info[
        'model'
    ]

    metadata = model_info[
        'metadata'
    ]

    # ------------------------------------------------------
    # Validate registered model metadata.
    # ------------------------------------------------------

    if not isinstance(
        metadata,
        dict,
    ):

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                'Registered model metadata is invalid.',
        }

    metadata_target_name = metadata.get(
        'target_name'
    )

    if metadata_target_name != target_name:

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                'Registered model target_name does not '
                'match the requested target_name.',
        }

    if model is None:

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                'Registered model is missing.',
        }

    if not hasattr(
        model,
        'predict',
    ):

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                'Registered model does not provide '
                'a predict() method.',
        }

    feature_names = metadata.get(
        'feature_names'
    )

    try:

        named_steps = getattr(
            model,
            'named_steps',
            {},
        )

        imputer = (
            named_steps.get('imputer')
            if isinstance(named_steps, dict)
            else None
        )

        model_supports_nan = (
            imputer is not None
            and callable(
                getattr(imputer, 'transform', None)
            )
        )

        X = build_feature_vector(
            features,
            feature_names,
            allow_nan=model_supports_nan,
        )

    except ValueError as exc:

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                str(exc),
        }

    try:

        raw_prediction = model.predict(
            X
        )

    except Exception as exc:

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                f'Model prediction failed: {exc}',
        }

    if raw_prediction is None:

        return {

            'status':
                PREDICTION_INVALID,

            'target_name':
                target_name,

            'version':
                model_info[
                    'version'
                ],

            'prediction':
                None,

            'metadata':
                metadata,

            'model_path':
                model_info[
                    'model_path'
                ],

            'metadata_path':
                model_info[
                    'metadata_path'
                ],

            'error':
                'Model returned no prediction.',
        }

    try:

        if hasattr(raw_prediction, 'tolist'):
            raw_prediction = raw_prediction.tolist()

        if isinstance(raw_prediction, (list, tuple)):

            if len(raw_prediction) != 1:
                raise ValueError(
                    'Expected exactly one prediction.'
                )

            prediction = raw_prediction[0]

        else:
            prediction = raw_prediction

        if hasattr(prediction, 'item'):
            prediction = prediction.item()

        if isinstance(prediction, bool):
            pass

        elif isinstance(prediction, (int, float)):
            prediction = float(prediction)

            if not math.isfinite(prediction):
                raise ValueError(
                    'Model returned a non-finite prediction.'
                )

        elif isinstance(prediction, str):
            prediction = prediction.strip()

            if not prediction:
                raise ValueError(
                    'Model returned an empty categorical prediction.'
                )

        else:
            raise ValueError(
                'Model returned an unsupported prediction type.'
            )

    except (TypeError, ValueError) as exc:

        return {
            'status': PREDICTION_INVALID,
            'target_name': target_name,
            'version': model_info['version'],
            'prediction': None,
            'metadata': metadata,
            'model_path': model_info['model_path'],
            'metadata_path': model_info['metadata_path'],
            'error': f'Invalid model prediction: {exc}',
        }




    return {

        'status':
            PREDICTION_VALID,

        'target_name':
            target_name,

        'version':
            model_info[
                'version'
            ],

        'prediction':
            prediction,

        'feature_count':
            len(
                feature_names
            ),

        'feature_names':
            list(
                feature_names
            ),

        'metadata':
            metadata,

        'model_path':
            model_info[
                'model_path'
            ],

        'metadata_path':
            model_info[
                'metadata_path'
            ],
    }


# ==========================================================
# BACKWARD-COMPATIBLE PUBLIC API
# ==========================================================

def predict(
    features,
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
):
    """
    Public prediction API.

    Uses the active registered model.

    No training is performed.
    """

    return predict_from_registered_model(
        features=features,
        target_name=target_name,
        registry_dir=registry_dir,
    )


# ==========================================================
# SIMPLE MANUAL TEST
# ==========================================================

if __name__ == '__main__':

    print()
    print(
        '=================================================='
    )

    print(
        '       ACTIVE REGISTERED MODEL PREDICTION TEST'
    )

    print(
        '=================================================='
    )

    target_name = (
        DEFAULT_TARGET_NAME
    )

    print()
    print(
        'Target:',
        target_name,
    )

    model_info = (
        load_active_registered_model(
            target_name
        )
    )

    print(
        'Registry status:',
        model_info[
            'status'
        ]
    )

    print(
        'Active model version:',
        model_info[
            'version'
        ]
    )

    if model_info[
        'status'
    ] != PREDICTION_VALID:

        print()
        print(
            'Prediction test cannot continue.'
        )

        print(
            'Reason:',
            model_info.get(
                'error'
            ),
        )

        raise SystemExit(1)

    metadata = model_info[
        'metadata'
    ]

    feature_names = metadata[
        'feature_names'
    ]

    # ------------------------------------------------------
    # Build deterministic test features
    # ------------------------------------------------------

    features = {
        feature_name: 0.0
        for feature_name
        in feature_names
    }

    result = predict_from_registered_model(
        features=features,
        target_name=target_name,
    )

    print()
    print(
        'Prediction status:',
        result[
            'status'
        ]
    )

    print(
        'Target:',
        result[
            'target_name'
        ]
    )

    print(
        'Model version:',
        result[
            'version'
        ]
    )

    print(
        'Feature count:',
        result[
            'feature_count'
        ]
    )

    print(
        'Prediction:',
        result[
            'prediction'
        ]
    )

    if result[
        'status'
    ] != PREDICTION_VALID:

        print()
        print(
            'Error:',
            result.get(
                'error'
            ),
        )

        raise SystemExit(1)

    print()
    print(
        '=================================================='
    )

    print(
        '   ACTIVE REGISTERED MODEL PREDICTION TEST PASSED'
    )

    print(
        '=================================================='
    )


# ==========================================================
# BACKWARD-COMPATIBLE FEATURE VALUE VALIDATOR
# ==========================================================

def _validate_feature_value(
    value,
    feature_name,
):
    """
    Backward-compatible alias for the feature-value validator.
    """

    return _validate_numeric_feature(
        value,
        feature_name,
    )


# ==========================================================
# EXPENSE FORECAST
# ==========================================================

def generate_expense_forecast(
    days=30,
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
    value_key='Predicted_Expense',
    model_version=None,
):


    if not isinstance(
        days,
        int,
    ) or days <= 0:

        raise ValueError(
            'days must be a positive integer.'
        )

    task_type = get_target_task(target_name)

    # ------------------------------------------------------
    # Load active registered model.
    # ------------------------------------------------------

    if model_version is None:
        model_info = load_active_registered_model(
            target_name=target_name,
            registry_dir=registry_dir,
        )
    else:
        model_version = str(model_version).strip()
        if model_version not in list_model_versions(target_name, registry_dir):
            return {
                'status': PREDICTION_MODEL_NOT_FOUND,
                'target_name': target_name,
                'version': model_version,
                'prediction': None,
                'error': 'Requested model version is not registered.',
            }
        loaded = load_registered_model(target_name, model_version, registry_dir)
        model_info = {
            'status': PREDICTION_VALID if loaded.get('status') == REGISTRY_VALID else PREDICTION_INVALID,
            'target_name': target_name,
            'version': model_version,
            'model': loaded.get('model'),
            'metadata': loaded.get('metadata'),
            'model_path': loaded.get('model_path'),
            'metadata_path': loaded.get('metadata_path'),
            'error': loaded.get('error'),
        }

    if model_info[
        'status'
    ] != PREDICTION_VALID:

        return {

            'status':
                model_info[
                    'status'
                ],

            'forecast':
                [],

            'error':
                model_info.get(
                    'error'
                ),

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    metadata = model_info.get(
        'metadata'
    )

    if not isinstance(
        metadata,
        dict,
    ):

        return {

            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Registered model metadata is invalid.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    feature_names = metadata.get(
        'feature_names'
    )

    if not isinstance(
        feature_names,
        list,
    ) or not feature_names:

        return {

            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Registered model feature_names are invalid.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    prepared_data = get_prepared_dataset()

    if prepared_data is None:

        return {

            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Prepared dataset is unavailable.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }

    if not isinstance(
        prepared_data,
        list,
    ):

        return {

            'status':
                PREDICTION_INVALID,

            'forecast':
                [],

            'error':
                'Prepared dataset must be a list.',

            'target_name':
                target_name,

            'version':
                model_info.get(
                    'version'
                ),
        }
    prepared_data = sorted(
        prepared_data,
        key=lambda row: row.get(
            'Date'
        )
        if isinstance(
            row,
            dict,
        )
        else date.min,
    )


    rows_by_date = {}

    for row in prepared_data:

        if not isinstance(
            row,
            dict,
        ):

            continue

        row_date = row.get(
            'Date'
        )

        if row_date is None:

            continue

        rows_by_date[
            row_date
        ] = row

    today = date.today()

    historical_rows = [
        row
        for row in prepared_data
        if isinstance(
            row,
            dict,
        )
        and row.get(
            'Date'
        ) is not None
        and row.get(
            'Date'
        ) < today
    ]

    historical_rows = sorted(
        historical_rows,
        key=lambda row: row[
            'Date'
        ],
    )

    forecast = []

    minimum_reliability_sample_count = 10

    for offset in range(
        days
    ):

        forecast_date = today + timedelta(days=offset + 1)

        target_row = rows_by_date.get(forecast_date)

        if target_row is None:
            target_row = {
                'Date': forecast_date,
            }
        else:
            # Do not mutate the preparation dataset.
            target_row = dict(target_row)
            target_row['Date'] = forecast_date

        features = build_feature_row(
            target_row=target_row,
            previous_rows=historical_rows,
        )


        features.pop(
            'Date',
            None,
        )


        result = predict_from_registered_model(
            features=features,
            target_name=target_name,
            registry_dir=registry_dir,
            model_version=model_info.get('version'),
        )

        if result[
            'status'
        ] != PREDICTION_VALID:

            return {

                'status':
                    PREDICTION_INVALID,

                'forecast':
                    forecast,

                'error':
                    result.get(
                        'error'
                    ),

                'target_name':
                    target_name,

                'version':
                    model_info.get(
                        'version'
                    ),
            }

        prediction = result['prediction']

        if task_type == 'regression':
            prediction = float(prediction)

            # Financial totals and day counts cannot be negative.
            # Balance is intentionally allowed to be negative.
            if target_name.startswith((
                'Target_Expense_Total_',
                'Target_Income_Total_',
                'Target_Expense_Days_',
                'Target_Income_Days_',
            )):
                prediction = max(0.0, prediction)

        # --------------------------------------------------
        # HISTORICAL RELIABILITY FOR THIS FORECAST HORIZON
        # --------------------------------------------------

        reliability_sample_count = 0
        reliability_level = 'unknown'
        relative_error_percent = None
        reliability_available = False

        # Regression reliability is evaluated using actual numeric feedback.
        # Classification and categorical reliability require label-based
        # evaluation, which will be implemented separately.

        if task_type == 'regression':

            reliability_records = get_evaluated_forecast_feedback(
                target_name=target_name,
                model_version=model_info.get('version'),
                forecast_horizon_days=offset + 1,
            )

            relative_errors = []

            for record in reliability_records:

                relative_error = calculate_relative_error(
                    prediction=record['Predicted_Value'],
                    actual_value=record['Actual_Value'],
                )

                if relative_error is not None:
                    relative_errors.append(relative_error)

            reliability_sample_count = len(relative_errors)

            if reliability_sample_count >= minimum_reliability_sample_count:

                mean_relative_error = (
                    sum(relative_errors)
                    / reliability_sample_count
                )

                reliability_level = classify_reliability(
                    mean_relative_error
                )

                relative_error_percent = (
                    mean_relative_error * 100
                )

                reliability_available = True

        forecast.append({

            'Date': forecast_date,

            'Forecast_Origin_Date': today,

            'Forecast_Horizon_Days': offset + 1,

            'Target_Name': target_name,

            'Task_Type': task_type,

            'Model_Version': model_info.get('version'),

            value_key: prediction,

            'reliability_level': reliability_level,

            'relative_error': relative_error_percent,

            'reliability_sample_count': reliability_sample_count,

            'reliability_available': reliability_available,
        })

        # The current feedback table stores numeric predictions.
        # Do not write classification or categorical labels into numeric fields.

        if task_type == 'regression':

            save_forecast_prediction(
                prediction_date=forecast_date,
                target_name=target_name,
                predicted_value=prediction,
                model_name=(
                    metadata.get('model_type')
                    or metadata.get('algorithm')
                    or target_name
                ),
                model_version=model_info.get('version'),
                forecast_origin_date=today,
                forecast_horizon_days=offset + 1,
            ) 

    return {

        'status':
            PREDICTION_VALID,

        'forecast':
            forecast,

        'target_name':
            target_name,

        'version':
            model_info.get(
                'version'
            ),
    }


def load_predictions_page_data(
    days=30,
    target_name=DEFAULT_TARGET_NAME,
    registry_dir=None,
    value_key='Predicted_Expense',
    model_version=None,
):
    """
    Load all data required by the Predictions page.
    """

    forecast_result = generate_expense_forecast(
        days=days,
        target_name=target_name,
        registry_dir=registry_dir,
        value_key=value_key,
        model_version=model_version,
    )

    forecast = forecast_result.get(
        'forecast',
        [],
    )

    values = [
        float(
            row.get(
                value_key,
                0.0,
            )
        )
        for row in forecast
    ]

    summary = {

        'days':
            len(forecast),

        'total':
            sum(values),

        'average_daily':
            (
                sum(values) / len(values)
                if values
                else 0.0
            ),

        'minimum':
            min(values)
            if values
            else 0.0,

        'maximum':
            max(values)
            if values
            else 0.0,

        'first_day':
            (
                forecast[0].get(
                    'Date'
                )
                if forecast
                else None
            ),

        'last_day':
            (
                forecast[-1].get(
                    'Date'
                )
                if forecast
                else None
            ),
    }

    model = {

        'target_name':
            target_name,

        'version':
            forecast_result.get(
                'version'
            ),

        'feature_count':
            None,
    }

    if model_version is None:
        model_info = load_active_registered_model(
            target_name=target_name,
            registry_dir=registry_dir,
        )
    else:
        loaded = load_registered_model(
            target_name, forecast_result.get('version'), registry_dir
        )
        model_info = {
            'status': PREDICTION_VALID if loaded.get('status') == REGISTRY_VALID else PREDICTION_INVALID,
            'version': forecast_result.get('version'),
            'metadata': loaded.get('metadata'),
        }

    if model_info.get(
        'status'
    ) == PREDICTION_VALID:

        metadata = model_info.get(
            'metadata'
        )

        if isinstance(
            metadata,
            dict,
        ):

            feature_names = metadata.get(
                'feature_names'
            )

            if isinstance(
                feature_names,
                list,
            ):

                model['feature_count'] = len(
                    feature_names
                )

        model['version'] = model_info.get(
            'version'
        )

    return {

        'status':
            forecast_result.get(
                'status',
                PREDICTION_INVALID,
            ),

        'forecast':
            forecast,

        'summary':
            summary,

        'model':
            model,

        'error':
            forecast_result.get(
                'error'
            ),
    }

def get_prediction_model_versions(target_name, registry_dir=None):
    """Return registered versions and active version for a target."""
    target_name = _validate_target_name(target_name)
    return {'versions': list_model_versions(target_name, registry_dir), 'active_version': get_active_model_version(target_name, registry_dir)}

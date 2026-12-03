from ml.training.dataset import (
    prepare_model_dataset,
    validate_target_name,
    get_target_class_count,
)

from ml.targets.registry import (
    get_target_task,
)

from ml.models.forecasting import (
    create_forecasting_model,
    get_model_type,
)


# ==========================================================
# MODEL TRAINING
# ==========================================================

def train_target_model(target_name):
    """
    Train separate evaluation and production models.
    """

    validate_target_name(target_name)

    target_task = get_target_task(target_name)

    dataset = prepare_model_dataset(
        target_name=target_name
    )

    if not dataset:
        raise ValueError(
            'Model dataset could not be created.'
        )

    if dataset.get('target_name') != target_name:
        raise ValueError(
            'Prepared dataset does not match the requested target.'
        )

    X_train = dataset.get('X_train') or []
    y_train = dataset.get('y_train') or []
    X_test = dataset.get('X_test') or []
    y_test = dataset.get('y_test') or []

    X_all = dataset.get('X_all') or []
    y_all = dataset.get('y_all') or []

    feature_names = dataset.get('feature_names') or []

    training_data = dataset.get('training_data') or []
    test_data = dataset.get('test_data') or []

    validation_report = dataset.get('validation_report') or {}

    if not X_all or not y_all:
        raise ValueError(
            'No supervised data is available for production training.'
        )

    if len(X_all) != len(y_all):
        raise ValueError(
            'Production features and targets have different lengths.'
        )

    if not feature_names:
        raise ValueError(
            'No model features are available.'
        )

    if target_task == 'regression':
        target_type = 'numeric'
        class_count = None

    elif target_task in ('classification', 'categorical'):
        target_type = 'categorical'
        class_count = get_target_class_count(
            dataset.get('dataset', []),
            target_name
        )

        if class_count < 2:
            raise ValueError(
                'Classification requires at least two target classes.'
            )

    else:
        raise ValueError(
            f'Unsupported target task: {target_task}'
        )

    model_type = get_model_type(
        target_type=target_type,
        class_count=class_count
    )

    # ------------------------------------------------------
    # PRODUCTION MODEL
    # Train on ALL available supervised data.
    # ------------------------------------------------------

    production_model = create_forecasting_model(
        target_type=target_type,
        class_count=class_count
    )

    production_model.fit(
        X_all,
        y_all
    )

    # ------------------------------------------------------
    # EVALUATION MODEL
    # Train only on the purged chronological training split.
    # ------------------------------------------------------

    evaluation_model = None

    if (
        len(X_train) >= 2
        and len(X_train) == len(y_train)
    ):
        if target_type == 'categorical':
            training_classes = set(y_train)

            evaluation_can_train = (
                len(training_classes) >= 2
            )
        else:
            evaluation_can_train = True

        if evaluation_can_train:
            try:
                evaluation_model = create_forecasting_model(
                    target_type=target_type,
                    class_count=class_count
                )

                evaluation_model.fit(
                    X_train,
                    y_train
                )

            except ValueError:
                evaluation_model = None

    classes = getattr(
        production_model,
        'classes_',
        None
    )

    return {
        'model': evaluation_model,
        'production_model': production_model,

        'target_name': target_name,
        'target_task': target_task,
        'target_type': target_type,
        'model_type': model_type,

        'algorithm': production_model.__class__.__name__,

        'class_count': class_count,
        'classes': (
            classes.tolist()
            if classes is not None
            else None
        ),

        'feature_names': feature_names,

        'training_rows': len(X_train),
        'test_rows': len(X_test),
        'production_training_rows': len(X_all),

        'training_data': training_data,
        'test_data': test_data,

        'X_train': X_train,
        'y_train': y_train,
        'X_test': X_test,
        'y_test': y_test,

        'X_all': X_all,
        'y_all': y_all,

        'validation_report': validation_report,
    }

# ==========================================================
# BACKWARD COMPATIBILITY
# ==========================================================


def train_model():
    """
    Backward-compatible training entry point.

    The historical default target remains:

        Target_Expense_Total_1D

    New code should use:

        train_target_model(target_name)
    """

    return train_target_model(
        'Target_Expense_Total_1D'
    )


# ==========================================================
# SIMPLE TEST
# ==========================================================


if __name__ == '__main__':

    print()
    print(
        '========== TARGET MODEL TRAINING TEST =========='
    )

    target_name = (
        'Target_Expense_Total_1D'
    )

    print(
        f'Target: {target_name}'
    )

    result = train_target_model(
        target_name
    )

    print()
    print(
        '========== TRAINING SUMMARY =========='
    )

    print(
        'Target:',
        result['target_name']
    )

    print(
        'Target task:',
        result['target_task']
    )

    print(
        'Target type:',
        result['target_type']
    )

    print(
        'Model type:',
        result['model_type']
    )

    print(
        'Algorithm:',
        result['algorithm']
    )

    print(
        'Class count:',
        result['class_count']
    )

    print(
        'Classes:',
        result['classes']
    )

    print(
        'Training rows:',
        result['training_rows']
    )

    print(
        'Test rows:',
        result['test_rows']
    )

    print(
        'Feature count:',
        len(
            result['feature_names']
        )
    )

    print()
    print(
        '========== TARGET MODEL TRAINING TEST PASSED =========='
    )
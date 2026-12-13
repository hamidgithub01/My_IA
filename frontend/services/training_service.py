"""Manual, isolated batch training for every registered target."""

from threading import Lock
from datetime import datetime, timezone
from copy import copy
from ml.models.registry import (
    REGISTRY_LOCK,
    REGISTRY_VALID,
    load_active_model,
    get_active_model_version,
    get_latest_model_version,
)
from ml.targets.build import get_target_names
from ml.targets.registry import get_target_task
from ml.training.train import train_target_model
from ml.evaluation.evaluate import evaluate_model

from ml.training.continuous_learning_cycle import (
    _next_model_version,
    _build_candidate_metadata,
    execute_continuous_learning_cycle,
)

from threading import Lock

TRAINING_LOCK = Lock()

def _is_expected_insufficient_data_error(exc):
    message = str(exc).lower()

    expected_patterns = (
        'does not contain enough distinct classes for classification',
        'this solver needs samples of at least 2 classes',
        'only one class',
        'classification metrics require at least two distinct classes in y_true',
        'insufficient_training_variation',
    )

    return any(pattern in message for pattern in expected_patterns)

def _metric_policy(task):
    if task == 'regression':
        return 'mae', 'minimize'
    return 'f1', 'maximize'


def _flatten_evaluation(result, sample_count):
    flattened = dict(result or {})
    metrics = flattened.get('metrics') or {}
    flattened.update(metrics)
    flattened['sample_count'] = sample_count
    flattened['observation_count'] = sample_count
    flattened['evaluation_valid'] = bool(
        flattened.get('evaluation_valid')
        and flattened.get('evaluation_status') == 'valid'
        and metrics
    )
    return flattened


def _get_date_boundary(values, boundary):
    """
    Return a JSON-safe date boundary from evaluation dates.
    """

    if not values:
        return None

    try:
        value = boundary(values)
    except (TypeError, ValueError):
        return None

    if hasattr(value, 'isoformat'):
        return value.isoformat()

    return str(value)


def _process_target_unlocked(target_name):
    task = get_target_task(target_name)
    primary_metric, direction = _metric_policy(task)

    try:
        training_result = train_target_model(target_name)
    except ValueError as exc:
        if not _is_expected_insufficient_data_error(exc):
            raise

        return {
            'target_name': target_name,
            'task': task,
            'training_rows': 0,
            'test_rows': 0,
            'status': 'insufficient_data',
            'saved': False,
            'activated': False,
            'reason': str(exc),
        }
    
    if training_result.get('model') is not None:
            try:
                candidate_evaluation = evaluate_model(
                    training_result=training_result
                )
            except ValueError as exc:
                if not _is_expected_insufficient_data_error(exc):
                    raise

                candidate_evaluation = {
                    'evaluation_status': 'evaluation_unavailable',
                    'evaluation_valid': False,
                    'metrics': {},
                    'evaluation_error': str(exc),
                }
    else:
            candidate_evaluation = {
                'evaluation_status': 'evaluation_unavailable',
                'evaluation_valid': False,
                'metrics': {},
                'evaluation_error': (
                    'Evaluation model could not be trained '
                    'on the chronological training split.'
                ),
            }

    sample_count = int(training_result.get('test_rows') or 0)
    candidate_result = _flatten_evaluation(candidate_evaluation, sample_count)

    base = {
        'target_name': target_name,
        'task': task,
        'training_rows': training_result.get('training_rows', 0),
        'test_rows': sample_count,
        'evaluation_status': candidate_evaluation.get('evaluation_status'),
        'metrics': candidate_evaluation.get('metrics'),
        'primary_metric': primary_metric,
        'saved': False,
        'activated': False,
        'current_model_version': None,
        'candidate_model_version': None,
    }


    current_version = get_active_model_version(
        target_name
    )

    active = (
        load_active_model(target_name)
        if current_version
        else None
    )

    base['current_model_version'] = current_version

    current_result = None

    if current_version:

        if (
            active
            and active.get('status') == REGISTRY_VALID
            and active.get('model') is not None
        ):

            metadata = active.get('metadata') or {}

            active_features = metadata.get(
                'feature_names'
            ) or []

            candidate_features = training_result.get(
                'feature_names'
            ) or []

            if active_features == candidate_features:

                baseline_training = dict(
                    training_result
                )

                baseline_training['model'] = active['model']

                try:
                    baseline_evaluation = evaluate_model(
                        training_result=baseline_training
                    )

                    current_result = _flatten_evaluation(
                        baseline_evaluation,
                        sample_count,
                    )

                except Exception as exc:
                    current_result = {
                        'evaluation_valid': False,
                        'evaluation_status': 'active_model_evaluation_unavailable',
                        'evaluation_error': str(exc),
                    }

            else:
                current_result = {
                    'evaluation_valid': False,
                    'evaluation_status': 'feature_schema_changed',
                }

        else:
            current_result = {
                'evaluation_valid': False,
                'evaluation_status': 'active_model_unavailable',
            }

    delete_current_model_after_activation = bool(
        current_version
        and not (
            current_result
            and current_result.get('evaluation_valid')
        )
        and candidate_result.get('evaluation_valid')
    )

    latest_version = get_latest_model_version(target_name)
    candidate_version = _next_model_version(latest_version or current_version)
    base['candidate_model_version'] = candidate_version
    metadata = _build_candidate_metadata(
        training_result=training_result,
        candidate_version=candidate_version,
        evaluation_result=candidate_evaluation,
    )
    
    evaluation_dates_training = candidate_evaluation.get(
        'training_dates'
    ) or []

    evaluation_dates_testing = candidate_evaluation.get(
        'testing_dates'
    ) or []

    metadata.update({
        'primary_metric': primary_metric,
        'metric_direction': direction,

        # Evaluation validity
        'evaluation_status': candidate_evaluation.get(
            'evaluation_status'
        ),
        'evaluation_valid': candidate_evaluation.get(
            'evaluation_valid'
        ),

        # Evaluation metrics
        'evaluation_metrics': candidate_evaluation.get(
            'metrics'
        ) or {},

        # Dataset sizes
        'training_rows': training_result.get(
            'training_rows', 0
        ),
        'test_rows': sample_count,
        'actual_test_rows': candidate_evaluation.get(
            'actual_test_rows'
        ),

        # Evaluation configuration
        'test_ratio': candidate_evaluation.get(
            'test_ratio'
        ),
        'min_test_rows': candidate_evaluation.get(
            'min_test_rows'
        ),

        # Chronological evaluation
        'chronological_evaluation': candidate_evaluation.get(
            'chronological_evaluation'
        ),
        'chronological_boundary_valid': candidate_evaluation.get(
            'chronological_boundary_valid'
        ),

        'training_date_start': _get_date_boundary(
            evaluation_dates_training, min
        ),
        'training_date_end': _get_date_boundary(
            evaluation_dates_training, max
        ),
        'testing_date_start': _get_date_boundary(
            evaluation_dates_testing, min
        ),
        'testing_date_end': _get_date_boundary(
            evaluation_dates_testing, max
        ),

        # Classification evidence
        'training_classes': candidate_evaluation.get(
            'training_classes'
        ),
        'training_class_count': candidate_evaluation.get(
            'training_class_count'
        ),
        'classes': candidate_evaluation.get(
            'classes'
        ),
        'class_count': candidate_evaluation.get(
            'class_count'
        ),
        'classification_average': candidate_evaluation.get(
            'average'
        ),

        # Regression evidence
        'training_target_unique_count': candidate_evaluation.get(
            'training_target_unique_count'
        ),
        'training_target_has_variation': candidate_evaluation.get(
            'training_target_has_variation'
        ),

        # Version creation time
        'trained_at': datetime.now(timezone.utc).isoformat(),
    })


    result = execute_continuous_learning_cycle(
        current_result=current_result,
        candidate_result=candidate_result,
        candidate_model=training_result['production_model'],
        candidate_metadata=metadata,
        primary_metric=primary_metric,
        direction=direction,
        minimum_improvement=0.0,
        minimum_sample_count=10,
        current_model_version=current_version,
        delete_current_model_after_activation=(
            delete_current_model_after_activation
        ),
    )

    decision = result.get('decision')
    status = 'failed' if result.get('status') == 'failed' else (
        'activated' if result.get('activated') else (
            'saved_not_activated' if result.get('saved') else 'rejected'
        )
    )

    return {
        **base,
        'status': status,
        'saved': bool(result.get('saved')),
        'activated': bool(result.get('activated')),
        'decision': decision,
        'reason': result.get('reason'),
        'current_model_version': current_version,
        'candidate_model_version': result.get(
            'candidate_model_version',
            candidate_version,
        ),
        'active_model_version': result.get('active_version'),
        'old_model_deletion': result.get('old_model_deletion'),
    }

def _process_target(target_name):
    with REGISTRY_LOCK:
        return _process_target_unlocked(target_name)
    
def _train_all_targets_unlocked(progress_callback=None):

    """Train all registered targets; isolate every target failure."""
    targets = get_target_names()
    report = {
        'started_at': datetime.now(timezone.utc).isoformat(),
        'finished_at': None,
        'total': len(targets),
        'completed': 0,
        'results': [],
    }

    for index, target_name in enumerate(targets, start=1):
        try:
            result = _process_target(target_name)
        except Exception as exc:
            result = {
                'target_name': target_name,
                'status': 'failed',
                'saved': False,
                'activated': False,
                'reason': f'{type(exc).__name__}: {exc}',
            }
        report['results'].append(result)
        report['completed'] = index
        if progress_callback:
            progress_callback(index, len(targets), result)

    report['finished_at'] = datetime.now(timezone.utc).isoformat()
    report['summary'] = {
        status: sum(1 for item in report['results'] if item.get('status') == status)
        for status in ('activated', 'saved_not_activated', 'rejected', 'insufficient_data', 'failed')
    }
    return report

def train_all_targets(progress_callback=None):
    """
    Run one training cycle at a time.
    Reject concurrent training requests.
    """
    if not TRAINING_LOCK.acquire(blocking=False):
        raise RuntimeError(
            'Another training cycle is already running.'
        )

    try:
        return _train_all_targets_unlocked(
            progress_callback=progress_callback
        )
    finally:
        TRAINING_LOCK.release()
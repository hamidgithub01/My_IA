
import json
from concurrent.futures import ThreadPoolExecutor
import pytest 
import ml.models.registry as registry_module
import os
from ml.models.registry import (
    save_model_metadata,
    load_model_metadata,
    save_registered_model,
    load_registered_model,
    activate_registered_model,
    delete_registered_model,
    get_active_model_version,
    REGISTRY_VALID,
    REGISTRY_NOT_FOUND,
)


from sklearn.dummy import DummyRegressor

def test_concurrent_metadata_writes_use_valid_files(tmp_path):
    target_name = 'Target_Concurrency_Test'
    registry_dir = str(tmp_path)

    def write_metadata(index):
        metadata = {
            'target_name': target_name,
            'target_task': 'regression',
            'target_type': 'numeric',
            'model_type': 'regression',
            'algorithm': 'TestAlgorithm',
            'feature_names': ['feature_1'],
            'version': f'v1.0.{index}',
            'test_marker': index,
        }

        return save_model_metadata(
            metadata=metadata,
            registry_dir=registry_dir,
        )

    indexes = range(1, 21)

    with ThreadPoolExecutor(max_workers=8) as executor:
        paths = list(executor.map(write_metadata, indexes))

    assert len(paths) == 20
    assert len(set(paths)) == 20

    for index in indexes:
        result = load_model_metadata(
            target_name=target_name,
            version=f'v1.0.{index}',
            registry_dir=registry_dir,
        )

        assert result['status'] == REGISTRY_VALID
        assert result['metadata']['test_marker'] == index

        with open(paths[index - 1], 'r', encoding='utf-8') as file:
            metadata = json.load(file)

        assert metadata['version'] == f'v1.0.{index}'
        assert metadata['test_marker'] == index

def test_concurrent_model_writes_are_persisted_correctly(tmp_path):
    target_name = 'Target_Model_Concurrency_Test'
    registry_dir = str(tmp_path)

    def write_model(index):
        model = DummyRegressor(
            strategy='constant',
            constant=float(index),
        )

        model.fit(
            [[0.0], [1.0]],
            [float(index), float(index)],
        )

        metadata = {
            'target_name': target_name,
            'target_task': 'regression',
            'target_type': 'numeric',
            'model_type': 'regression',
            'algorithm': 'DummyRegressor',
            'feature_names': ['feature_1'],
            'version': f'v1.0.{index}',
        }

        return save_registered_model(
            model=model,
            metadata=metadata,
            registry_dir=registry_dir,
        )

    indexes = range(1, 21)

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(write_model, indexes))

    assert len(results) == 20

    for index, result in zip(indexes, results):
        assert result['status'] == REGISTRY_VALID

        loaded = load_registered_model(
            target_name=target_name,
            version=f'v1.0.{index}',
            registry_dir=registry_dir,
        )

        assert loaded['status'] == REGISTRY_VALID

        prediction = loaded['model'].predict([[0.0]])

        assert float(prediction[0]) == float(index)

        assert loaded['metadata']['version'] == f'v1.0.{index}'

def test_concurrent_model_activations_keep_active_json_valid(tmp_path):
    target_name = 'Target_Activation_Concurrency_Test'
    registry_dir = str(tmp_path)

    indexes = range(1, 21)

    # Prepare independent registered model versions.
    for index in indexes:
        model = DummyRegressor(
            strategy='constant',
            constant=float(index),
        )

        model.fit(
            [[0.0], [1.0]],
            [float(index), float(index)],
        )

        metadata = {
            'target_name': target_name,
            'target_task': 'regression',
            'target_type': 'numeric',
            'model_type': 'regression',
            'algorithm': 'DummyRegressor',
            'feature_names': ['feature_1'],
            'version': f'v1.0.{index}',
        }

        result = save_registered_model(
            model=model,
            metadata=metadata,
            registry_dir=registry_dir,
        )

        assert result['status'] == REGISTRY_VALID

    # Activate versions concurrently.
    def activate_version(index):
        return activate_registered_model(
            target_name=target_name,
            version=f'v1.0.{index}',
            registry_dir=registry_dir,
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(
            executor.map(activate_version, indexes)
        )

    assert len(results) == 20

    for result in results:
        assert result['status'] == REGISTRY_VALID
        assert result['active'] is True

    # Verify the final active.json.
    active_path = results[-1]['path']

    with open(active_path, 'r', encoding='utf-8') as file:
        active_data = json.load(file)

    assert active_data['target_name'] == target_name
    assert active_data['status'] == REGISTRY_VALID
    assert active_data['active_version'] in {
        f'v1.0.{index}' for index in indexes
    }

    # No temporary activation files should remain.
    target_dir = os.path.dirname(active_path)

    temporary_files = [
        name
        for name in os.listdir(target_dir)
        if name.startswith('active.json.')
        and name.endswith('.tmp')
    ]

    assert temporary_files == []


def test_delete_registered_model_protects_active_version(tmp_path):
    target_name = 'Target_Delete_Safety_Test'
    registry_dir = str(tmp_path)

    for index in (1, 2):
        model = DummyRegressor(
            strategy='constant',
            constant=float(index),
        )

        model.fit(
            [[0.0], [1.0]],
            [float(index), float(index)],
        )

        metadata = {
            'target_name': target_name,
            'target_task': 'regression',
            'target_type': 'numeric',
            'model_type': 'regression',
            'algorithm': 'DummyRegressor',
            'feature_names': ['feature_1'],
            'version': f'v1.0.{index}',
        }

        result = save_registered_model(
            model=model,
            metadata=metadata,
            registry_dir=registry_dir,
        )

        assert result['status'] == REGISTRY_VALID

    activation = activate_registered_model(
        target_name=target_name,
        version='v1.0.1',
        registry_dir=registry_dir,
    )

    assert activation['active'] is True

    protected = delete_registered_model(
        target_name=target_name,
        version='v1.0.1',
        registry_dir=registry_dir,
    )

    assert protected['status'] == 'active_version_protected'
    assert protected['deleted'] is False

    assert load_registered_model(
        target_name,
        'v1.0.1',
        registry_dir,
    )['status'] == REGISTRY_VALID

    deleted = delete_registered_model(
        target_name=target_name,
        version='v1.0.2',
        registry_dir=registry_dir,
    )

    assert deleted['status'] == REGISTRY_VALID
    assert deleted['deleted'] is True

    assert load_registered_model(
        target_name,
        'v1.0.2',
        registry_dir,
    )['status'] == REGISTRY_NOT_FOUND

    assert get_active_model_version(
        target_name,
        registry_dir,
    ) == 'v1.0.1'

    missing = delete_registered_model(
        target_name=target_name,
        version='v1.0.99',
        registry_dir=registry_dir,
    )

    assert missing['status'] == REGISTRY_NOT_FOUND
    assert missing['deleted'] is False


def test_failed_active_json_write_preserves_previous_version(
    tmp_path,
    monkeypatch,
):
    target_name = 'Target_Activation_Failure_Test'
    registry_dir = str(tmp_path)

    # Register two independent model versions.
    for index in (1, 2):
        model = DummyRegressor(
            strategy='constant',
            constant=float(index),
        )
        model.fit(
            [[0.0], [1.0]],
            [float(index), float(index)],
        )

        metadata = {
            'target_name': target_name,
            'target_task': 'regression',
            'target_type': 'numeric',
            'model_type': 'regression',
            'algorithm': 'DummyRegressor',
            'feature_names': ['feature_1'],
            'version': f'v1.0.{index}',
        }

        result = save_registered_model(
            model=model,
            metadata=metadata,
            registry_dir=registry_dir,
        )
        assert result['status'] == REGISTRY_VALID

    # Activate the first version successfully.
    first_activation = activate_registered_model(
        target_name=target_name,
        version='v1.0.1',
        registry_dir=registry_dir,
    )
    assert first_activation['status'] == REGISTRY_VALID

    active_path = first_activation['path']

    with open(active_path, 'r', encoding='utf-8') as file:
        original_active_data = json.load(file)

    # Simulate failure only when replacing active.json.
    real_replace = registry_module.os.replace

    def failing_replace(src, dst):
        if os.path.abspath(dst) == os.path.abspath(active_path):
            raise OSError(
                'Simulated active.json replace failure'
            )
        return real_replace(src, dst)

    monkeypatch.setattr(
        registry_module.os,
        'replace',
        failing_replace,
    )

    with pytest.raises(
        ValueError,
        match='Failed to activate registered model',
    ):
        activate_registered_model(
            target_name=target_name,
            version='v1.0.2',
            registry_dir=registry_dir,
        )

    # The previous active.json must remain valid and unchanged.
    with open(active_path, 'r', encoding='utf-8') as file:
        current_active_data = json.load(file)

    assert current_active_data == original_active_data
    assert current_active_data['active_version'] == 'v1.0.1'

    assert get_active_model_version(
        target_name=target_name,
        registry_dir=registry_dir,
    ) == 'v1.0.1'

    # The second model must remain registered.
    second_model = load_registered_model(
        target_name=target_name,
        version='v1.0.2',
        registry_dir=registry_dir,
    )
    assert second_model['status'] == REGISTRY_VALID

    # Failed activation must not leave temporary files.
    target_dir = os.path.dirname(active_path)
    temporary_files = [
        name
        for name in os.listdir(target_dir)
        if name.startswith('active.json.')
        and name.endswith('.tmp')
    ]
    assert temporary_files == []

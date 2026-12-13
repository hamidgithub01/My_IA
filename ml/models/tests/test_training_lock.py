
from threading import Event
from concurrent.futures import ThreadPoolExecutor

import pytest

from frontend.services import training_service


def test_concurrent_training_cycle_is_rejected(monkeypatch):
    started = Event()
    release = Event()

    def fake_training_cycle(progress_callback=None):
        started.set()

        if not release.wait(timeout=10):
            raise TimeoutError(
                'Test training cycle was not released.'
            )

        return {'status': 'completed'}

    monkeypatch.setattr(
        training_service,
        '_train_all_targets_unlocked',
        fake_training_cycle,
    )

    with ThreadPoolExecutor(max_workers=1) as executor:
        first_cycle = executor.submit(
            training_service.train_all_targets
        )

        try:
            assert started.wait(timeout=5), (
                'The first training cycle did not start.'
            )

            with pytest.raises(
                RuntimeError,
                match='Another training cycle is already running',
            ):
                training_service.train_all_targets()

        finally:
            release.set()

        assert first_cycle.result(timeout=5) == {
            'status': 'completed'
        }

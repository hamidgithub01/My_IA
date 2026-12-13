
from threading import Event, Thread

from frontend.services import training_service


def test_process_target_waits_for_registry_lock(monkeypatch):
    registry_locked = Event()
    process_started = Event()
    process_finished = Event()

    def fake_process_target(target_name):
        process_started.set()
        return {'target_name': target_name}

    monkeypatch.setattr(
        training_service,
        '_process_target_unlocked',
        fake_process_target,
    )

    def hold_registry_lock():
        with training_service.REGISTRY_LOCK:
            registry_locked.set()
            process_finished.wait(timeout=5)

    lock_thread = Thread(target=hold_registry_lock)
    lock_thread.start()

    assert registry_locked.wait(timeout=5), (
        'Registry lock was not acquired.'
    )

    result_holder = {}

    def call_process_target():
        result_holder['result'] = (
            training_service._process_target(
                'Target_Concurrency_Test'
            )
        )

    process_thread = Thread(target=call_process_target)
    process_thread.start()

    try:
        # The internal function must not start while the lock is held.
        assert not process_started.wait(timeout=0.5)

    finally:
        # Release the first thread so the second can proceed.
        process_finished.set()

    lock_thread.join(timeout=5)
    process_thread.join(timeout=5)

    assert not lock_thread.is_alive()
    assert not process_thread.is_alive()
    assert process_started.is_set()

    assert result_holder['result'] == {
        'target_name': 'Target_Concurrency_Test'
    }


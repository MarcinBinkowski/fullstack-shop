"""Follow-up work that must not undo or fail the request that caused it."""

from collections.abc import Callable

from django.db import transaction

from shopdjango.celery import app


def run_after_commit(work: Callable[[], object]) -> None:
    """Run work after commit. An error is logged, and the request still succeeds."""

    # Django logs a failed callback by its __qualname__, which a partial lacks.
    def follow_up() -> None:
        work()

    transaction.on_commit(follow_up, robust=True)


def queue_after_commit(task_name: str, *args: object) -> None:
    """Queue a task after commit."""
    run_after_commit(lambda: app.send_task(task_name, args=args))

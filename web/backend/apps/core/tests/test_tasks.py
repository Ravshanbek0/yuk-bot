from apps.core.tasks import ping


def test_ping_task_runs_through_the_celery_app() -> None:
    assert ping.delay().get() == "pong"

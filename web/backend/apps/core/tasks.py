from celery import shared_task


@shared_task(name="core.ping")
def ping() -> str:
    """Smallest possible task: proves the broker, worker and Django wiring end to end."""
    return "pong"

"""Celery entry points: thin wrappers, the logic is in apps/ingest/live.py."""

from celery import shared_task

from apps.ingest import live


# The release task is triggered every second by beat; its result is of no interest and
# storing a result per second in Redis would be noise.
@shared_task(name="ingest.demo_drip", ignore_result=True)
def demo_drip() -> None:
    live.release_demo_load()


@shared_task(name="ingest.expire_due", ignore_result=True)
def expire_due() -> None:
    live.expire_due()


@shared_task(name="ingest.demo_prune", ignore_result=True)
def demo_prune() -> None:
    live.prune_demo()

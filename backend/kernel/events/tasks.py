from celery import shared_task

from kernel.events.dispatcher import dispatch_pending


@shared_task
def dispatch_outbox() -> int:
    return dispatch_pending()

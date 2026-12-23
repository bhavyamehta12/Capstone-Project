"""Shared single-worker queue bridge for after-commit events."""

import anyio

from app.utils.logs import logger

listeners = set()


def distribute(event):
    for queue in tuple(listeners):
        if queue.full():
            while not queue.empty():
                queue.get_nowait()
            queue.put_nowait({"type": "refresh"})
        else:
            queue.put_nowait(event)


def publish(event):
    try:
        anyio.from_thread.run_sync(distribute, event)
    except RuntimeError:
        logger.warning("notification_outside_worker")

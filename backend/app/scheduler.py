"""Keeps the daily portfolio snapshot while the server is on."""

import logging
from threading import Event, Thread

from app.db import session_factory
from app.market import get_provider
from app.services import quotes

log = logging.getLogger(__name__)

# Hourly, so the day's last snapshot is close to the market close.
INTERVAL = 60 * 60
INITIAL_DELAY = 2 * 60


def _run() -> None:
    try:
        with session_factory()() as session:
            quotes.refresh(session, get_provider(), force=False)
    except Exception:
        log.exception("Periodic snapshot failed; retrying on the next cycle")


def start() -> Event:
    """Returns the event that stops the task."""
    stop = Event()

    def loop() -> None:
        delay = INITIAL_DELAY
        while not stop.wait(delay):
            _run()
            delay = INTERVAL

    Thread(target=loop, name="registro-diario", daemon=True).start()
    return stop

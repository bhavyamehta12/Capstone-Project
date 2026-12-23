"""Log only controlled event labels and correlation metadata."""

import logging
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.config import settings

request_id = ContextVar("request_id", default="-")
logger = logging.getLogger("desk")
logger.setLevel(settings().LOG_LEVEL)
Path(".local").mkdir(exist_ok=True)


class Correlation(logging.Filter):
    def filter(self, record):
        record.rid = request_id.get()
        return True


for sink in (
    logging.StreamHandler(),
    RotatingFileHandler(
        ".local/" + settings().APP_ENV + ".log",
        maxBytes=2000000,
        backupCount=3,
        encoding="utf8",
    ),
):
    sink.setFormatter(
        logging.Formatter("%(asctime)s level=%(levelname)s request=%(rid)s %(message)s")
    )
    sink.addFilter(Correlation())
    logger.addHandler(sink)

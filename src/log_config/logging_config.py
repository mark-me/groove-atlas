"""Sets up the logging: JSON, to the console and to a file in the folder logs."""

import logging.config
import sys
from pathlib import Path

# In the folder the app is started in
FOLDER = Path("logs")


def log_file(program: str) -> Path:
    """The file of a process, and makes its folder.

    The web app and the worker have one each. When one of them began a new file, the other would go on in the old one.

    Args:
        program (str): The path of what was started, as in `sys.argv`.
    """
    FOLDER.mkdir(exist_ok=True)
    return FOLDER / ("worker.json" if "celery" in program else "web.json")


LOGGING = {
    "version": 1,
    # Gunicorn and Celery say in theirs why the app does not start
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "format": "%(asctime)s %(levelname)s %(message)s %(module)s %(funcName)s %(process)d",
            "class": "pythonjsonlogger.json.JsonFormatter",
        }
    },
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "json",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "formatter": "json",
            "filename": log_file(sys.argv[0]),
            "maxBytes": 204800,
            "backupCount": 10
        }

    },
    "loggers": {"": {"handlers": ["file", "stdout"], "level": "INFO"}},
}


logging.config.dictConfig(LOGGING)

"""The tasks that the worker runs."""

import time
from threading import Thread

from celery.signals import worker_ready
from celery.worker.state import reserved_requests
from redis.exceptions import RedisError
from requests.exceptions import RequestException

from app_explorer.celery_config import celery_app
from app_explorer.discogs_extractor import Discogs
from app_explorer.discogs_extractor.progress import Progress
from app_explorer.message import say_done, say_stopped
from app_explorer.settings import load_settings
from app_explorer.task_simulator import TaskSimulator
from log_config import logging
from utils import ManageDB

logger = logging.getLogger(__name__)


# In seconds, between two looks for a load that was cut off
LOOK_EVERY = 60
# So a load that is cut off each time, for lack of memory for instance, does not go on forever
MAX_TIMES = 5


@worker_ready.connect
def continue_load(**_kwargs) -> None:
    """Goes on with a load that was interrupted, from the start of the worker until its end.

    The worker itself may live on: when Redis is gone for a while, or only the process of the load
    was killed.
    """
    Thread(target=_keep_looking, daemon=True).start()


def _keep_looking() -> None:
    while True:
        try:
            go_on_if_interrupted()
        except Exception:
            # Whatever it is, such as Redis that is away or a full disk: the next look may work
            logger.exception("Cannot look for an interrupted load, trying again later")
        time.sleep(LOOK_EVERY)


def go_on_if_interrupted() -> None:
    """Puts a load that was cut off in the queue again.

    One that ended with an error waits for its owner, or it would run into the same error again.
    """
    config = load_settings()
    db = ManageDB(file_db=config["db_file"])
    if not db.was_interrupted():
        return
    # What this worker has taken from the queue, and is not done with
    if any(request.name == discogs_etl.name for request in list(reserved_requests)):
        return
    with db.only_load() as is_only:
        if not is_only:
            # Another process is working on it
            return
    times = db.times_continued()
    if times >= MAX_TIMES:
        logger.error(f"The load was interrupted again after going on {times} times, it now waits")
        db.set_failed(True)
        db.set_times_continued(0)
        say_stopped(config["ntfy_url"])
        return
    logger.info("The last load was interrupted, starting it again")
    discogs_etl.delay(state=db.state())
    db.set_times_continued(times + 1)


@celery_app.task(name="tasks.discogs_etl", bind=True)
def discogs_etl(self, state: str | None = None):
    """Performs the Discogs ETL process.

    This Celery task orchestrates the entire ETL process for Discogs data:
    1. Creates a backup of the database and then a copy for loading, or goes on in the copy of a
       load that was stopped or failed.
    2. Initializes the Discogs extractor.
    3. Starts the ETL process.
    4. Replaces the original database with the loaded copy.
    5. Tells the owner that it is done, or that it has stopped and waits.

    Args:
        self: The Celery task instance.
        state (str | None): What there was when this load was asked for, from `ManageDB.state`. If
            that has changed, another load came first, and this one has nothing left to do.

    Returns:
        dict: `skipped` if there was nothing to do. Otherwise how many records and artists there
            are, and the seconds that it took. Not the seconds for a load that went on after a stop,
            as that took longer.
    """
    config = load_settings()

    db = ManageDB(file_db=config["db_file"])
    try:
        with db.only_load() as is_only:
            if not is_only or state not in (None, db.state()):
                logger.info("Another load is running, or came before this one")
                return {"skipped": True}
            result = _load(self, config, db)
    except Exception:
        # One that goes on by itself is not over yet
        if not db.was_interrupted():
            failure = db.failure() or {}
            say_stopped(config["ntfy_url"], failure.get("record"), failure.get("total"))
        raise
    say_done(config["ntfy_url"], result["records"])
    return result


def _load(task, config: dict, db: ManageDB) -> dict:
    """Does what `discogs_etl` describes, once it is the only load."""
    continued = db.can_resume()
    if continued:
        logger.info("Going on with the load that did not finish")
    else:
        # First, as a load that finds a copy goes on in it, without making a backup
        db.create_backup()
        db.create_load_copy()
    db.set_failed(False)
    progress = Progress(task, continued=continued)
    progress.step("start")

    try:
        discogs = Discogs(
            file_secrets="/data/secrets.yml",
            file_db=db.path_load,
            consumer_key=config["discogs_consumer_key"],
            consumer_secret=config["discogs_consumer_secret"],
        )
        result = discogs.start_ETL(progress)
    except RedisError:
        # Redis is gone when all containers stop at once: that is an interruption, not a failure
        raise
    except Exception as e:
        # For the page, which may be opened long after this
        db.set_failed(
            True,
            {
                "record": progress.state["record"],
                "total": progress.state["total"],
                "no_answer": isinstance(e, RequestException),
            },
        )
        raise
    finally:
        db.close_load_copy()
    db.replace_db()
    return result | {"seconds": None if continued else progress.state["seconds_running"]}


@celery_app.task(name="tasks.simulator", bind=True)
def simulate_etl(self):
    """Simulates an ETL process.

    This Celery task simulates a long-running ETL process using TaskSimulator.

    Args:
        self: The Celery task instance.

    Returns:
        dict: What a load returns.
    """
    progress = Progress(self)
    return TaskSimulator(progress).start() | {"seconds": progress.state["seconds_running"]}

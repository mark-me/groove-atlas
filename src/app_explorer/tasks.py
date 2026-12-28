"""The tasks that the worker runs."""

import time
from threading import Thread

from celery.signals import worker_ready
from celery.worker.state import reserved_requests
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError
from requests.exceptions import RequestException

from app_explorer.celery_config import celery_app
from app_explorer.discogs_extractor import Discogs
from app_explorer.discogs_extractor.progress import Progress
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
    times = 0
    while True:
        try:
            times = go_on_if_interrupted(times)
        except (RedisError, OperationalError) as e:
            logger.warning(f"Cannot look for an interrupted load, trying again later: {e}")
        time.sleep(LOOK_EVERY)


def go_on_if_interrupted(times: int) -> int:
    """Puts a load that was cut off in the queue again.

    One that ended with an error waits for its owner, or it would run into the same error again.

    Args:
        times (int): How often that was done already since the last load that was finished.

    Returns:
        int: The same, with this time.
    """
    db = ManageDB(file_db=load_settings()["db_file"])
    if not db.was_interrupted():
        # Also after an error: when its owner goes on with it, it gets its chances again
        return 0
    # What this worker has taken from the queue, and is not done with
    if any(request.name == discogs_etl.name for request in reserved_requests):
        return times
    if times >= MAX_TIMES:
        logger.error(f"The load was interrupted again after going on {times} times, it now waits")
        db.set_failed(True)
        return 0
    logger.info("The last load was interrupted, starting it again")
    discogs_etl.delay(only_continue=True)
    return times + 1


@celery_app.task(name="tasks.discogs_etl", bind=True)
def discogs_etl(self, only_continue: bool = False):
    """Performs the Discogs ETL process.

    This Celery task orchestrates the entire ETL process for Discogs data:
    1. Creates a backup of the database and then a copy for loading, or goes on in the copy of a
       load that was stopped or failed.
    2. Initializes the Discogs extractor.
    3. Starts the ETL process.
    4. Replaces the original database with the loaded copy.

    Args:
        self: The Celery task instance.
        only_continue (bool): Whether to do nothing without an unfinished load. It may have been
            finished while this one was in the queue.

    Returns:
        dict: `skipped` if there was nothing to do. Otherwise how many records and artists there are, and the seconds that it took. Not the seconds
            for a load that went on after a stop, as that took longer.
    """
    config = load_settings()

    db = ManageDB(file_db=config["db_file"])
    with db.only_load() as is_only:
        if not is_only or (only_continue and not db.has_unfinished_load()):
            logger.info("Another load is running, or has finished this one")
            return {"skipped": True}
        return _load(self, config, db)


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

"""The tasks that the worker runs."""

from celery.signals import worker_ready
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


@worker_ready.connect
def continue_load(**_kwargs) -> None:
    """Goes on with a load that was interrupted, when the worker starts.

    One that ended with an error waits for its owner, or it would run into the same error again
    after each restart.
    """
    if ManageDB(file_db=load_settings()["db_file"]).was_interrupted():
        logger.info("The last load was interrupted, starting it again")
        discogs_etl.delay()


@celery_app.task(name="tasks.discogs_etl", bind=True)
def discogs_etl(self):
    """Performs the Discogs ETL process.

    This Celery task orchestrates the entire ETL process for Discogs data:
    1. Creates a backup of the database and then a copy for loading, or goes on in the copy of a
       load that was stopped or failed.
    2. Initializes the Discogs extractor.
    3. Starts the ETL process.
    4. Replaces the original database with the loaded copy.

    Args:
        self: The Celery task instance.

    Returns:
        dict: How many records and artists there are, and the seconds that it took. Not the seconds
            for a load that went on after a stop, as that took longer.
    """
    config = load_settings()

    db = ManageDB(file_db=config["db_file"])
    continued = db.can_resume()
    if continued:
        logger.info("Going on with the load that did not finish")
    else:
        # First, as a load that finds a copy goes on in it, without making a backup
        db.create_backup()
        db.create_load_copy()
    db.set_failed(False)
    progress = Progress(self, continued=continued)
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

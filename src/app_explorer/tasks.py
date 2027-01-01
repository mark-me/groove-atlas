"""The tasks that the worker runs."""

import datetime as dt
import time
from threading import Thread

from celery.signals import worker_ready
from celery.worker.state import reserved_requests
from redis.exceptions import RedisError
from requests.exceptions import RequestException

from app_explorer.celery_config import celery_app
from app_explorer.currency import chosen_currency
from app_explorer.discogs_extractor import Discogs
from app_explorer.discogs_extractor.progress import Progress
from app_explorer.message import say_done, say_no_room, say_stopped
from app_explorer.schedule import next_load
from app_explorer.settings import SettingsError, asks_wikidata, backups_to_keep, load_settings
from app_explorer.task_simulator import TaskSimulator
from log_config import logging
from utils import ManageDB, NoRoomError

logger = logging.getLogger(__name__)


# In seconds, between two looks for a load that is planned or was cut off
LOOK_EVERY = 60
# So a load that is cut off each time, for lack of memory for instance, does not go on forever
MAX_TIMES = 5
# A planned load still starts this long after its moment, when Redis was away for instance. After a
# computer that slept through it, the load waits for the next week. Longer than the hour that the
# clock skips in spring
MAX_LATE = dt.timedelta(hours=2)


@worker_ready.connect
def look_after_loads(**_kwargs) -> None:
    """Starts the planned load, and goes on with one that was interrupted, as long as the worker runs.

    The worker itself may live on: when Redis is gone for a while, or only the process of the load
    was killed.
    """
    Thread(target=_keep_looking, daemon=True).start()


def _keep_looking() -> None:
    moment = planned = None
    while True:
        try:
            if (setting := load_settings()["load_at"]) != moment:
                # From now on: a moment that passed while the app was off is not made up for
                moment, planned = setting, _next_planned()
            before, planned = planned, start_if_planned(planned)
            # Not in the same look, or the load could be in the queue twice
            if planned == before:
                go_on_if_interrupted()
        except SettingsError as e:
            logger.error(f"No load starts or goes on by itself, as settings.yml cannot be used. {e}")
        except Exception:
            # Whatever it is, such as Redis that is away or a full disk: the next look may work
            logger.exception("Cannot look for a planned or interrupted load, trying again later")
        time.sleep(LOOK_EVERY)


def _next_planned() -> dt.datetime | None:
    try:
        return next_load(load_settings()["load_at"], dt.datetime.now())
    except ValueError as e:
        logger.error(f"No load starts by itself, load_at in settings.yml is wrong: {e}")
        return None


def start_if_planned(planned: dt.datetime | None) -> dt.datetime | None:
    """Puts the planned load in the queue once its moment is there.

    Args:
        planned (dt.datetime | None): When the next one starts, or None if none does.

    Returns:
        dt.datetime | None: When the next one starts after this look. The same as before when it is
            not time yet.
    """
    now = dt.datetime.now()
    if planned is None or now < planned:
        return planned
    if now - planned <= MAX_LATE:
        _start_planned()
    else:
        logger.info(f"The load of {planned} was missed, and waits for the next moment")
    return _next_planned()


def _start_planned() -> None:
    config = load_settings()
    db = ManageDB(file_db=config["db_file"])
    if _is_loading(db):
        logger.info("No load starts by itself, as one is running")
        return
    if not _discogs(config, config["db_file"]).check_user_tokens():
        logger.error("No load starts by itself, as there is no access to Discogs")
        return
    logger.info("Starting the planned load")
    # As when its owner starts it: one that was cut off, or failed, gets all its chances again
    db.set_times_continued(0)
    discogs_etl.delay(state=db.state())


def _is_loading(db: ManageDB) -> bool:
    """Whether a load runs, or waits in this worker."""
    # What this worker has taken from the queue, and is not done with
    if any(request.name == discogs_etl.name for request in list(reserved_requests)):
        return True
    with db.only_load() as is_only:
        # If not, another process is working on it
        return not is_only


def _discogs(config: dict, file_db: str) -> Discogs:
    try:
        currency = chosen_currency(config["currency"])
    except ValueError as e:
        logger.error(f"Prices are in the currency of the account, currency in settings.yml is wrong: {e}")
        currency = None
    return Discogs(
        file_secrets="/data/secrets.yml",
        file_db=file_db,
        consumer_key=config["discogs_consumer_key"],
        consumer_secret=config["discogs_consumer_secret"],
        currency=currency,
    )


def go_on_if_interrupted() -> None:
    """Puts a load that was cut off in the queue again.

    One that ended with an error waits for its owner, or it would run into the same error again.
    """
    config = load_settings()
    db = ManageDB(file_db=config["db_file"])
    if not db.was_interrupted() or _is_loading(db):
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
    5. Tells the owner that it is done, that it has stopped and waits, or that there is no room for it.

    Args:
        self: The Celery task instance.
        state (str | None): What there was when this load was asked for, from `ManageDB.state`. If
            that has changed, another load came first, and this one has nothing left to do.

    Returns:
        dict: `skipped` if there was nothing to do. Otherwise how many records and artists there
            are, whether Wikidata was asked and did not answer everything, and the seconds that it
            took. Not the seconds for a load that went on after a stop, as that took longer.
    """
    config = load_settings()

    db = ManageDB(file_db=config["db_file"])
    try:
        with db.only_load() as is_only:
            if not is_only or state not in (None, db.state()):
                logger.info("Another load is running, or came before this one")
                return {"skipped": True}
            result = _load(self, config, db)
    except NoRoomError as e:
        logger.error(f"The load does not begin. {e}")
        say_no_room(config["ntfy_url"])
        raise
    except Exception:
        # One that goes on by itself is not over yet
        if not db.was_interrupted():
            failure = db.failure() or {}
            say_stopped(config["ntfy_url"], failure.get("record"), failure.get("total"))
        raise
    say_done(config["ntfy_url"], result["records"])
    return result


def _backups(config: dict) -> int | None:
    """How many backups stay. With a mistake in the setting none is removed, as that cannot be made good."""
    try:
        return backups_to_keep(config)
    except ValueError as e:
        logger.error(f"No backup is removed, backups in settings.yml is wrong: {e}")
        return None


def _load(task, config: dict, db: ManageDB) -> dict:
    """Does what `discogs_etl` describes, once it is the only load."""
    continued = db.can_resume()
    if continued:
        logger.info("Going on with the load that did not finish")
    else:
        # First, as a load that finds a copy goes on in it, without making a backup
        db.create_backup(keep=_backups(config))
        db.create_load_copy()
    db.set_failed(False)
    with_wikidata = asks_wikidata(config)
    progress = Progress(task, continued=continued, with_wikidata=with_wikidata)
    progress.step("start")

    try:
        result = _discogs(config, db.path_load).start_ETL(progress, with_wikidata=with_wikidata)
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
                "share": progress.state["share"],
                "with_wikidata": with_wikidata,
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
    progress = Progress(self, with_wikidata=True)
    return TaskSimulator(progress).start() | {"seconds": progress.state["seconds_running"]}

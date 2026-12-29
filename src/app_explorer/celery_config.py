"""The Celery app, with its connection to Redis."""

from celery import Celery

from app_explorer.settings import load_installation

config = load_installation()

celery_app = Celery(
    "main", broker=config["celery_broker_url"], backend=config["celery_result_backend"]
)
celery_app.autodiscover_tasks(["app_explorer.tasks"])

celery_app.conf.update(
    # A page that was asleep still hears how a load ended, and how far one is that waits for Discogs
    result_expires=24 * 60 * 60,
    # A new process for each load: after an internal error DuckDB refuses to open the file again in
    # the process where it happened, so a load could not go on there
    worker_max_tasks_per_child=1,
)


import app_explorer.tasks  # noqa: F401  Importing the module registers its tasks

# Check Redis connection
with celery_app.connection() as connection:
    connection.ensure_connection()
    print("Connected to Redis successfully")

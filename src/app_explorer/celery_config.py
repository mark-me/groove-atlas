from celery import Celery

from app_explorer.settings import load_settings

config = load_settings()

celery_app = Celery(
    "main", broker=config["celery_broker_url"], backend=config["celery_result_backend"]
)
celery_app.autodiscover_tasks(["app_explorer.tasks"])

celery_app.conf.update(
    result_expires=60,
)


import app_explorer.tasks  # Import tasks module to register tasks

# Check Redis connection
with celery_app.connection() as connection:
    connection.ensure_connection()
    print("Connected to Redis successfully")

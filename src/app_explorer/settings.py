"""The settings of the app: config/config.yml, and what the environment says instead."""

import os

import yaml
from dotenv import load_dotenv

# The environment variables that replace a setting in config.yml
FROM_ENVIRONMENT = {
    "GROOVE_ATLAS_URL": "url",
    "GROOVE_ATLAS_PASSWORD": "password",
    "GROOVE_ATLAS_NTFY_URL": "ntfy_url",
    "GROOVE_ATLAS_LOAD_AT": "load_at",
    "GROOVE_ATLAS_CURRENCY": "currency",
    "DISCOGS_CONSUMER_KEY": "discogs_consumer_key",
    "DISCOGS_CONSUMER_SECRET": "discogs_consumer_secret",
}


def load_settings() -> dict:
    """Reads the settings, from the folder the app is started in.

    Returns:
        dict: The settings of config.yml. One that the environment or a file .env gives comes from
            there; REDIS_URL is used for both the broker and the results. Those that only the
            environment has are None when it does not give them.
    """
    load_dotenv(".env")
    with open("config/config.yml") as file:
        settings = yaml.safe_load(file)
    for variable, setting in FROM_ENVIRONMENT.items():
        settings[setting] = os.environ.get(variable) or settings.get(setting)
    if redis_url := os.environ.get("REDIS_URL"):
        settings["celery_broker_url"] = settings["celery_result_backend"] = redis_url
    return settings

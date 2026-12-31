"""The file with the login at Discogs."""

import yaml
import os


class SecretsYAML:
    """Manages secrets stored in a YAML file.

    This class provides methods for reading, writing, and validating secrets
    stored in a YAML file, specific to a given application.
    """
    def __init__(self, file_path: str, app: str, expected_keys: set) -> None:
        """Initializes SecretsYAML with file path, app name, and expected keys.

        Args:
            file_path (str): The path to the YAML file.
            app (str): The name of the application.
            expected_keys (set): A set of expected keys for the application's secrets.
        """
        self._file = file_path
        self.__create_path()
        self._app = app
        self._expected_keys = expected_keys

    def __create_path(self) -> None:
        """Creates the directory path for the secrets file if it doesn't exist."""
        # The web app and the worker start together, so the other can make it at the same moment
        os.makedirs(os.path.dirname(self._file), exist_ok=True)

    def _of_app(self) -> dict | None:
        """What the file has for the app, None when it has nothing or is no YAML."""
        try:
            with open(self._file, "r") as file:
                yaml_data = yaml.safe_load(file)
        except (FileNotFoundError, yaml.YAMLError):
            return None
        found = yaml_data.get(self._app) if isinstance(yaml_data, dict) else None
        return found if isinstance(found, dict) else None

    def write_secrets(self, dict_secrets: dict) -> None:
        """Writes secrets for an app to the YAML file.

        This method writes or updates the secrets for the specified application in the YAML file.
        If the file doesn't exist, it creates a new one. If the app's section doesn't exist,
        it creates it.

        Args:
            dict_secrets (dict): A dictionary containing the secrets to write.
        """
        try:
            with open(self._file, "r") as file:
                yaml_data = yaml.safe_load(file) or {}
        except IOError:
            yaml_data = {}
            with open(self._file, "w") as file:
                pass
        yaml_data[self._app] = dict_secrets
        with open(self._file, "w") as file:
            yaml.safe_dump(yaml_data, file)

    def read_secrets(self) -> dict | None:
        """Reads the secrets for the app from the YAML file.

        Returns:
            dict | None: The app's secrets, or None if the file is not there, or does not have all of them.
        """
        found = self._of_app()
        return found if found and self._expected_keys <= set(found) else None

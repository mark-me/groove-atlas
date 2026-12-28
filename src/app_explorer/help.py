"""Help: the user guide, served within the app under /help/.

The Docker image carries the user guide alone, built by docs-site/build_help.py, so the help belongs
to the version that runs, and works without internet. Without a built help, as when the app runs
from source, it is taken from the documentation site instead.
"""

from pathlib import Path

from flask import Blueprint, redirect, send_from_directory, url_for

blueprint = Blueprint("help", __name__, url_prefix="/help")

ONLINE = "https://mark-me.github.io/groove-atlas/"


@blueprint.get("/", defaults={"path": ""})
@blueprint.get("/<path:path>")
def page(path: str):
    """A page of the help, or a file that it uses.

    Args:
        path: The page, such as `user/exploring/`.
    """
    # The app reads its files from the folder that it is started in
    site = Path.cwd() / "help"
    if not path:
        # The help has no home page of its own: it starts at the user guide
        return redirect(url_for("help.page", path="user/"))
    if not (site / "user" / "index.html").is_file():
        return redirect(ONLINE + path)
    if path.endswith("/"):
        path += "index.html"
    elif (site / path).is_dir():
        # The links of a page are relative to its folder
        return redirect(url_for("help.page", path=path + "/"))
    return send_from_directory(site, path)

# Security Policy

## Supported versions

Only the newest release receives security fixes. If you run an older version, please update before reporting. The Docker image `ghcr.io/mark-me/groove-atlas` of the newest release is rebuilt every Monday, so `:latest` also picks up security fixes for Debian and its packages between releases.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem.

Report it privately through GitHub: on the [Security tab](https://github.com/mark-me/groove-atlas/security) of the repository, choose **Report a vulnerability**, or go straight to <https://github.com/mark-me/groove-atlas/security/advisories/new>. Only the maintainer can read the report. Describe what you found, how to reproduce it and what an attacker could do with it.

This is a one-person project maintained in spare time. You can expect an acknowledgement within a week; a fix follows as soon as possible, and you will be credited in the release notes unless you prefer not to be.

## What is in scope

Groove Atlas is meant to run at home, for one owner. Of particular interest are:

- getting past the password, when one is set;
- leaking the key and secret of the app at Discogs, or the owner's access to Discogs kept in `secrets.yml`;
- a mistake in `settings.yml` that opens the app without its password;
- cross-site scripting, also by text that comes from Discogs;
- a query on the database that the app did not mean to do.

Out of scope are problems that need access to the server or its data folder, and running the app without a password on an open network: everyone who can open it can then see the collection and start a load. The [known issues](https://mark-me.github.io/groove-atlas/project/known-issues/) list what has been found already.

## How the project keeps its dependencies safe

The Python packages the app runs on are scanned with Trivy for known vulnerabilities on every pull request, and weekly; the Docker image is scanned on every pull request, before it is published, and the published image weekly. A high or critical vulnerability with a fix stops the image from being built. The libraries that the pages load from a CDN are checked too. The workflows are checked with zizmor, the code with CodeQL, and the whole history for committed secrets with gitleaks. Dependabot proposes updates.

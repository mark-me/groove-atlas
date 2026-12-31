---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. A fixed issue leaves this page; the fix goes into the [changelog](changelog.md). When each is planned is on the [roadmap](roadmap.md).

**Risk** is how likely the problem is to bite, and how bad it is when it does.

## 💿 Discogs {#discogs}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The terms of the Discogs API do not allow showing data that is more than six hours older than what Discogs has. The app shows what the last load found, and everything cannot be fetched again in that time. Waits for a decision, after asking Discogs | Medium | Discogs could ask to change the app, or withdraw the access of who uses it. Nothing in the app goes wrong by it | [#361](https://github.com/mark-me/groove-atlas/issues/361) |
| Someone who makes records under more than one name counts as more than one person: Will Oldham and Bonnie "Prince" Billy are both in one scene. A load does fetch the names, but the rules for who plays with whom do not use them | Low | A scene, or a song "by others", can be mostly of one person | [#377](https://github.com/mark-me/groove-atlas/issues/377) |

## 🧰 Development {#development}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the script for the user guide's screenshots uses, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet | Low | None for a running Groove Atlas: Pillow is not in the Docker image, and the script does not use `ImageMath` | [#144](https://github.com/mark-me/groove-atlas/issues/144) |
| The log, `log.json` and ten older ones, is written in the folder the app is started in. From a checkout that is between the files of the project | Low | Untidy, nothing else: git and the Docker image leave them out | [#369](https://github.com/mark-me/groove-atlas/issues/369) |

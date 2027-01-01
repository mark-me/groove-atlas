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

## 📺 Television {#television}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| When YouTube refuses to play for a whole connection, as often happens with a VPN, the television stays on a video that does not play and says nothing | Low | No music, and no hint that turning the VPN off helps | [#419](https://github.com/mark-me/groove-atlas/issues/419) |

## 🧰 Development {#development}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the script for the user guide's screenshots uses, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet | Low | None for a running Groove Atlas: Pillow is not in the Docker image, and the script does not use `ImageMath` | [#144](https://github.com/mark-me/groove-atlas/issues/144) |

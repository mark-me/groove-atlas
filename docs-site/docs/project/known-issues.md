---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. A fixed issue leaves this page; the fix goes into the [changelog](changelog.md). When each is planned is on the [roadmap](roadmap.md).

**Risk** is how likely the problem is to bite, and how bad it is when it does.

## 🎤 Artists {#artists}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| **Similar artists** on the page of an artist can show others, or in another order, each time the page is opened: many are equally alike, and nothing decides who goes first | Low | Someone you saw a moment ago can be gone when you come back | [#194](https://github.com/mark-me/groove-atlas/issues/194) |

## 🧰 Development {#development}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the script for the user guide's screenshots uses, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet | Low | None for a running Groove Atlas: Pillow is not in the Docker image, and the script does not use `ImageMath` | [#144](https://github.com/mark-me/groove-atlas/issues/144) |
| `app.py` holds the pages of the collection, and also the settings page, the login at Discogs and the start of a load, which change for other reasons. It also works out what the lists of artists and records show | Low | None for who uses the app; more to read and keep in mind with each change | [#171](https://github.com/mark-me/groove-atlas/issues/171) |
| The grids of covers on **Artists**, **Records**, **Home**, **Figures** and the pages of a record and a person each have a style of their own, which is nearly the same | Low | Small differences between the pages; a change to how covers look has to be made four times | [#195](https://github.com/mark-me/groove-atlas/issues/195) |

---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. A fixed issue leaves this page; the fix goes into the [changelog](changelog.md). When each is planned is on the [roadmap](roadmap.md).

**Risk** is how likely the problem is to bite, and how bad it is when it does.

## 🎤 Artists {#artists}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| How alike two artists are is divided by the wrong number, so it gets lower the more genres and styles they have | Low | **Similar artists** can leave out artists that share nearly every style, when both have many | [#201](https://github.com/mark-me/groove-atlas/issues/201) |

## 🕸️ Connections {#connections}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| "Unknown Artist", as Discogs calls a musician without a name, counts as one person | Low | In **Connections** it can tie artists that have nothing in common, and it can be in the list of **People** | [#204](https://github.com/mark-me/groove-atlas/issues/204) |

## 🧰 Development {#development}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the script for the user guide's screenshots uses, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet | Low | None for a running Groove Atlas: Pillow is not in the Docker image, and the script does not use `ImageMath` | [#144](https://github.com/mark-me/groove-atlas/issues/144) |

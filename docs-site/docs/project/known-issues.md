---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. A fixed issue leaves this page; the fix goes into the [changelog](changelog.md). When each is planned is on the [roadmap](roadmap.md).

**Risk** is how likely the problem is to bite, and how bad it is when it does.

## ⏳ Loading {#loading}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| A load makes tables that no page reads | Low | A little more work and room at each load. What the pages show is right | [Tables](../developer/database.md), [#114](https://github.com/mark-me/groove-atlas/issues/114) |

## 🧰 Development {#development}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Pillow, the package the script for the user guide's screenshots uses, can crash on a crafted image in its `ImageMath` part ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). There is no Pillow release with a fix yet | Low | None for a running Groove Atlas: Pillow is not in the Docker image, and the script does not use `ImageMath` | [#144](https://github.com/mark-me/groove-atlas/issues/144) |

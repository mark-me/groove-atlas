---
icon: lucide/disc-3
---

# Another record from its sleeve

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Planned | [#269](https://github.com/mark-me/groove-atlas/issues/269) | [The look of the app](look.md) · [A collection to wander through](collection-pages.md) |

## Why

**Another one** in **Records** replaces the record of today at once. Nothing says that you went from one record to the next, though the page shows a record that comes out of its sleeve.

## What you see

Choose **Another one**, and the record goes back into its sleeve. The cover changes, and the next record comes out.

## Rules

- **It takes just over half a second**: 0.3 seconds in and 0.3 out. When the app needs longer to answer, the record waits in its sleeve.
- **It starts with the button only**, not when the page opens or when you go back.
- **Who asked their device for less motion** gets the next record at once, as now.
- **On a phone** there is no record next to the cover, so nothing moves there.
- **When the app does not answer**, the record comes out again, and it is still the one of before.
- **The keyboard** stays on the button, so you can go on pressing it.

## Not included

**Artists** and **Discover**: an artist has no sleeve, and an album you miss has no record in it.

## Done when

- [ ] The next record is shown also when the app answers slowly, or not in time for the movement
- [ ] With less motion asked for, and without scripts, the button works as it does now
- [ ] Pressing the button several times in a row never leaves the record in its sleeve

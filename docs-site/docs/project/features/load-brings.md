---
icon: lucide/package-plus
---

# What a new load brings

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../changelog.md#v0240) | Released | [#495](https://github.com/mark-me/groove-atlas/issues/495) | [What is new, after an update](whats-new.md) · [Loading a collection](loading.md) · [Settings in the app](settings.md) · [New after an update, without a load](new-without-a-load.md) |

## Why

After an update [the window with what is new](whats-new.md) says once what needs a load. A load takes hours, so you may well close the window and do it later. From then on nothing reminds you that there is more.

## What you see

On the tab **Loading** of the settings, above **Load now**:

> **A new load brings more**
>
> **v0.22.0**
> Needed for the explorer. The stars are made at the very end of the load, and until then there is no **Fly from here**. The rest works at once.
>
> **v0.19.0**
> Needed for the studios, the special pressings and the pressing plants. The rest works at once.
>
> One load is enough for all of these.

## Rules

- **It is there for each release since your last load that needs a new one**, and only then. The newest is first.
- **The words are those of the [changelog](../changelog.md)**, as in the window.
- **It goes by itself** once a load of the version you run is done. There is no button to close it.
- **A load that stopped does not count.** One that went on after an update counts for the version it began with, as that one fetched a part of it.
- **While a load runs** it is not there, as what it brings is on its way.
- **A load from before v0.24.0** did not keep its version. The app then goes by what is there: with the stars of the explorer, that load was of v0.22.0 or later.
- **Only for a release**, as the window. The app run from its source does not show it.
- **Guests** have no settings, so they do not see it.

## Not included

- **A mark in the menu.** The window leads to the load already.
- **What a load brings that is not of a release**, such as new records.
- **Something that needs the setting for Wikidata**, when that is off. The words of the changelog say that it does.

## How it is built {#how}

- **A load keeps the version that began it** in the table `load_version`, in the copy that it works in. So the pages see it once the load is done.
- **For a load from before v0.24.0** the newest table that came with a release that needed a load tells how old it is. A test checks that each such release has one.
- **The text** comes from the changelog in the image: `load_brings.js` shows the blocks about a load of each release after that of the last load. It reads the changelog with `changelog.js`, as the window with what is new does.

The [developer guide](../../developer/web-app.md#whats-new) has the rest.

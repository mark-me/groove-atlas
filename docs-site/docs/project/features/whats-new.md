---
icon: lucide/gift
---

# What is new, after an update

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../changelog.md#v0240) | Released | [#486](https://github.com/mark-me/groove-atlas/issues/486) | [A password for guests](guests.md) · [About, and a smaller foot](about.md) · [The user guide in the app](help.md) · [Help on the page itself](help-on-the-page.md) · [New after an update, without a load](new-without-a-load.md) |

## Why

After an update the app looks as it did, and says nothing about what came in. Worse, it does not say when something needs a new load. The explorer of v0.22.0 was not to be seen until then, and only the changelog on the web told so.

## What you see

The first time you open a page on a new version, a window lies over it with what is new:

> **New in v0.22.0**
>
> ⚠️ **Load your collection again.** Needed for the explorer. The stars are made at the very end of the load, and until then there is no **Fly from here**. The rest works at once.
> **Go to the load**
>
> Into the universe: a place to travel from your own records to music you do not have.
>
> **Added**
>
> - **The explorer**: go from one of your records to the artists around it, one way at a time. …
> - **The sky** of the explorer: fly from star to star. …
>
> **Got it** · Everything that changed

**Got it** closes it, and it does not come back, on no device. **What is new in it** on **About** opens it again, whenever you like.

## Rules

### Who sees it, and when {#when}

- **Only the owner.** A guest does not see it, and it waits for you when a guest is the first to open the new version. Without a password everybody is the owner, so then whoever comes first sees it.
- **Once for each version, for the whole installation.** The app keeps which version you have seen, and not the browser. So you do not get it again on your phone and on the television.
- **Seen is when you close it**: with **Got it**, the cross, Escape, or by going to the load. Loading the page again without that shows it again.
- **Not at a first installation.** Then all is new, and it would only be in the way.
- **Not in the middle of something**: the explorer and the list for at the turntable do not show it, and the next other page does. It never comes up in a page that is open already.
- **Only for a release.** The app run from its source, and an image to try, do not show it.
- **Going back to an older version** shows nothing, and does not change what you have seen.

### What is in it {#text}

- **The words are those of the [changelog](../changelog.md)**, and are written once.
- **First what you have to do**: the block about a new load, with a button that leads to it, and the update notes.
- **Then** the introduction, and what was added and changed.
- **Everything that changed** opens the changelog in the app at that release, with what was fixed, removed or made safer. It opens in the tab of the guide.
- **A release with only fixes** shows those, or there would be nothing to read.
- **It works without internet.** The changelog comes along in the image, as the user guide does. What is under **Unreleased** is left out.

### When you skipped releases {#skipped}

From v0.20.0 to v0.22.0, for instance:

- **The newest is there as above.** Below it is **Also new since v0.20.0**, with each release in between folded up, the newest first.
- **What needs a load is together at the top**, with a line for each release that needs it. One load is enough for all.
- **The update notes of a release in between** are not folded up, as you may have to do something.
- **At the first update to v0.24.0** the app does not know which version you had. It then shows that release, and a link to all others.

## Not included

- **Looking for a new version.** The app asks nothing of anyone, and it is you who updates.
- **A mark on what is new** on the pages themselves, such as a dot in the menu.
- **Turning it off.** It is one window for each update.
- **Checking whether you did the load.** What waits for one says so on its own page.

## How it is built {#how}

- **The changelog is in the image**: `build_help.py` puts it next to the user guide, without what is under **Unreleased**. Its links to other pages of the project go to the site on the web.
- **The window** is a `<dialog>` in `layout.html`. `whats_new.js` takes the text from that page and divides it. What it shares with the panel of a **?** is in `guide.js`.
- **What was seen** is in `seen.yml` next to the database, as it is no choice of the owner and a load replaces the database. When that file cannot be read or written the window is left out, and the log says why.
- **A first installation** is one without a database when the app starts: the version that runs is then written down at once.
- **Each release in the changelog** has the form that the window reads, which a test checks.

The [developer guide](../../developer/web-app.md) has the rest.

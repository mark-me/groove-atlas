---
icon: lucide/gift
---

# What is new, after an update

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../roadmap.md#v0240) | Done | [#486](https://github.com/mark-me/groove-atlas/issues/486) | [A password for guests](guests.md) · [About, and a smaller foot](about.md) · [The user guide in the app](help.md) · [Help on the page itself](help-on-the-page.md) · [New after an update, without a load](new-without-a-load.md) |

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

## Done when

- [x] The first page that the owner opens on a new version shows what is new in it, and after closing it no page does, also in another browser, checked by a test
- [x] A guest never sees it, and cannot close it for the owner, checked by a test
- [x] A first installation does not show it, and neither does an older version or one without a number, checked by a test
- [x] With releases in between, each of them is there, and what needs a load is together at the top, checked in a browser
- [x] The explorer and the list for at the turntable do not show it, and the next page does, checked by a test
- [x] It loads nothing from outside, and **About** opens the same text, checked by a test
- [x] Without scripts every page works as now, and **About** leads to the changelog in the app
- [x] It can be done with the keyboard and a screen reader, and fits a screen of 360 pixels wide
- [x] The user guide and the developer guide describe it

## How it could be built {#how}

No new load is needed. Best after the first task of [A password for guests](guests.md) ([#479](https://github.com/mark-me/groove-atlas/issues/479)), as that says who is the owner.

- **The changelog in the image**: `build_help.py` copies `project/changelog.md` along, next to `user`, and without **Unreleased**. Its links to `../user/` then work as they are. Those to other pages of the project and to the graphs become addresses of the site on the web. It need not be in the menu of the help. `test_the_help_is_the_user_guide_and_the_changelog_with_its_version` and the design of [the help](help.md) said that there is nothing but the guide, so they change along.
- **The text in the window** comes from that page, as in the panel of a **?**. `help.js` has what is needed: fetching, taking a part out, and making the links whole. Here the part runs to the next heading of level 2, and not to the next one of any level. Move what the two share to a file of its own.
- **Which releases** there are between two versions follows from the headings of level 2 in that page. So the server only gives the version that was seen and the one that runs.
- **What was seen** is in a file of its own next to the database, such as `seen.yml`, written with `write_whole`. Not in `settings.yml`: it is no choice of the owner ([D9](../decisions.md#d9)). Not in the database: a load puts another one in its place.
- **A first installation** is one without a database when the app starts: then the version that runs is written down at once. With a database and without the file it is an update from before v0.24.0.
- **Comparing versions** goes by their three numbers, or v0.9.0 would come after v0.10.0. `whats_new` in `about.py` knows already what a version looks like.
- **A file that cannot be read or written** is no reason for an error on each page: then the window is left out, and the log says why.
- **The window** is a `<dialog>` of `layout.html`, filled and opened by a script of its own, and only there when it has to be shown. The explorer and the turntable have no such window: leave it out there by the name of the address.
- **Closing** sends a POST with the version that was shown. It is an address for the owner only, so it goes on that list. Two devices that close it at once do no harm.
- **The key ++slash++** opens the search. Not while the window is open.
- **The address on About** leads to the page in the app, and the script opens the window instead. Run from source it leads to the web, as now.

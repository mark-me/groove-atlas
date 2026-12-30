---
icon: lucide/panel-top
---

# Settings in tabs

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Planned | [#263](https://github.com/mark-me/groove-atlas/issues/263) | [Settings in the app](settings.md) · [The look of the app](look.md) |

## Why

The settings are six forms and the card of a load below each other. Most visits are for a load; the rest is set once. And the address of the app, without which giving access to Discogs fails, is at the very bottom.

## What you see

Three tabs, below the title:

| Tab | Holds |
| --- | ----- |
| **Loading** | Load now and how far it is, loading by itself, and the message when it is done |
| **Discogs** | The access to your account, the key and secret, the address of the app, and the currency |
| **Password** | Setting, changing and removing it |

## Rules

- **Each tab has an address**: `/config/loading`, `/config/discogs` and `/config/password`. Going back, loading the page again and a link from the guide lead to the right one.
- **Settings in the menu** opens **Loading**, and **Discogs** as long as the app has no access.
- **After saving, and back from Discogs**, you are on the tab where you were.
- **A tab with a problem has a dot**, and says so to a screen reader: a currency that Discogs does not have, a moment to load that cannot be right, or no access. So a tab does not hide it.
- **What was typed and not saved** is gone when you open another tab, as on any other page.
- **The message about old variables in `.env`** is below every tab, as it belongs to none.
- **Without scripts** the tabs are links, and work.
- **Help** opens the part of the guide about the tab.

## Not included

Other settings than there are now, and a tab for the messages: they are only about a load.

## Done when

- [ ] Every setting is on one tab, and saving it leads back there, checked by a test
- [ ] The page opens on **Discogs** without access and on **Loading** with it, checked by a test
- [ ] A problem on another tab can be seen from each tab, checked by a test
- [ ] The old address `/config` works
- [ ] The guide follows the tabs

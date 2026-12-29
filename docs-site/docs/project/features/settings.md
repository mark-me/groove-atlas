---
icon: lucide/sliders-horizontal
---

# Settings in the app

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.7.0](../roadmap.md#v070) | Done | [#133](https://github.com/mark-me/groove-atlas/issues/133) | [Load by itself](scheduled-load.md) · [Say when a load is done](load-message.md) · [Logging in](login.md) · [D9](../decisions.md#d9) |

## Why

Almost every setting is a variable in the environment of the container. To change when a load starts, you edit a file on the server and start the app again. The app has no place to keep a setting that is made on a page.

## What you see

**Settings** has four parts:

| Part | Holds |
| ---- | ----- |
| **Discogs** | The key and secret of the app, the access to your account, and the currency of the prices |
| **Loading** | Load now, and load by itself: off, every week on a day and time, or every month on a day and time. It says when the next load is |
| **Messages** | The address at ntfy, with a button that sends a test message |
| **Access** | The password, and the address of the app |

## Rules

### Where they are kept

- **In one file, outside the container**: `settings.yml` in the data directory, in YAML. An update of the app and a load leave it alone.
- **It can be edited by hand.** The app then uses the change without starting again. Saving on the page writes the whole file, so remarks of your own in it are lost.
- **The file is the only source.** At the first start without the file, the app makes it from the variables in the environment. After that it does not use those any more, and **Settings** names the ones that can be removed.
- **Not in the file** are the address of Redis, the time zone and the version of the app. They belong to the installation, and the first two are needed before the app runs.
- **A file that cannot be read** is left as it is. The app then shows no page but the message that says what is wrong, so a mistake in the file never takes away the password. A name that is not a setting, an empty file and one that is gone count as such a mistake.
- **The file is written whole or not at all**, and only the user that the app runs as can read it.

### What is secret

- **The password** is kept as a hash. One that you write in the file yourself becomes a hash there once the app reads it. Changing or removing it on the page asks for the one of now, and ends every login.
- **A forgotten password** is removed by taking its line out of the file.
- **The key and secret of Discogs and the address at ntfy** are readable in the file, as the app needs them. The page only says that they are set, and does not show them.
- **The access to your Discogs account** stays in `secrets.yml`, with the key it was given to. Another key asks for access again; the old one put back has it still.

### Using them

- **A change works at once**, for the pages and for the worker that loads. A load that runs goes on with the settings it started with.
- **What cannot be right is not saved**, and the page says why, next to the field. It also says so when the app does not answer.
- **Every month** is on day 1 to 28, so that each month has it.
- **The other rules of [loading by itself](scheduled-load.md#rules)** stay: one load at a time, an unfinished one goes on, and a moment that was missed waits for the next.

## Not included

Loading every day, as a load can take hours. A choice of what a load fetches. Settings per person ([D3](../decisions.md#d3)).

## Done when

- [x] An installation that updates keeps its settings, without anything to do, checked by a test
- [x] Every setting of the table can be changed on the page, and works without starting the app again
- [x] A load starts every week or every month, at the moment that was chosen
- [x] No page and no log shows a secret, checked by tests
- [x] A file that cannot be read never opens the app without its password
- [x] The choice for one file is on the page with decisions, and the guide says where the file is and what is in it

---
icon: lucide/lock-keyhole
---

# Logging in

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.2.0](../changelog.md#v020) | Released | [#55](https://github.com/mark-me/groove-atlas/issues/55) | [How it works](../../developer/web-app.md#login) · [Installation](../../user/installation.md) · [D3](../decisions.md#d3) |

## Why

The browser asked for the password in a window of its own. That did not look like the app, asked for a user name that has no meaning, worked badly with password managers, and offered no way to log out.

## What you see

A page with the logo and one field, for the password. After it you are on the page you asked for. **Log out** is in the menu.

## Rules

- **Only with a password set** there is a login; without one, the app is open and the menu has no **Log out**.
- **You stay logged in** for 30 days after your last visit, also when the app restarts. Logging out is for that browser alone.
- **Another password** in the settings ends every login.
- **A wrong password** says so, and nothing more.
- **When the login ends** while a page is open, a search or the progress of a load leads to the login page.

## Not included

User names ([D3](../decisions.md#d3)), a way to get back a forgotten password, as it is in the settings of the installation, and a limit on the number of tries. So take a long password when others can reach the app.

## Done when

- [x] Without being logged in, every page leads to the login page, and after the password to the page that was asked for
- [x] The browser stays logged in after a restart of the app, until you log out or the password changes
- [x] Without a password, nothing changes

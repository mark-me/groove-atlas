---
icon: lucide/bell-ring
---

# Say when a load is done

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.4.0](../roadmap.md#v040) | Planned | [#40](https://github.com/mark-me/groove-atlas/issues/40) | [Loading a collection](loading.md) · [Load by itself](scheduled-load.md) |

## Why

A first load takes hours, and the settings page is the only place that says how it goes. A load that starts by itself could fail for weeks without anyone noticing.

## What you see

A message on your phone when a load is done or has failed, through [ntfy](https://ntfy.sh). You set the address of your topic in the settings of the installation.

## Rules

- **Off by default**: without an address, nothing is sent.
- **The message says** whether the load is done or has failed, and how many records there are. It holds no names, titles or keys, as anyone who knows a topic on the public ntfy can read it.
- **A message that cannot be sent** is logged, and changes nothing about the load.
- **A computer that stops** cannot say so. The message then comes when the load has gone on and is done.

## Not included

Other ways to send a message, such as mail.

## Done when

- [ ] A load that is done and one that fails each send one message
- [ ] Without an address nothing is sent, and a failing message does not stop a load
- [ ] The user guide says how to set it up

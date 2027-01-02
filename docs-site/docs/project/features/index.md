---
icon: lucide/clipboard-list
---

# Functional Design

What each feature does: for a planned one, before it is built; for a released one, the rules the app follows. The [roadmap](../roadmap.md) says when; the issue holds the work.

## 📖 Reading a feature

Each page has a table with the release, the status, the issue and related pages, then:

- **Why**: the problem it solves.
- **What you see**: the feature as its user meets it.
- **Rules**: what it does in each case, including the awkward ones.
- **Not included**: what is left out on purpose.
- **Open questions**: choices still to make. A clash with a [decision](../decisions.md) is named here.
- **Done when**: the checks that say the feature is finished; a released page has none.

Statuses: **Planned**, **In progress**, **In review**, **Done** (on the main branch), **Released** (with the release; the page then describes what was released). **Trial** is for an idea that is being tried outside the app, with a design that grows with it.

## 🌌 What the pictures share {#pictures}

The app shows its collection in pictures of its own, in the style of the logo and the [loading page](loading-page.md). They have these rules in common:

- **What you have** is filled and yellow, **what you do not have** is an open circle, and coral marks what it is about. The difference is never in the colour alone.
- **The list stays**, on the same page, with everything the picture holds: for searching, for a small screen, and for who does not see the picture.
- **Pointing at something** says what it is, and choosing it opens it. Both work with a finger and with the keyboard.
- **Who asked their device for less motion** gets a picture that stands still.
- **Every number comes from the last load.** A picture says so when something is missing in it.

## 📦 Features by release

In the navigation the features are in groups, by the part of the app they belong to. This table has them by release.

| Release | Feature | Status | Issue |
| ------- | ------- | ------ | ----- |
| [v0.8.0](../changelog.md#v080) | [A collection to wander through](collection-pages.md) | Released | [#175](https://github.com/mark-me/groove-atlas/issues/175) |
| [v0.8.0](../changelog.md#v080) | [A new page for a record](record-page.md) | Released | [#177](https://github.com/mark-me/groove-atlas/issues/177) |
| [v0.8.0](../changelog.md#v080) | [Everything an artist made](artist-work.md) | Released | [#179](https://github.com/mark-me/groove-atlas/issues/179) |
| [v0.8.0](../changelog.md#v080) | [A new first page](home-page.md) | Released | [#183](https://github.com/mark-me/groove-atlas/issues/183) |
| [v0.8.0](../changelog.md#v080) | [A new page for a person](person-page.md) | Released | [#184](https://github.com/mark-me/groove-atlas/issues/184) |
| [v0.8.0](../changelog.md#v080) | [The network around one artist](network-page.md) | Released | [#185](https://github.com/mark-me/groove-atlas/issues/185) |
| [v0.9.0](../changelog.md#v090) | [Keep the answers of Discogs](keep-the-answers.md) | Released | [#147](https://github.com/mark-me/groove-atlas/issues/147) |
| [v0.9.0](../changelog.md#v090) | [Details of the albums you miss](album-details.md) | Released | [#148](https://github.com/mark-me/groove-atlas/issues/148) |
| [v0.9.0](../changelog.md#v090) | [A page for an album you miss](album-you-miss.md) | Released | [#151](https://github.com/mark-me/groove-atlas/issues/151) |
| [v0.9.0](../changelog.md#v090) | [Not for me](not-for-me.md) | Released | [#152](https://github.com/mark-me/groove-atlas/issues/152) |
| [v0.9.0](../changelog.md#v090) | [Your wantlist in Discover](wantlist.md) | Released | [#153](https://github.com/mark-me/groove-atlas/issues/153) |
| [v0.9.0](../changelog.md#v090) | [A new page for Discover](discover-page.md) | Released | [#181](https://github.com/mark-me/groove-atlas/issues/181) |
| [v0.10.0](../changelog.md#v0100) | [Close to it](close-to-it.md) | Released | [#205](https://github.com/mark-me/groove-atlas/issues/205) |
| [v0.10.0](../changelog.md#v0100) | [Your collection as a universe](universe.md) | Released | [#202](https://github.com/mark-me/groove-atlas/issues/202) |
| [v0.10.0](../changelog.md#v0100) | [Scenes](scenes.md) | Released | [#206](https://github.com/mark-me/groove-atlas/issues/206) |
| [v0.10.0](../changelog.md#v0100) | [Connections along albums](along-albums.md) | Released | [#216](https://github.com/mark-me/groove-atlas/issues/216) |
| [v0.11.0](../changelog.md#v0110) | [A map of styles](style-map.md) | Released | [#221](https://github.com/mark-me/groove-atlas/issues/221) |
| [v0.11.0](../changelog.md#v0110) | [The career of an artist or a person](career.md) | Released | [#222](https://github.com/mark-me/groove-atlas/issues/222) |
| [v0.11.0](../changelog.md#v0110) | [How the collection grew](growth.md) | Released | [#223](https://github.com/mark-me/groove-atlas/issues/223) |
| [v0.11.0](../changelog.md#v0110) | [What you miss, in your own universe](open-stars.md) | Released | [#224](https://github.com/mark-me/groove-atlas/issues/224) |
| [v0.12.0](../changelog.md#v0120) | [The look of the app](look.md) | Released | [#260](https://github.com/mark-me/groove-atlas/issues/260) |
| [v0.12.0](../changelog.md#v0120) | [Settings in tabs](settings-tabs.md) | Released | [#263](https://github.com/mark-me/groove-atlas/issues/263) |
| [v0.12.0](../changelog.md#v0120) | [Where Connections begins](connections-start.md) | Released | [#264](https://github.com/mark-me/groove-atlas/issues/264) |
| [v0.12.0](../changelog.md#v0120) | [The year of the music and of the pressing](two-years.md) | Released | [#265](https://github.com/mark-me/groove-atlas/issues/265) |
| [v0.12.0](../changelog.md#v0120) | [Another record from its sleeve](sleeve.md) | Released | [#269](https://github.com/mark-me/groove-atlas/issues/269) |
| [v0.12.0](../changelog.md#v0120) | [One place for your collection](collection-menu.md) | Released | [#270](https://github.com/mark-me/groove-atlas/issues/270) |
| [v0.12.0](../changelog.md#v0120) | [One cover for an album](one-cover.md) | Released | [#271](https://github.com/mark-me/groove-atlas/issues/271) |
| [v0.12.0](../changelog.md#v0120) | [Who turns up on records by others](people-explained.md) | Released | [#274](https://github.com/mark-me/groove-atlas/issues/274) |
| [v0.12.0](../changelog.md#v0120) | [Watch on a television](television.md) | Released | [#289](https://github.com/mark-me/groove-atlas/issues/289) |
| [v0.13.0](../changelog.md#v0130) | [Where your music comes from](places.md) | Released | [#306](https://github.com/mark-me/groove-atlas/issues/306) |
| [v0.13.0](../changelog.md#v0130) | [The page of a label](label-page.md) | Released | [#307](https://github.com/mark-me/groove-atlas/issues/307) |
| [v0.13.0](../changelog.md#v0130) | [The people behind the sound and the look](makers.md) | Released | [#314](https://github.com/mark-me/groove-atlas/issues/314) |
| [v0.13.0](../changelog.md#v0130) | [Where the artists of a label come from](label-origins.md) | Released | [#315](https://github.com/mark-me/groove-atlas/issues/315) |
| [v0.13.0](../changelog.md#v0130) | [Help on the page itself](help-on-the-page.md) | Released | [#295](https://github.com/mark-me/groove-atlas/issues/295) |
| [v0.13.0](../changelog.md#v0130) | [When there is nothing to show](nothing-to-show.md) | Released | [#308](https://github.com/mark-me/groove-atlas/issues/308) |
| [v0.14.0](../changelog.md#v0140) | [Nearly complete](nearly-complete.md) | Released | [#317](https://github.com/mark-me/groove-atlas/issues/317) |
| [v0.14.0](../changelog.md#v0140) | [What a label released that you do not have](label-missing.md) | Released | [#318](https://github.com/mark-me/groove-atlas/issues/318) |
| [v0.14.0](../changelog.md#v0140) | [Keep playing](keep-playing.md) | Released | [#319](https://github.com/mark-me/groove-atlas/issues/319) |
| [v0.14.0](../changelog.md#v0140) | [The line-up of a band](line-up.md) | Released | [#320](https://github.com/mark-me/groove-atlas/issues/320) |
| [v0.15.0](../changelog.md#v0150) | [Band families](band-families.md) | Released | [#341](https://github.com/mark-me/groove-atlas/issues/341) |
| [v0.15.0](../changelog.md#v0150) | [An evening of records](an-evening.md) | Released | [#342](https://github.com/mark-me/groove-atlas/issues/342) |
| [v0.15.0](../changelog.md#v0150) | [A record you may have forgotten](forgotten-record.md) | Released | [#343](https://github.com/mark-me/groove-atlas/issues/343) |
| [v0.15.0](../changelog.md#v0150) | [Band members who tie your artists](band-members.md) | Released | [#338](https://github.com/mark-me/groove-atlas/issues/338) |
| [v0.16.0](../changelog.md#v0160) | [In the shop](in-the-shop.md) | Released | [#351](https://github.com/mark-me/groove-atlas/issues/351) |
| [v0.16.0](../changelog.md#v0160) | [Your year in records](year-in-records.md) | Released | [#352](https://github.com/mark-me/groove-atlas/issues/352) |
| [v0.16.0](../changelog.md#v0160) | [Just in](just-in.md) | Released | [#354](https://github.com/mark-me/groove-atlas/issues/354) |
| [v0.16.0](../changelog.md#v0160) | [About, and a smaller foot](about.md) | Released | [#359](https://github.com/mark-me/groove-atlas/issues/359) |
| [v0.17.0](../changelog.md#v0170) | [Records with a birthday](birthdays.md) | Released | [#356](https://github.com/mark-me/groove-atlas/issues/356) |
| [v0.17.0](../changelog.md#v0170) | [The same song by others](same-song.md) | Released | [#365](https://github.com/mark-me/groove-atlas/issues/365) |
| [v0.17.0](../changelog.md#v0170) | [A trip through time](trip.md) | Released | [#366](https://github.com/mark-me/groove-atlas/issues/366) |
| [v0.18.0](../changelog.md#v0180) | [Who plays what](instruments.md) | Released | [#380](https://github.com/mark-me/groove-atlas/issues/380) |
| [v0.18.0](../changelog.md#v0180) | [Duos](duos.md) | Released | [#381](https://github.com/mark-me/groove-atlas/issues/381) |
| [v0.18.0](../changelog.md#v0180) | [How long do you have?](how-long.md) | Released | [#382](https://github.com/mark-me/groove-atlas/issues/382) |
| [v0.19.0](../changelog.md#v0190) | [Where a record was recorded](studios.md) | Released | [#389](https://github.com/mark-me/groove-atlas/issues/389) |
| [v0.19.0](../changelog.md#v0190) | [What is special about your pressing](pressing.md) | Released | [#390](https://github.com/mark-me/groove-atlas/issues/390) |
| [v0.19.0](../changelog.md#v0190) | [The pressing plants](plants.md) | Released | [#391](https://github.com/mark-me/groove-atlas/issues/391) |
| [v0.19.0](../changelog.md#v0190) | [How many backups to keep](backups.md) | Released | [#392](https://github.com/mark-me/groove-atlas/issues/392) |
| [v0.20.0](../changelog.md#v0200) | [Search from every page](search-everywhere.md) | Released | [#397](https://github.com/mark-me/groove-atlas/issues/397) |
| [v0.20.0](../changelog.md#v0200) | [Did you know?](did-you-know.md) | Released | [#398](https://github.com/mark-me/groove-atlas/issues/398) |
| [v0.20.0](../changelog.md#v0200) | [The menu gets a part for playing](play.md) | Released | [#399](https://github.com/mark-me/groove-atlas/issues/399) |
| [v0.20.0](../changelog.md#v0200) | [Guess the record](guess-the-record.md) | Released | [#400](https://github.com/mark-me/groove-atlas/issues/400) |
| [v0.21.0](../changelog.md#v0210) | [Sets, and the turntable](sets.md) | Released | [#428](https://github.com/mark-me/groove-atlas/issues/428) |
| [v0.21.0](../changelog.md#v0210) | [One record, one chance](one-record.md) | Released | [#437](https://github.com/mark-me/groove-atlas/issues/437) |
| [v0.21.0](../changelog.md#v0210) | [White spots](white-spots.md) | Released | [#438](https://github.com/mark-me/groove-atlas/issues/438) |
| [v0.21.0](../changelog.md#v0210) | [Guess the record: who plays what](guess-roles.md) | Released | [#440](https://github.com/mark-me/groove-atlas/issues/440) |
| [v0.22.0](../changelog.md#v0220) | [Explore from your own records](explorer.md) | Released | [#432](https://github.com/mark-me/groove-atlas/issues/432) |
| [v0.23.0](../changelog.md#v0230) | [The road travelled](road-travelled.md) | Released | [#433](https://github.com/mark-me/groove-atlas/issues/433) |
| [v0.24.0](../changelog.md#v0240) | [A password for guests](guests.md) | Released | [#478](https://github.com/mark-me/groove-atlas/issues/478) |
| [v0.24.0](../changelog.md#v0240) | [What is new, after an update](whats-new.md) | Released | [#486](https://github.com/mark-me/groove-atlas/issues/486) |
| [v0.24.0](../changelog.md#v0240) | [What a new load brings](load-brings.md) | Released | [#495](https://github.com/mark-me/groove-atlas/issues/495) |
| [v0.25.0](../changelog.md#v0250) | [Ways to who you have, and to who you do not](whose-ways.md) | Released | [#497](https://github.com/mark-me/groove-atlas/issues/497) |
| [v0.25.0](../changelog.md#v0250) | [Which ways?](which-ways.md) | Released | [#498](https://github.com/mark-me/groove-atlas/issues/498) |
| [v0.25.0](../changelog.md#v0250) | [Songs that others have too](shared-songs.md) | Released | [#507](https://github.com/mark-me/groove-atlas/issues/507) |
| [v0.25.0](../changelog.md#v0250) | [What a journey brought](journey-brought.md) | Released | [#499](https://github.com/mark-me/groove-atlas/issues/499) |
| [v0.25.0](../changelog.md#v0250) | [A page of their own for the galaxies](galaxies-page.md) | Released | [#500](https://github.com/mark-me/groove-atlas/issues/500) |
| [v0.25.0](../changelog.md#v0250) | [The explorer in the menu](explorer-tab.md) | Released | [#503](https://github.com/mark-me/groove-atlas/issues/503) |
| [v0.25.0](../changelog.md#v0250) | [Galactic Groove, the name of the explorer](galactic-groove.md) | Released | [#509](https://github.com/mark-me/groove-atlas/issues/509) |
| [v0.25.0](../changelog.md#v0250) | [Better words on the way](better-words.md) | Released | [#515](https://github.com/mark-me/groove-atlas/issues/515) |
| [v0.26.0](../roadmap.md#v0260) | [Who wrote your music](writers.md) | Planned | [#455](https://github.com/mark-me/groove-atlas/issues/455) |
| [v0.26.0](../roadmap.md#v0260) | [Which side?](which-side.md) | Planned | [#456](https://github.com/mark-me/groove-atlas/issues/456) |
| [v0.26.0](../roadmap.md#v0260) | [Who plays on this side](on-this-side.md) | Planned | [#457](https://github.com/mark-me/groove-atlas/issues/457) |
| [v0.26.0](../roadmap.md#v0260) | [New after an update, without a load](new-without-a-load.md) | Planned | [#470](https://github.com/mark-me/groove-atlas/issues/470) |
| [v0.26.0](../roadmap.md#v0260) | [Fewer questions to Discogs](fewer-questions.md) | Planned | [#471](https://github.com/mark-me/groove-atlas/issues/471) |
| [v0.26.0](../roadmap.md#v0260) | [Help that knows where you are](help-where-you-are.md) | Planned | [#473](https://github.com/mark-me/groove-atlas/issues/473) |
| [v0.26.0](../roadmap.md#v0260) | [Quiz: how good is your score](quiz.md) | Planned | [#475](https://github.com/mark-me/groove-atlas/issues/475) |
| [v0.7.0](../changelog.md#v070) | [A menu that follows your questions](find-your-way.md) | Released | [#130](https://github.com/mark-me/groove-atlas/issues/130) |
| [v0.7.0](../changelog.md#v070) | [The page of an artist in parts](artist-page-in-parts.md) | Released | [#131](https://github.com/mark-me/groove-atlas/issues/131) |
| [v0.7.0](../changelog.md#v070) | [A guide that follows the app](guide-that-follows.md) | Released | [#132](https://github.com/mark-me/groove-atlas/issues/132) |
| [v0.7.0](../changelog.md#v070) | [Settings in the app](settings.md) | Released | [#133](https://github.com/mark-me/groove-atlas/issues/133) |
| [v0.6.0](../changelog.md#v060) | [What the collection is worth](collection-value.md) | Released | [#44](https://github.com/mark-me/groove-atlas/issues/44) |
| [v0.6.0](../changelog.md#v060) | [Rare and wanted](rare-and-wanted.md) | Released | [#45](https://github.com/mark-me/groove-atlas/issues/45) |
| [v0.6.0](../changelog.md#v060) | [Discover as a radar](discover-radar.md) | Released | [#102](https://github.com/mark-me/groove-atlas/issues/102) |
| [v0.5.0](../changelog.md#v050) | [Your collection as a starry sky](starry-sky.md) | Released | [#101](https://github.com/mark-me/groove-atlas/issues/101) |
| [v0.5.0](../changelog.md#v050) | [A new page for an artist](artist-page.md) | Released | [#105](https://github.com/mark-me/groove-atlas/issues/105) |
| [v0.5.0](../changelog.md#v050) | [An artist as a solar system](solar-system.md) | Released | [#98](https://github.com/mark-me/groove-atlas/issues/98) |
| [v0.5.0](../changelog.md#v050) | [The work of an artist at a glance](work-at-a-glance.md) | Released | [#99](https://github.com/mark-me/groove-atlas/issues/99) |
| [v0.5.0](../changelog.md#v050) | [Musicians as tracks on a tape](musicians-as-tracks.md) | Released | [#100](https://github.com/mark-me/groove-atlas/issues/100) |
| [v0.5.0](../changelog.md#v050) | [Through the years](through-the-years.md) | Released | [#43](https://github.com/mark-me/groove-atlas/issues/43) |
| [v0.5.0](../changelog.md#v050) | [Pictures of the people on your records](people-pictures.md) | Released | [#95](https://github.com/mark-me/groove-atlas/issues/95) |
| [v0.4.0](../changelog.md#v040) | [Say when a load is done](load-message.md) | Released | [#40](https://github.com/mark-me/groove-atlas/issues/40) |
| [v0.4.0](../changelog.md#v040) | [Refresh the releases of an artist](refresh-artists.md) | Released | [#41](https://github.com/mark-me/groove-atlas/issues/41) |
| [v0.4.0](../changelog.md#v040) | [Load by itself](scheduled-load.md) | Released | [#42](https://github.com/mark-me/groove-atlas/issues/42) |
| [v0.3.0](../changelog.md#v030) | [The best known you do not have](best-known.md) | Released | [#37](https://github.com/mark-me/groove-atlas/issues/37) |
| [v0.3.0](../changelog.md#v030) | [Also appears on](also-appears-on.md) | Released | [#38](https://github.com/mark-me/groove-atlas/issues/38) |
| [v0.3.0](../changelog.md#v030) | [The people behind your records](people.md) | Released | [#39](https://github.com/mark-me/groove-atlas/issues/39) |
| [v0.2.0](../changelog.md#v020) | [The loading page](loading-page.md) | Released | [#59](https://github.com/mark-me/groove-atlas/issues/59) |
| [v0.2.0](../changelog.md#v020) | [Logging in](login.md) | Released | [#55](https://github.com/mark-me/groove-atlas/issues/55) |
| [v0.2.0](../changelog.md#v020) | [The user guide in the app](help.md) | Released | [#21](https://github.com/mark-me/groove-atlas/issues/21) |
| [v0.2.0](../changelog.md#v020) | [The menu and the foot](menu.md) | Released | [#30](https://github.com/mark-me/groove-atlas/issues/30) |
| [v0.1.0](../changelog.md#v010) | [Loading a collection](loading.md) | Released | — |
| [v0.1.0](../changelog.md#v010) | [Artists](artists.md) | Released | — |
| [v0.1.0](../changelog.md#v010) | [Not in your collection](not-in-your-collection.md) | Released | — |
| [v0.1.0](../changelog.md#v010) | [Records](records.md) | Released | — |
| [v0.1.0](../changelog.md#v010) | [Connections](connections.md) | Released | — |

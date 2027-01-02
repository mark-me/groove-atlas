---
icon: lucide/app-window
---

# Web App

The Flask app is in `src/app_explorer/app.py`, with the routes of the collection. Some parts have a module of their own, each a blueprint, such as `about.py` for [About and the line of Discogs](#discogs), `settings_page.py` for the [settings](#settings), the access to Discogs and the load, `login.py` for the [login](#login), and `help.py` for the [help](#help). A route reads the address and gives the answer; what the page shows is worked out in [`analytics/`](#queries).

Its pages are Jinja templates with Bootstrap; the search fields use HTMX. Bootstrap, HTMX and Font Awesome come from a CDN, each in a [fixed version](checks.md#cdn).

## 🛣️ Routes

| Route | Does |
| ----- | ---- |
| `/`, `/home` | Home page with the search and the cards of today, or `/config` when there is no database. `q=` shows what has that text in its name, in place of the rest, and with `kind=` all of one kind, such as `songs`. `another=<id_release>` gives another record that may be forgotten than this one, and `find=<key>` another sentence under **Did you know?** An address with what `/galaxies` takes leads there |
| `/galaxies` | The albums as stars in galaxies. `galaxy=` opens one, `album=` shows the card of an album, `artist=` lights up a name. `missed=` shows the card of an album you miss, such as `master-123`. `until=` shows how the collection grew, by that year |
| `/universe_artists` | HTMX: the names to choose from while you type who to light up |
| `/home_search` | HTMX: what has `q=` in its name, twelve of each kind, for the home page. Nothing without a text |
| `/search` | HTMX: the same, four of each kind, for the search over every page |
| `/artists` | One artist of today, the tuner, and the artists of the station. `genre=` and `style=` choose the station, `q=` searches in its place, `shown=` is how many to show, and `another=<id_artist>` opens with one at random that is not this one |
| `/artists_search`, `/artists_more` | HTMX: what `q=` finds; the last 24 of `shown=`, to add to the list |
| `/artist/<id_artist>` | One artist. `work=have` or `work=miss` chooses what to show of their work, and `shown=` how many that are missed. `genre=` and `style=` are the station they were chosen on, for the way back. The page still has the ids of the parts and tabs from before v0.8.0, for old links |
| `/collection_items`, `/collection_items_search`, `/collection_items_more` | The same for records |
| `/artists_all`, `/collection_items_all` | Lead to the two pages, for old links |
| `/collection_item/<id_release>` | One record. `genre` and `style` are the station it was chosen on, for the way back |
| `/collection_item/<id_release>/videos` | The videos of one record as JSON, in the order that the television plays them |
| `/label/<id_label>` | A label with the albums of the collection on it, who made them, where its artists come from (`Places.of_label`) and the labels near it. Not found for what is no label at Discogs, or has nothing in the collection. With POST and `missing=show` it is to show what the owner misses of it, and with anything else to stop that |
| `/album/<type>/<id_album>` | One album that is missing. `type` is `master`, or `release` for what came out in one version only. Leads to the record when that is in the collection by now, and to Discogs when there are no details of it |
| `/album/<type>/<id_album>/hide`, `/bring_back` | A POST that hides an album, or brings it back. Answers with JSON: `problem` says what went wrong |
| `/discover` | What is missing over all artists, the best known first. `decade=` (such as 1970) and `genre=` narrow it, `all=1` gives more than three per artist, `wantlist=only` or `without` goes by the wantlist, and `shown=` is how many covers there are. It opens with the album of today, with the one in `worth=` (such as `master-202`), or with `another=` one at random that is not this one |
| `/discover_more` | The last step of the covers of `/discover`, with the same query, for HTMX to add to them |
| `/evening` | An evening of records, `from=<id_artist>` and `to=<id_artist>`, or the one of today. `from_q=` and `to_q=` are names, and lead to the address with the ids |
| `/how_long` | Three records at random that fit the `time=`: `side`, `30`, `45`, `60` or `75`. `without=` has the releases to leave out, with a `-` between them |
| `/guess` | Guess the record. `kind=cover` or `both`, `game=` the number of the game, `number=` the question, `step=` how many times the cover was made sharper, `answer=` the place of the answer, and `points=` those before it. Without `game=` a new one begins |
| `/sets` | The sets, the one that changed last first. With POST a new one |
| `/set/<id_set>`, `/set/<id_set>/turntable` | One set, and the same for next to the turntable |
| `/set/<id_set>/about`, `move`, `take_out`, `delete` | A POST that changes a set, and answers with its page as it is then. `about` takes `name`, `starts` or `others`, the others the `key` of a track, and `move` the place to go `to` |
| `/set/<id_set>/between/<key>` | HTMX: records that are tied to this track and to the one before |
| `/set_find` | HTMX: your tracks and records with `q=`, for `set=` |
| `/set_track` | HTMX: the window to choose a track of a record, by `type=` and `id=`, for a `set=`, `before=` a track or `instead_of=` one. With POST it puts the track at `place=` in the set, and `allow=1` lets in one that is not yours |
| `/in_the_shop` | Whether you have a record, `q=`, and the albums to look for. `mine=1` leaves out what is only on the wantlist |
| `/connections` | The network around `artist=<id_artist>`, or around the artist with the most ties, with other ways in. `another=<id_artist>` leads to a well connected one at random that is not this one. `to=<id_artist>` asks for the way to another artist, and `ties=` limits the kinds of tie, with commas between them. `q=` and `to_q=` take a name instead of an id |
| `/people` | Who is on several records by others. `q=` narrows it to a text in the name, `page=` gives the next ones |
| `/instruments`, `/instrument/<key>` | The instruments on a stage and as a list, and the page of one with who plays it: the first players, or with `page=` all of them. `instruments.py` has which there are and what Discogs calls them; what is not on that list is left out |
| `/duos` | Who played together for several artists: the first ones, or with `page=` all of them. The other pages of **People** lead to it when there are five or more |
| `/scenes`, `/scene/<id>` | The scenes, and one of them by the id of its first person. That of another one in it leads there; of someone who is in none it says that the scene is gone |
| `/trip` | The trip through time, with `year=` for another year than the one the owner is in, and `another=` for so many records on in it. A POST keeps the year |
| `/songs`, `/song/<key>` | The songs by more than one artist, with `q=` for a part of a title, and the page of one. The key is its title, with who wrote it when there is another song with that title |
| `/families`, `/family/<id>` | The same for the band families, by the id of the first artist. `who=` is who is chosen on the map. Without a scene, `/scenes` leads to `/families` |
| `/styles` | The map of styles. `style=` is the one that is chosen, with below the map what ties it to its family |
| `/places` | The map of where the artists come from, when that is [turned on](../user/settings.md#places). The script `places.js` goes by `place=`, the number of a place at Wikidata, and by the layer in the address. Below it are the studios with several albums: the first, or with `studios=all` all of them. Then come the pressing plants through the years: the first, or with `plants=all` all of them |
| `/studio/<id>` | A studio or a hall, by its number as a label at Discogs, with the albums that were recorded and only mixed there |
| `/plant/<id>` | A pressing plant, by its number as a label at Discogs, with the records it made by the year of the pressing |
| `/person/<id_artist>` | Someone on the records, or a redirect to `/artist/<id_artist>` when they have that page |
| `/figures` | How many records are from each year, and were added in each. `music=` shows the records with music from a year, 0 for those without one; `added=` those added in a year |
| `/figures/year/<year>` | What a year brought. Not found for a year in which the collection was being entered, or one that is still to come |
| `/figures/value` | What the collection is worth at each load, and what changed the prices. `since=` is the period, `by=` what to divide the change by, and `group=` the one of those to show the records of. `/figures` with one of these leads here |
| `/figures/rare` | The records that many people want and few have, and the special pressings: those of the kind in `pressing=`, the first or with `all=1` all of them |
| `/config/loading`, `/config/discogs`, `/config/password` | A tab of the [settings](#settings); the first also starts a load and shows how far it is. `/config` opens the one for Discogs as long as the app has no access, and else the one for loading |
| `/config/<part>` | POST: saves one form of the settings |
| `/config/try_message` | POST: sends a test message |
| `/discogs_access` | Leads to Discogs, to give the app access |
| `/receive-token` | Where Discogs sends the user back with a verifier |
| `/discogs_etl` | With POST: starts a load, or returns the id of the one that runs. Without room for a load, the `problem` |
| `/simulate_etl` | With POST: starts a fake load |
| `/task_etl_id` | The id of the running load |
| `/check_task/<task_id>` | Its state and progress, or the `problem` for which it did not begin |
| `/manifest.json`, `/service-worker.js`, `/offline.html` | Installing as an app, and the offline page |
| `/about` | What the app is, when the last load was, where the data is from and what leaves the computer. It works without a collection |
| `/help/`, and what is under it | The [help](#help) |
| `/seen` | With POST: keeps that the owner has closed the window with [what is new](#whats-new) |
| `/login`, `/logout` | Logging in with the password, and with POST out again |

Before each request, the app checks the [login](#login) when there is a password, and sends the pages of the collection to `/config` as long as there is no database.

It refuses a POST without the header `X-Groove-Atlas`, which the app's own script sends. A browser does not let a page elsewhere send it, so such a page cannot start a load. A new form or script that sends a POST needs the header too.

The service worker keeps only the offline page, not the pages themselves: those would show an old collection after a load.

## 🧭 The menu {#menu}

`app_explorer/navigation.py` says which parts the menu has, which tabs each part has, and which pages belong to a tab. `layout.html` makes the menu and the tabs from it, and marks where the page is. A new page of the collection gets its place there, and then also leads to the settings as long as there is no collection; `tests/test_navigation.py` fails for one without. `tabs_of` in `app.py` leaves out a tab that has nothing to show, by `TABS_WITH`.

## 🔗 What Discogs asks for {#discogs}

The terms of the API of Discogs ask for a line with the data, with a link to where that is, and for a notice in plain sight. `tests/test_discogs_notice.py` checks both, on every page.

- **Below what a page shows**, `layout.html` has the line by itself, with the address of `data_at` in `about.py`. A new page of the menu gets it without doing anything. A page that has nothing to show leaves it out with an empty block `provided`.
- **A page about one thing** has it near the top, with the address of that thing: `provided` in `macro_cards.html`. It is named in `OF_ONE_THING` in `about.py`.
- **The notice** is on `/about`, in the README and at the foot of every page of these docs.

Something new that a page gets from elsewhere, or that a load asks of others, belongs under **What leaves your computer** in `about.html`.

## 🎨 The look {#look}

`static/css/style.css` comes after Bootstrap and gives it the [look of the app](../project/features/look.md). A new page takes what is there, and sets no colours of its own:

| Class | For |
| ----- | --- |
| `pill` | A button, or a link that looks like one |
| `pill is-main` | The main button, one in a form or at the top of a page |
| `pill is-on` | The choice that is on, in a row of them (`pills`) |
| `card`, `alert` | A panel, a message |
| `badge is-yours` | What says that something is yours |

`tests/test_look.py` fails for a template with a button of Bootstrap, and for colours that are too close to each other.

## 🔐 Logging in {#login}

`app_explorer/login.py` closes every address when there is a password. Open are only the login page and what it and the installed app need: `static`, the manifest, the service worker and the offline page. A page leads to `/login`; what a script asks for gets a 401, after which the script loads its page again.

When `settings.yml` [cannot be used](configuration.md#owner), nobody knows whether there is a password. Every address then gives a 503 that says what is wrong with the file, and nothing else.

A login is a signed cookie, `groove_atlas`, that stays for 30 days after the last visit. It is made from the hash of the password in `settings.yml`, so another password ends every login with the one before. The key that signs it is in `session.key`, next to the database; without that file everyone has to log in again, and a new one is made. With HTTPS, also in front of a proxy that sends `X-Forwarded-Proto`, the browser sends the cookie only that way.

### 👋 Guests {#guests}

With a `guest_password` in the settings there is a second password, on the same login page. Which of the two someone gave decides what they can do. `is_guest()` says who asks, also in the templates. Without any password everybody is the owner.

`login.py` has the lists, by the name of the function of each address:

| List | What is on it |
| ---- | ------------- |
| `FOR_GUESTS` | What a guest may open |
| `CHANGED_BY_GUESTS` | Of those, what they may also send something to with POST |
| `FOR_THE_OWNER` | What is for the owner alone. The app does not read it: it is there so that each address is on a list |

- **A new address needs a place on a list.** On none it is closed to guests, and `tests/test_guests.py` fails.
- **What is refused** gives a page that says so, or for a script a 403 with a `problem`. It is no 401, as the script would then load its page again, without end.
- **Leave out of a page what a guest would be refused**: `may_open("name")` for a link or a button to an address, and `is_guest()` for the rest, such as a price. The same test follows the links of all pages as a guest, and fails at one that leads to what is closed.
- **A journey, a course and a trip** are in two files each: that of the owner, and one of all guests, such as `journey-guests.yml`. `of_each` in `choices.py` makes both. The functions that read and write them want to know which (`guests`), and the page tells them with `is_guest()`, as they also have to work where nobody is logged in. What `keep` holds never depends on who looks.
- **A set that a guest made** has `guests: true` in `sets.yml`. Each function of `sets.py` that changes one is told whether a guest does it, and raises `NotYoursError` for a set of the owner, while the file is locked. The page answers that with a 403. A version from before v0.24.0 does not know the field and leaves it out at the next change, and the sets are then all of the owner.
- **No page is kept by the browser** as soon as there is a password for guests. Each answer then has `Cache-Control: no-store`, and HTMX keeps no pages either. Otherwise going back could show a guest a page of the owner.

## ⚙️ The settings {#settings}

Each form of the settings page is a template in `templates/settings/`, and a function of the same name in `app_explorer/settings_form.py` that reads it. The function gives what changes, or why it cannot be saved, per field. `TABS` in `settings_page.py` says which forms are on which tab. HTMX sends the form to `/config/<part>` and puts the answer, the same form, in its place.

- **`problems`** in `settings_page.py` gives what needs attention, for the dot on a tab. An answer to a form has the row of tabs too, so the dot goes when the problem is solved.
- **A secret never goes to the page**, not even one that was typed and refused. `shown` in `settings_form.py` says what the page gets.
- **`save_settings`** in `settings.py` writes the file. Another password of the owner ends their logins, and another key asks for access again, so after those the page opens anew.
- **`static/settings.js`** says so when a form got no answer, or an error: HTMX by itself then leaves the page as it is.
- **A field or button never has the name of something a form has**, such as `remove`: the browser would then give the field instead, and HTMX cannot replace the form.

## ❓ The help {#help}

The help is the user guide, from `docs-site/docs/user/`, and the [changelog](#whats-new). The image carries it in the folder `help`, built by `docs-site/build_help.py`, so it belongs to the version that runs and needs no internet. The script leaves out what would load something from outside, and fails when a page still does. `app_explorer/help.py` serves it.

**Help** in the menu opens the guide at the screen you are on: `GUIDE` in `app_explorer/navigation.py` has the page and the heading for each. A new screen needs a line there; `tests/test_guide.py` checks that each has one, and that the heading exists.

A **?** at a part of a page shows the text about that part on the page itself. `HELP` in the same module has them all, with the heading or the point of a list they are about, and `what` in `macro_help.html` puts one on a page. `static/help.js` fetches the page of the guide with `guide.js`, takes out that text without its pictures, and shows it in the panel of `layout.html`. When that fails, the **?** opens the guide, as the link it is.

- **Of a heading** the panel shows the text up to the next heading, whatever its level. So a long part has a heading further on, and what comes before it reads well by itself.
- **A point of a list** gets its address on its first words: `**Close to it**{ #close }`.
- **At most 150 words**, and each part is on a page: `tests/test_help_panel.py` checks both. `tests/test_docs.py` checks that the addresses are in the built help.

Run from source, the app has no such folder, and sends the reader to this site. To see the help in the app, build it:

```bash
cd docs-site
uv run python build_help.py --strict
```

### 🎁 What is new {#whats-new}

After an update the first page shows a window with what is new, from the changelog in the help. `build_help.py` leaves out what is under **Unreleased** there, and has links to pages that the help does not have lead to the web.

- **`app_explorer/whats_new.py`** says whether there is something new: when the version that runs is a release, and newer than the one in `seen.yml`, next to the database. `for_page` leaves the window out for a guest, in the explorer and at the turntable. `POST /seen` keeps that it was closed.
- **A first installation** is one without a database when the app starts. It gets its version in `seen.yml` at once.
- **`static/whats_new.js`** fills the window, and opens it. `static/changelog.js` reads the changelog for it, by the form of the changelog: a heading of level 2 with the version, the line **Release** with the date below it, the block with the title "Load your collection again", and the headings **Update notes**, **Added** and **Changed**. `tests/test_whats_new.py` checks that each release has that form.
- **What a new load brings**, on the tab **Loading**, comes from the same changelog: `static/load_brings.js` shows the blocks about a load of the versions after that of the last load. `app_explorer/load_version.py` knows that one: a load keeps it in `load_version`, and for a load from before v0.24.0 the tables tell it.
- **When `seen.yml` cannot be read or written**, there is no window, as it would come back on every page. The log says so once.

To see it run from source, build the help, and start the app with a version in `APP_VERSION` that the changelog has.

### Pictures that play {#pictures}

The pages of [The Lines Between Your Records](../graphs/index.md) have pictures that change in steps. `docs-site/graph_scenes.py` makes what they show, on six real albums and on made-up collections, with igraph where a method decides and `alike.py` of the app where it weighs, so a picture shows what the method does and not what someone drew. Its result, `docs/graphs/play/scenes.js`, is committed. `play.js` in that folder draws it, and nothing comes from outside. To change a picture, change the script and run it:

```bash
uv run python docs-site/graph_scenes.py
```

A page shows one with `<div class="graph-play" data-scene="groups"></div>`. The text around it has to do without: who has scripts off sees no picture.

### Screenshots in the user guide {#screenshots}

`docs-site/screenshots.py` makes them, from the app, in a browser without a window. Run it by hand when a screen changes, and before each release:

```bash
uv run --group screenshots playwright install chromium   # Once
uv run --group screenshots python docs-site/screenshots.py                              # Prices, settings
uv run --group screenshots python docs-site/screenshots.py --collection collection.db   # The rest
```

- **Without `--collection`** it answers as Discogs would, with a made-up collection and drawn covers, and loads that. It makes the screens that are not in `OWN`.
- **With `--collection`** it makes those in `OWN`, from a copy of the database of a real collection. The database itself is only read, and Discogs is asked for nothing but the pictures. The browser gets those blurred, so a sharp one cannot end up in a screenshot ([D10](../project/decisions.md#d10)). The addresses in `OWN` are of records in the owner's collection.
- **It needs** the internet, for Bootstrap, but no Redis or account at Discogs.
- **A new one** gets a line in `SCREENS`, and a place in the guide, written as the others there.
- **One of them** again: `--only <name>`. Without a real collection, this also makes one of `OWN` with the made-up one, to see how it looks.

They come along with the help, so together they stay below 2.5 MB. `tests/test_screenshots.py` checks that, and that each one is made by the script, kept and shown.

## 🔎 Queries {#queries}

The routes get their data from the classes in `analytics/`: `Artists`, `Around`, `Release`, `Album`, `Discover`, `People`, `Network`, `Tuner` and `Today`. Each extends `DBStorage`, runs SQL and returns dictionaries. `_add_nested_information` adds the lists that belong to an artist or a record, such as its formats and genres, with one query per kind. Text from the user goes into a query as a parameter of `read_sql`, never into the SQL itself.

Which records are the same album is in `app_explorer/missing.py` too: `SQL_ALBUM`, and `SQL_PRESSINGS`, which adds the pressing that was added first (`id_first`). `SQL_ALBUMS` in `analytics/artists.py` has a row per album, under the id of that pressing, with how many pressings and copies there are. A page that shows an album once reads that, or `Tuner.records` or the credits of `People`, which put the pressings together in the same way. The macro `several` says it below a cover, and the style sheet draws the second edge around what has it. The pages about the thing itself, such as **Value**, read `collection_items`. `Release.pressings` gives the page of a record the other pressings, and `names_of` tells them apart.

What counts as having a release is in one place, `SQL_OWNED` in `app_explorer/missing.py`, for the lists on an artist's page and for `sql_missing`. That is what is missing over all artists, for `Discover` and for the load, which fetches [the details](discogs-etl.md#albums) of a part of it. `add_addresses` in the same file says of each release whether it has a page, and the macro `to_missed` makes the link: to that page, or else to Discogs.

The labels of which the owner wants to see what they miss are in `labels.yml`, by `app_explorer/label_choice.py`. `label_missing` in `analytics/label_missing.py` gives that part of the page, and `missing_of_label` in `app_explorer/missing.py` the albums, for the load too. An album that is only on such a label has a page as well: `Album` takes its title and artists from `label_album`. Reading and writing the file is what it shares with `hidden.yml`, in `app_explorer/choices.py`.

What the owner has hidden is in `hidden.yml`, next to the database, as a load replaces that. `app_explorer/hidden.py` reads and writes it, and keeps what it read until the file changes. `sql_missing` and the lists of an artist leave it out, so the load does not ask for its details either. `static/hidden.js` sends the choice, and then puts the part of the page with `data-missed` in anew. The album that **Discover** opens with has a `data-worth`, which it asks for again, so hiding another one leaves it there.

The year the owner is in on the trip through time is in `trip.yml`, by `app_explorer/trip.py`. A link to a year works without a script; with it, htmx sends a POST that keeps the year, as a form by itself cannot send the header the app asks for.

The albums to look for in a shop are in `shopping.yml` in the same way, by `app_explorer/shopping.py`. Both are an `AlbumChoices` of `choices.py`. The button is the macro `look_for_it`, for every place that has `not_for_me`, and `hidden.js` sends the choice. On the page itself (`data-shop`) the list is shown anew. Elsewhere only the buttons of that album change.

`Shop` in `analytics/shop.py` answers whether you have a record. `everything` makes what there is to search: what you have, and what you miss as a table of Polars, with each text without capitals, accents and signs (`fold`). `keep` keeps it until the next load. A real collection of 1,483 records misses 180,000 albums. Making it takes about two seconds there and 55 MB of memory, and an answer after that about a tenth of a second. A search in DuckDB took 0.7 seconds on one core, for each letter. `to_look_for` gives the list, and `in_the_bins` where a shop has an artist.

`People` reads the credits when a page asks for them, with the rules of `app_explorer/roles.py`, so a change of those needs no load there.

The text about an artist is in the database as Discogs has it, with codes such as `[a=Name]` and `[a123]`. `analytics/profile.py` turns it into HTML when the page asks for it, and escapes everything else in it.

`Around` finds who belongs to an artist, and works out where each of them is in the picture, in pixels for a screen of 1,200 or wider. Each orbit is turned until nobody is on top of another. The sizes in `analytics/around.py` and in `static/css/artist.css` belong together; `tests/test_around.py` tries every number of planets. On a smaller screen the same HTML is a row per orbit.

`WhoPlayed.of_band` in `analytics/who_played.py` gives the members of a band and what they play on each album, by the credits that `plays` in `roles.py` counts. It is a table in the page. `static/who_played.js` says below it what a block is, and hides the members after the first twelve until you ask for them. What is a compilation comes from [`album_kind`](discogs-etl.md#kinds).

`works` in `analytics/works.py` puts the records of an artist and the list that Discogs has of their work together, each release once, and gives each its size. `choose_work` takes what the buttons ask for, and `by_decade` divides that over the decades. The buttons replace only that part of the page, with HTMX.

`tape` in `analytics/tape.py` gives each record its place in time for the tape of **People**. `on_most` chooses the album that the tape opens with, which the template lights, so it is there without scripts; `tape.js` does the same for another block. `People._not_listed` finds who a search is about and is not in the list. `SQL_YEAR` in `analytics/artists.py` is the year of the music on a record: that of its master in the lists of the artists, or else of the pressing; `is_of_music` says which. `year_pressing` is that of the pressing by itself, and the macro `both_years` in `macro_cards.html` writes the two.

`universe` in `analytics/universe.py` places the stars of the page **Galaxies** in their galaxies, and the galaxies in three pictures: for a wide screen, a tablet and a phone, where they are below each other. `static/css/universe.css` chooses one, and leaves the room for the names that `universe.py` counts on, so those two belong together. Of sixty orders of the galaxies it takes one that is hardly higher than the best, with the shortest lines. The dice always fall the same, so the same collection gives the same picture. `tests/test_universe_picture.py` checks that nothing is on top of another, up to four thousand albums.

`look` in `analytics/look.py` is what there is to see of it: the galaxy that is open, the card of an album and the artist that is lit up, from `galaxy`, `album` and `artist` in the address. An open galaxy is the same picture, by the same `universe`, with its groups as the galaxies. `static/universe.js` asks for the page at the new address and HTMX takes `#universe` out of it, as on **Connections**; the browser moves the galaxy from its old place to its new one with a view transition. The page works without the script too, as all of these are links and a form.

`OpenStars` in `analytics/open_stars.py` reads the albums you miss that [a load found a place for](discogs-etl.md#open-stars), without what is hidden, and `universe` puts each at the free place nearest to the middle of those it belongs with. An open galaxy has its stars a bit further apart for that (`SPREAD`). `missed` in the address is the one with a card. `static/universe.js` draws the lines, and takes the open stars out of the page when they are switched off, which `localStorage` remembers. After **Not for me** `static/hidden.js` gets the picture anew, with the parts of the page that its `data-missed` names.

`growth` in `analytics/growth.py` is how the galaxies grew, kept with them. `entered_until` finds the last day on which the collection was being entered, from the day of every copy; everything up to it is the start. `periods` divides the albums over the years after it, `grew_most` finds the galaxy that stands out in a year, against all years after the start, and `turned` compares the start with what came later. Each step has a number: its year, and for the start the year before the first. That is `until` in the address, and `data-step` on a star. The server draws any step; `universe.js` goes from one to another without it, with the texts from the list of the years.

The name of an album is in that page once, in the list. `static/universe.js` gives each star its name from there, and takes the star or the line that is nearest to the pointer. Without JavaScript the stars are for a mouse only, and hidden from a screen reader; the list has it all.

`first_page` in `analytics/home.py` gives the cards, and `galaxies_page` the galaxies. The day decides which release and which person a card has, and not where the stars are. `keep` in `analytics/keep.py` keeps the answer in memory, as working it out takes a few times as long as the page, until the database, `hidden.yml` or the day is another. **Discover** keeps what it found for the last choices in the same way.

`just_in` in `analytics/brought.py` gives the newest albums, each with the first sentence that is true. `Brought` has the albums in the order in which they came, and answers what an album has that nothing below a number had: its own number for what it brought at that moment, or the first number of a year for what was new in that year.

`year_in_records` in `analytics/year_in_records.py` is the page of a year, with a method of `Year` for each part. A part without an answer is None or empty, and then the page leaves it out. `years_with_page` says which years have one, by `entered_until`, and `year_of_card` which one the first page leads to.

`did_you_know` in `analytics/did_you_know.py` gives the sentence of the day. `Finds` has a method for each kind, which takes its numbers from the class of the page it leads to, such as `Studios.rooms`. `in_turn` puts all of them in an order without two of a kind next to each other, and the day is the place in it. A new kind needs such a method, a function for its sentence, and a line in `Finds.all`.

`guess` in `analytics/guess.py` makes a question of **Guess the record** from the number of the game and of the question, and `Play` has what they are made of, kept until the next load. The template gets the `right` answer only after there is one, so the page cannot give it away. The same goes for what each of the four `did` on the records, in words made from the instruments of their credits.

`forgotten` in `analytics/forgotten.py` chooses the record below the cards. `Forgotten.all` finds which can be it, with their reasons. A new reason needs a line there, and one in `home.html`.

The colours of the pictures have a name in `static/css/style.css`, such as `--groove-yellow`; what each means is in [What the pictures share](../project/features/index.md#pictures).

`rays` in `analytics/figures.py` works out the record of **Years**, around 0, 0 in an SVG; the bars below it are HTML. `static/one_stop.js` makes the parts of a picture one stop for the keyboard, with the arrows to go from one to the next. **Years** and the universe use it.

`Value.loads` in `analytics/value.py` reads the amounts that Discogs gives as text, such as `€1,234.50`, and keeps the loads in the currency of the last one. `wave` works out where they are: across in percent, so the page can be wide or narrow, and up in pixels. The bars are HTML, the line and the band behind them an SVG that stretches.

`analytics/prices.py` has the price of each record at each load, in `SQL_PRICES`. A price belongs to the last load that started before it, so a load that was stopped and went on is one load. Only loads with rows in `collection_copies` count, as those have all their records. `Prices.changed` compares two of them per copy, and `stairs` works out where each step is. `balloons` in `analytics/balloons.py` places the same copies above and below the horizon, on a logarithmic scale. They stand next to each other in the order of adding and not by date, as many records are often added on one day. Both parts of the page are in `figures_changed.html`.

`Desk.sliders` in `analytics/desk.py` divides the same changes over genres, decades, formats or labels. `SQL_GROUPS` has a query for each: another way to divide needs a line there. Its template is `figures_desk.html`.

`Wanted.records` in `analytics/wanted.py` compares how many want and have each record, by the last load alone. `queues` works out how many figures each queue has, and CSS repeats one figure so many times, in `figures_wanted.html`.

`look_for` in `analytics/discover.py` takes what the buttons of **Discover** ask for. `Discover.missing` gives the parts of the page in one go: the covers, and the first two hundred (`best`) for the radar and the stack, with why each would suit the owner. `People.on_albums` finds who is on them, for all albums at once. `worth_finding` in `analytics/worth_finding.py` chooses the one of today out of the `best` without any choice. `reasons` says which reasons are true, in their order: another reason needs a line there, and one in `worth_finding` of `templates/discover/macro_discover.html`.

`nearly_complete` in `analytics/nearly.py` gives the artists of whom only a few studio albums are missing. It reads `album_kind`, so it needs [Wikidata](discogs-etl.md#kinds). Without the switch, or before the load that asks, it only says that. The page has all of them, those after the first ten (`QTY_NEARLY`) in a `details`.

**Where next?** has two parts, each kept by `keep` until a load or **Not for me** changes something:

- `second_record` in `analytics/second_record.py` gives the artists with [one album](../project/features/one-record.md), counted by `Albums.leaders`, so under all their names. Of each it takes what is on the wantlist, or else the best known album with its details, and only then asks `People.on_albums` who is on those. `_reasons` says what is true of it, and `_order` who goes first. Another reason needs a line in `_reasons` and one in `second_one` of `templates/discover/next.html`.
- `white_spots` in `analytics/white_spots.py` finds [the styles that are hardly there](../project/features/white-spots.md). It counts how often a style is on one album with another, over the albums there are and those that are missed: one or two albums of a style say too little. So it does not use the kinship of [the map of styles](discogs-etl.md#styles). The constants at the top say what is hardly, close and a lot, and `NO_SOUND` which names are no style to hear.

`radar` in `analytics/radar.py` places those releases. How far one is from the middle goes by its place in the list, and within its sector it gets the place with the most room. A phone has a radar of its own with the first fifty: the circles are the same links, at another place.

`Evening.between` in `analytics/evening.py` finds [an evening of records](../project/features/an-evening.md#how). `_Shelf` has the albums and what ties them, out of `album_close`, and is kept until the database changes. `_Shelf.way` goes on from the best 1,500 beginnings at each step, and drops one from where the end is too far. The constants at the top say how many records are tried, and what a step costs.

`HowLong` in `analytics/how_long.py` finds [the records that fit a time](../project/features/how-long.md). It adds up the lengths in `release_tracks`, for each album those of the first pressing that has them all, and keeps the result until the database changes.

[The explorer](../project/features/explorer.md) is a place that fills the screen: `explorer/full.html` leaves out the menu and the foot of `layout.html`. `explorer_page.py` has its addresses, all below `/explore`. It reads [the stars](discogs-etl.md#stars) that a load derives:

- `Stars.place` in `analytics/stars.py` gives all there is at an album. `explorer/place_alone.html` is that as a page, also by itself: a question with the header `X-Groove-Atlas` gets only that part, which `static/explorer.js` puts in the place of the one before. The links work without the script.
- The address of a way has its `kind`, who or what ties the two, and the album it started `at`. The server works the tie out again, so what someone makes up in an address is not kept.
- The logbook is in `journey.yml`, by `app_explorer/journey.py`. A stop comes with a POST, which the script sends once the place is on the page and still the one that was chosen. So of two quick choices the first is no stop, and a link by itself changes nothing. Another album of the same star takes the place of the stop, and leaves what tied the two records.
- A course is in `course.yml`, by `app_explorer/course.py`. `Course` in `analytics/course.py` finds the way with igraph, in a graph of everyone and every star that `keep` holds until the next load. Each place works it out again, so a course needs no state but where it goes to. Its next step is a way of the kind `course`, with the same sentences as any other.
- `Stars.of_artists` says who has a door, **Fly from here**. It is kept until the next load, as every page of an artist and the search ask for it.

- The sky is behind the panel, and only for who can see it: all that is in it is in the panel too. `place_alone.html` has what it needs of a place as JSON, in `#sky-here`. `static/sky.js` puts the planets, the ways and the names over the picture, and hears the mouse and the fingers. `static/sky_picture.js` draws the stars and the lines with WebGL, without a library. Without WebGL there is the page alone.
- `static/ship.js` is the camera: `Ship.step` moves it on by a number of milliseconds, and it knows no page and no clock. So `tests/test_sky.py` flies it in Node, sixty steps a second, and finds a jump that you would see. `static/orbits.js` has where the planets and the belt are at a moment.
- `Sky` in `analytics/sky.py` gives all stars at once, as 16-bit numbers in gzip, at `/explore/stars`. The address has their version, so a browser asks for them again only after a load that changed them. A star is its place in that list (`nth`) there.
- `Sound.at` in `analytics/sound.py` gives the tracks of a place, the best known first. `best_known.json` has those of about 140 artists, chosen by hand; for all others the names of albums, singles and [songs](../project/features/same-song.md) tell. `Discogs.album` asks for the videos of an album that no load has asked for: once, with short timeouts and without a second try, as the app gives one page at a time. `explorer_page.py` keeps the answer until the app starts again.
- `static/crossing.js` has how loud each track is, from `part` of the flight, and what happens when a track is slow, fails or stays silent. It makes its players by a function that it is given, and knows no clock. So `tests/test_sound.py` runs it in Node with the real `Ship` and a player of its own, and never asks YouTube. `static/sound.js` is the part on the page, with `playerOf` of `static/player.js`.
- A track on your way goes in a set by the window of the sets. `heard` in its address is the title of the video you hear, and `heard_track` in `analytics/sets.py` finds the track it names. `asked_albums.py` asks Discogs once for an album, for its videos and its tracks together.
- The road travelled is a part of the page that `/explore/road` gives, with the stops as a list and as JSON. `Road` in `analytics/road.py` makes both, of the logbook or of a set. `static/road.js` keeps the list and the map together, and asks `Sky.showRoad`, `chooseStop` and `endRoad` for the rest. `static/road_view.js` works out from where all of it is in view, and which lines there are, and `tests/test_road.py` checks that in Node. A line in WebGL is one pixel wide, so `sky_picture.js` draws this one as two triangles. Nothing of it is kept: `Ship.glideTo` goes back to the view that was there.
- On a phone `static/sheets.js` says which part is over the sky: `data-sheet` of `#explorer` has its name, and `explorer.css` shows only that part of the panel. `NARROW` there and the media query in `explorer.css` are the same. `Sky.free` has what the video and the buttons leave, and the star is in the middle of it.
- While a track is awaited the flight has `isWaiting`, and `Ship` slows down for it, five seconds in all.
- `Ways.from_album` in `analytics/ways.py` gives the ways on from an album, each to another artist. `_Search` looks for them one kind after the other, in `run`. Chance has a part in it, by the album and by how many times other ways were asked for, so the same page has the same ways. `Ways.tie` works out one way again, so an address needs to hold only who or what ties the two.
- `Ways.songs` gives all songs of an album that others of your artists have too, from what `Ways.shared` read. The page asks that once and gives it to `from_album` too, as it takes a while.
- `analytics/reasons.py` has the sentences, without a database. A tie is a dictionary with its `kind` and whom it is `by`, and `in_words` makes the sentence of it: another kind needs a line in `_SENTENCES`. It is the tie that is to be kept, so the words can change.
- Of who is in the credits without a role, a tie has what they are `known_for`: `Ways.known_for` has that of everyone, from the credits of your own records, until the next load. `analytics/credited.py` says which role counts.
- What someone did on an album that you do not have is in the answer of Discogs that `asked_albums.py` keeps. `_way_here` in `explorer_page.py` puts it in the tie as `there` when that answer is in, and asks for nothing. The stop is written after the landing, so mostly it is. When the answer comes later, `/explore/sound` says that it `tells` something, and `explorer.js` sends the same stop again.
- The lines for a moment without a reason are in `analytics/own_way.py`, each with a short name. The page has the next one ready for each moment, as a flight needs it at once. The stop keeps the name as its `line`, so the text can change, and a name that is gone falls back on the plain sentence.
- What two artists are to each other goes by their whole names, with the number that Discogs gives to namesakes: the Bill Berry who was with Duke Ellington is not the one of R.E.M. A star has its name without that number, so `Ways.near` looks up that of your artists, and says nothing when it is not sure.

The [sets](../project/features/sets.md) are in `sets.yml`, by `app_explorer/sets.py`, which knows nothing of the collection. `Sets` in `analytics/sets.py` adds what the pages show: the times, what ties two records, the search, and what fits in between. Its `_Shelf` has all tracks and ties in memory, and is kept until the database changes; `_Shelf.tie` says which tie comes first. `sets_page.py` has the routes. `static/sets.js` fills the window, a `<dialog>` that each page with a button **Add to a set** has once, by the macro `window`. A change answers with the whole page, of which HTMX takes `#set`; the event `set-changed` makes that part ask for itself again after the window has added a track.

The album next to the radar and the one on top of the stack are the same HTML, one item per release, of which `static/discover.js` shows one. The buttons below it get the address of that one. Without the script the first is there, and a circle opens its album.

`readBelow` in `static/one_stop.js` writes what you point at below a picture of **Value**.

`Tuner.records` in `analytics/tuner.py` reads the whole collection for **Artists** and **Records**, with the genres, styles and artists of each album. `Tuner.by_pressing` finds an album by any of its pressings. `tune` then works out in Python what is on, how large every genre and style is, and where the stations are on the dial, in percent. For 1,500 records a page takes less than half a second.

`search` in `analytics/search.py` finds by name what the app has a page for. `_names` makes one list of all names, with each text as `fold` in `compare.py` gives it, once for each load, and takes them from the classes of the pages themselves. The window is a `<dialog>` in `layout.html`, which `static/search.js` opens. Without that the button leads to the search on **Home**.

`Today` in `analytics/today.py` goes through the collection in an order that the date decides, up to the first one with a way to go on. `browse` in `analytics/browse.py` finds what the two pages list, of a station or a search; their templates are in `templates/browse/`. `static/css/opener.css` has the blue band at the top, for other pages to use too. `.covers` in `static/css/style.css` is how a grid of covers looks on every page, and with `.is-faces` one of artists; a page only sets other columns and gaps where it needs them. `static/sleeve.js` moves the record when **Another one** is chosen: it holds back the swap of htmx until the record is in its sleeve. How long that takes is in `static/css/opener.css` only.

`sides` in `analytics/turntable.py` divides the tracks of a record over its sides by their positions, and gives each its ring, the path of the arm and its videos, so the template only draws. `static/record.js` shows one side at a time and moves the arm. The list next to the turntable has everything the picture has, which is why the picture is hidden from a screen reader.

The [television](../project/features/television.md#how) is in the page from the start, hidden and with an empty screen. `show` in `static/television.js` puts an iframe of `youtube-nocookie.com` on it, a new one for each video, which `static/player.js` makes. `switchOff` takes it out again. It is beside the sides of the record and not in one, as an iframe that moves in the page starts again. YouTube refuses to play for a page that does not say which site it is on, so the app must not send a `Referrer-Policy` of `no-referrer`. The iframe has no `integrity`: what is in it cannot reach the page.

For [**Keep playing**](../project/features/keep-playing.md#how) the player tells in messages that a video plays, ended or failed. YouTube does not document these, so without them the television does not go on by itself, and **Next** still works. When a video has not started ten seconds after it loaded and gave no error, `player.js` calls `onSilent`, once. That can be YouTube refusing the whole connection, or a browser that waits for a press on play, and the page cannot tell which. So the television does not skip it, and `silence` says what can help: first to press play, and after two in a row to turn a VPN off. `goes_on_with` in `analytics/keep_playing.py` gives the albums that follow, the closest first, and they are in the page as JSON. The videos of one are asked at `/collection_item/<id_release>/videos` when its turn comes near.

`People.person` gives the records of someone and `People.about` what those say about them: the roles on the most of them, the years, the groups and who is on several of them too. `People._worked` reads the credits once for both what counts for the network (`roles`) and the sound and the look (`does`), so an album lands in one part of the page; `Labels` uses it too. Only `on_record`, the ones that count by [D5](../project/decisions.md#d5), goes on to who is often together. `People.makers_of` names who made one pressing, and `labels_of` in `analytics/label_names.py` the labels of some pressings. Every cover is in the page; `static/person.js` hides those after the first, and shows them in steps.

The name of a station and the line-up are in the typeface of the logo, Righteous, which is in `static/fonts/` with its licence, and so are the decades on the page of an artist. `opener.css` loads it.

## 🕸️ Drawing the network

The server draws the network around one artist. `Network.picture` chooses who is on the ring and who comes next, and `analytics/ring.py` gives each a place, so that no name is on another. It does so for two sizes, a wide screen and a phone; both are in the page, and `static/css/connections.css` shows one of them. Choosing someone lets htmx put the page around them in its place, and a view transition moves everyone who is in both.

`Network.best_connected` says who the page opens with, and who else is offered there. Who was in the middle last is in `localStorage`; `static/network.js` shows it at the start when that artist is still in the list of names.

The kinds of tie, closest first, are in `TIES` in `analytics/network.py`; their lines are in `static/css/connections.css`. A pair is drawn as one line, that of its closest tie that is switched on.

### Someone's career {#career}

`galaxies_of` in `analytics/career.py` gives the tracks for the pages of an artist and of a person, and `tape` draws them, with a galaxy in the place of a musician. `career` divides the albums: those by one artist stay together, in the galaxy with most of them, except someone's own, as `leader` of `alike.py` says whose they are. `because` counts what ties an album to the others of its galaxy.

It needs who is on all the albums, which `Albums` of the load reads. That takes up to a second, so `keep` holds it until the next load, and it is only read for someone who is on five records or more. After that it takes a tenth of a second or less.

On 1,412 albums, 47 people and artists have a career, 22 of them with the page of an artist. Of its 492 blocks, 486 have a reason.

### The map of styles {#styles}

`Styles.map` reads the places a load worked out, and the template draws them as one SVG. The size of the names in `static/css/styles.css` and the room in `style_map.py` belong together: 104 by 26 units for each name. Choosing a style puts the same page with that one chosen in its place, and `static/chosen_on_map.js` keeps the map where it was scrolled to, as it does for that of [a family](discogs-etl.md#families). With the keyboard, or from the list, the focus goes to what is chosen, below the map.

`spots_on_map` puts the [white spots](../project/features/white-spots.md) on it, when the page is asked for: each goes to the free place nearest to the middle of what it is close to. The load knows nothing of them, and no style moves for them.

### The way from one artist to another {#way}

`find_way` in `analytics/way.py` finds it, without a database, in a graph of igraph with both the artists and the albums as points; `Network.way` gives it the ties. `artist_edge` has what is needed, as a tie of the kind *together* or *credit* has its record: everyone in the ties of one record is on it. Any version of an album counts as that album ([D4](../project/decisions.md#d4)).

Half a step leads to an album and half a step from it. A tie without a record is a little more than a step, and an album with more people a little longer than one with fewer, so both only decide between ways that are as short. Why an album is a point of its own is in [Who and What Counts](../graphs/ties.md#points).

On 1,483 records it takes 0.1 seconds at most. For 400 pairs of artists, the ways were the same ones as from artist to artist, none was longer, and more than half were shorter.

## 🔑 Connecting to Discogs

```mermaid
sequenceDiagram
    actor User
    participant App
    participant Discogs
    User->>App: "Allow Discogs access", /discogs_access
    App->>Discogs: request a token, with the callback address
    Discogs-->>App: authorization address
    App-->>User: redirect to that address
    User->>Discogs: approves
    Discogs-->>User: redirect to /receive-token
    User->>App: /receive-token?oauth_verifier=…
    App->>Discogs: exchange the verifier for an access token
    App->>App: write secrets.yml
    App-->>User: redirect to /config
```

A login has a Discogs client of its own (`Discogs.request_user_access`), so the settings page can read the access of now meanwhile. `secrets.yml` keeps the key with the access, as Discogs gives it to that key alone; access from before v0.7.0 gets it when the key changes.

The callback address is `url` with `/receive-token`: see [Configuration](configuration.md).

## 📊 Progress {#progress}

The settings page shows the [loading page](../project/features/loading-page.md) when a load runs or has failed. `templates/load_card.html` is its frame, `static/progress_etl.js` fills it and `static/load_picture.js` draws the picture.

The worker reports with `Progress` in `discogs_extractor/progress.py`, and the script asks `/check_task/<task_id>` every two seconds:

```json
{
  "status": "PROGRESS",
  "step": "records",
  "continued": false,
  "with_wikidata": true,
  "record": 12,
  "total": 340,
  "artist": 0,
  "artists": 0,
  "now": "Name of the artist, releases, page 3 of 12",
  "waiting": false,
  "seconds_left": 14400,
  "share": 0.0312,
  "seconds_running": 520
}
```

`step` is `start`, `value`, `records`, `releases`, `pictures`, `albums`, `connections` or `wikidata`. During `releases`, `pictures`, `albums` and `wikidata`, `artist` and `artists` say which list, person, album or question it is, and of how many. `with_wikidata` says whether this load has the step `wikidata`, from its start: it follows what the load does, and not what the settings say now. The script leaves the step out when it has not. `seconds_left` is empty until it can be said, and `waiting` is true while Discogs does not answer.

`share` is the part of the load that is done, from 0 to 1, and gives the percentage. A record, a list, a picture, an album and a question to Wikidata each count for the seconds they take: those in `SECONDS`, measured in a real load, until ten of them were timed in this load. The load says with `Progress.plan` how many lists, pictures and albums there are at most, before the first record. How many questions there are for Wikidata follows only from the records, so until then it counts `QUESTIONS`. `seconds_left` counts the steps that are still to come in the same way.

- **Done:** the answer has the numbers of `records` and `artists`, and the `seconds` it took, unless the load went on after a stop. With `with_wikidata`, `wikidata_missing` says whether Wikidata left something unanswered: the step then gets no check.
- **An error:** `failure` says at which record, and whether Discogs did not answer. It comes from `collection_load.failed`, so the page also knows it later.
- **An interruption:** Celery calls it a failure when the worker is stopped. When there is an unfinished copy without that file, the answer is `interrupted` instead, and the script waits for the load to go on under another id.

When nothing changes for a minute, the script asks which load runs, and loads the page again when there is none.

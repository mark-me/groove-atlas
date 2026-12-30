---
icon: lucide/disc-3
---

# Connections along albums

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Planned | [#216](https://github.com/mark-me/groove-atlas/issues/216) | [Connections](connections.md) · [The network around one artist](network-page.md) · [Scenes](scenes.md) · [Your collection as a universe](universe.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

The way from one artist to another goes from artist to artist, and the record that ties them is a line of small text. Two musicians who only met on a record by someone else take two steps, as if they never met.

**Everyone at once** divides the artists into communities. With [the galaxies](universe.md) of albums and [the scenes](scenes.md) of people, that would be a third way to divide the same collection, and the one that says the least: it has hundreds of dots without a name.

## What you see

**Find the way to…** shows the albums as steps of their own: an artist, the cover of the album where they met the next one, what each did on it, and then that next one. Who belongs together without a record, such as a member and their band, still has the kind of tie in between.

**Everyone at once** is gone, and so is the community of who is in the middle. **Network** opens with the ring around one artist, as it does now. The tabs are **Network**, **People** and **Scenes**.

## Rules

- **One step** is two people on the same album, also when neither of them made it, or a member or other name.
- **The shortest way** is shown. With as many steps, an album wins from a tie without one, and an album with fewer people from one with more, as those knew each other better.
- **Any version of an album** counts as that album ([D4](../decisions.md#d4)). The cover is that of a record you have.
- **Who is on an album** is as it was: who made it, and who plays, sings, arranges, conducts or produces on it ([D5](../decisions.md#d5)). The kinds of tie that are off do not count.
- **What someone did** is there for the two of that step only. Who has nothing there made the album.
- **The album** opens its page, and an artist goes to the middle.
- **Old addresses work**: one of **Everyone at once** or of a community opens the ring.
- **Who is in the network** does not change, and neither does the ring.

## Not included

A choice between several ways of the same length, a picture of the way, and a ring with albums in it.

## Open questions

None.

## Done when

- [ ] Two people on the same album are one step apart in the way, with the album between them, checked by a test
- [ ] The way is never longer than before, and there is one wherever there was one before
- [ ] An address of **Everyone at once** or of a community opens the network around one artist, checked by a test
- [ ] A load no longer divides or draws the whole network, and it is measured how much sooner that step is done
- [ ] The way works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [ ] The guides and the screenshots show it

## How it works {#how}

This part goes to the developer guide when it is built.

`artist_edge` has what is needed: a tie of the kind *together* or *on the record* has its record, so everyone in the ties of one record is on it. No new table, and no change to the load. The way is a graph of artists and albums, where half a step leads to an album and half a step from it.

| Tried on 1,483 records, for 400 pairs of artists in the collection | |
| ------------------------------------------------------------------ | --- |
| Pairs with a way | 121, the same ones as now |
| Steps, on average | 5.4, where it is 6.1 now |
| Shorter than now | 65 pairs, and none is longer |
| Steps along an album | 67% |
| Time for one way | 0.02 seconds |
| Placing everyone, which a load no longer does | 34 seconds |

### The code {#code}

Tested in a copy of the app, together with all that is there.

??? example "The new analytics/way.py"

    ```python
    """The way from one artist to another, along who belongs together and along albums."""

    from collections import defaultdict
    from dataclasses import dataclass, field

    import igraph as ig

    # A tie without a record is a little more than a step, so that an album wins from it
    DIRECT = 1.01
    # The two kinds of point in the graph
    ARTIST, ALBUM = "artist", "album"


    @dataclass
    class Step:
        """What leads from one artist to the next.

        Attributes:
            id_artist: Who it leads to.
            ties: The kinds of tie, when they belong together without a record.
            id_album: The album both are on, or None.
            parts: What the two did on it. Who is not in it made the album.
        """

        id_artist: int
        ties: list = field(default_factory=list)
        id_album: int | None = None
        parts: list = field(default_factory=list)


    def find_way(edges: list, names: dict, id_from: int, id_to: int) -> list[Step] | None:
        """The shortest way from one artist to another.

        Two artists on one album are one step apart, also when neither of them made it. With as many
        steps an album wins from a tie without one, and one with fewer people from one with more.

        Args:
            edges (list): Per tie that counts the two artists, the lower id first, the kind, the album
                or None, and what was done, starting with the name of who did it.
            names (dict): The name per artist.
            id_from (int): The artist to start from.
            id_to (int): The artist to reach.

        Returns:
            list[Step] | None: The steps, none for the same artist, or None when there is no way.
        """
        if id_from == id_to:
            return []
        direct, on, did = defaultdict(set), defaultdict(set), defaultdict(set)
        for one, other, kind, id_album, detail in edges:
            if id_album is None:
                direct[one, other].add(kind)
            else:
                on[id_album] |= {one, other}
                did[id_album].add(detail or "")
        steps, before, album = [], id_from, None
        for kind, id_ in _shortest(direct, on, id_from, id_to):
            if kind == ALBUM:
                album = id_
                continue
            if album is None:
                steps.append(Step(id_, ties=sorted(direct[min(before, id_), max(before, id_)])))
            else:
                both = (f"{names[before]}: ", f"{names[id_]}: ")
                parts = sorted(part for part in did[album] if part.startswith(both))
                steps.append(Step(id_, id_album=album, parts=parts))
            before, album = id_, None
        return steps or None


    def _shortest(direct: dict, on: dict, id_from: int, id_to: int) -> list:
        """The artists and albums on the shortest way, without the first; empty when there is none."""
        lines = [((ARTIST, one), (ARTIST, other), DIRECT) for one, other in sorted(direct)]
        for id_album, artists in sorted(on.items()):
            # Half a step to the album and half from it. The rest only decides between equal ways
            half = 0.5 + min(len(artists), 100) / 1e5
            lines += [((ARTIST, id_), (ALBUM, id_album), half) for id_ in sorted(artists)]
        points = sorted({end for line in lines for end in line[:2]})
        index = {point: i for i, point in enumerate(points)}
        start, end = index.get((ARTIST, id_from)), index.get((ARTIST, id_to))
        graph = ig.Graph(n=len(points), edges=[(index[one], index[other]) for one, other, _ in lines])
        if start is None or end is None or end not in graph.subcomponent(start):
            return []
        weights = [weight for *_, weight in lines]
        return [points[i] for i in graph.get_shortest_paths(start, to=end, weights=weights)[0][1:]]
    ```

In `analytics/network.py`, `way` becomes the function below. Besides it:

- `from .way import find_way` comes in, and `import igraph as ig` goes.
- `WITHOUT_RECORD = ("name", "member")` comes after `TIES`.
- The query of the ties in `_read` also selects `r.url_cover` and `COALESCE(NULLIF(r.id_master, 0), -e.id_release) AS id_album`, and a record in `link.records` gets both.

??? example "Network.way"

    ```python
        def way(self, id_from: int, id_to: int, ties: set) -> list:
            """The shortest way from one artist to another, along ties and albums.

            Args:
                id_from (int): The artist to start from.
                id_to (int): The artist to reach.
                ties (set): The kinds of tie to go along.

            Returns:
                list: Each `artist` on the way with what leads to it: the `ties` without a record, or
                    the `album` both are on and the `parts` they had in it. Empty when there is no way.
            """
            edges, albums = [], {}
            for link in self._along(ties):
                pair = (link.one, link.other)
                edges += [(*pair, tie, None, None) for tie in link.ties if tie in WITHOUT_RECORD]
                for record in link.records:
                    edges.append((*pair, record["tie"], record["id_album"], record["detail"]))
                    albums.setdefault(record["id_album"], record)
            names = {id_artist: artist["name_artist"] for id_artist, artist in self.artists.items()}
            steps = find_way(edges, names, id_from, id_to)
            if steps is None:
                return []
            return [{"artist": self.artists[id_from], "ties": [], "album": None, "parts": []}] + [
                {
                    "artist": self.artists[step.id_artist],
                    "ties": step.ties,
                    "album": albums.get(step.id_album),
                    "parts": step.parts,
                }
                for step in steps
            ]
    ```

??? example "In templates/connections/way.html, for the loop over the way"

    ```html+jinja
            {% for step in way %}
              {% if step.album %}
                <li class="net-between is-album">
                  <a href="{{ url_for('collection_item', id_release=step.album.id_release) }}"><img src="{{ step.album.url_cover or '/static/icons/vinyl-record.svg' }}" width="76" height="76" loading="lazy" alt="" />{{ step.album.title }}</a>
                  {% for part in step.parts %}<div>{{ part }}</div>{% endfor %}
                </li>
              {% elif step.ties %}
                <li class="net-between">{% for tie in step.ties %}<span class="net-tie">{{ net.line(tie) }}{{ tie_names[tie] }}</span>{% endfor %}</li>
              {% endif %}
              <li class="net-stop"><a {{ net.walk(step.artist) }}>{{ net.face(step.artist, 76, moves=true) }}{{ step.artist.name_artist }}</a></li>
            {% endfor %}
    ```

??? example "In static/css/connections.css"

    ```css
    .net-between.is-album a {
        color: inherit;
    }

    .net-between.is-album img {
        display: block;
        margin: 0 auto .375rem;
        border-radius: 4px;
    }

    /* In the block for 768 pixels and wider, after .net-between */
    .net-between.is-album {
        max-width: 9.5rem;
        padding-top: 0;
    }
    ```

??? example "tests/test_way.py"

    ```python
    """Tests for the way from one artist to another."""

    import pytest

    from test_network import EVERYTHING, on_the_way

    NAMES = {1: "One", 2: "Two", 3: "Three", 4: "Four"}


    @pytest.fixture
    def find_way(app_dir):
        from app_explorer.analytics.way import find_way

        return find_way


    def test_two_guests_on_an_album_are_one_step_apart(find_way):
        edges = [(1, 3, "credit", 9, "One: Bass"), (2, 3, "credit", 9, "Two: Drums"), (3, 4, "credit", 9, "Four: Flute")]

        (step,) = find_way(edges, NAMES, 1, 2)

        # Not what the others did on it
        assert (step.id_artist, step.id_album, step.parts) == (2, 9, ["One: Bass", "Two: Drums"])


    def test_the_shortest_way_wins_then_an_album_then_the_one_with_the_fewest_people(find_way):
        member, small, large = (1, 2, "member", None, None), (1, 2, "together", 8, None), (1, 2, "together", 7, None)

        assert find_way([member], NAMES, 1, 2)[0].ties == ["member"]
        assert find_way([member, small], NAMES, 1, 2)[0].id_album == 8
        assert find_way([large, (2, 3, "together", 7, None), small], NAMES, 1, 2)[0].id_album == 8
        around = [(1, 3, "together", 5, None), (2, 3, "together", 6, None)]
        assert [step.id_artist for step in find_way([member, *around], NAMES, 1, 2)] == [2]


    def test_without_a_way_there_is_none_and_to_yourself_it_has_no_steps(find_way):
        assert find_way([(1, 2, "member", None, None)], NAMES, 1, 4) is None
        assert find_way([(1, 2, "member", None, None), (3, 4, "member", None, None)], NAMES, 1, 4) is None
        assert find_way([], NAMES, 1, 1) == []


    def test_the_way_shows_the_album_two_artists_are_on(load, client):
        load(*EVERYTHING)

        page = client.get("/connections?artist=3&to=5").text

        assert on_the_way(page) == [3, 5]
        way = page.partition('class="net-way"')[2].partition("</ol>")[0]
        assert "/collection_item/14" in way and "Fourth" in way and "Ann O&#39;Neil: Bass" in way
        assert "/collection_item/14" not in client.get("/connections?artist=3&to=5&ties=member").text
    ```

### What goes {#what-goes}

| Where | What |
| ----- | ---- |
| `app.py` | The route `/connections/network.json` and its name in `COLLECTION_PAGES`, `jsonify`, the `community` of the ring, and `show=all`. Without ties the page is a new `connections/none.html`, with the text that is in `everyone.html` now |
| `templates/connections/` | `everyone.html`. In `around.html` the line on the community and the link **Everyone at once**. In `macro_connections.html` the exception for `show`, and `artist.id_community` becomes `artist.is_tied` |
| `static/` | `connections.js`, `vendor/cytoscape.min.js`, and in `css/connections.css` all from `.connections-box` to `.connections-full`, `.net-title` and `.net-community` |
| `analytics/network.py` | `for_drawing`, `community` and `communities`. `_read` sets `is_tied` for each artist that has a tie, and looks for the table `artist_edge` instead of `artist_community` |
| `analytics/artists.py` | `has_connections` looks for `artist_edge` too |
| `derive_artist_network.py` | `_graph`, `_communities`, `_places`, `WEIGHTS`, `DISTANCE`, igraph and `random`. `artist_vertex` keeps `id_artist`, `name_artist`, `in_collection` and `qty_collection_items` |
| `schema.py` | `artist_community` is added to `UNUSED`, so the next load drops it |
| `tests/test_network.py` | The tests on communities, places, everyone and the drawing. One comes in: `show=all&community=1` gives the same page as `/connections` |
| `docs-site/screenshots.py` | The screen `everyone`, also where it waits longer for it, and `everyone.webp` |
| The guides | **Everyone at once** in the [user guide](../../user/connections.md#everyone), to which v0.8.0 in the [changelog](../changelog.md#v080) links; Cytoscape, the route and `connections.js` in [the web app](../../developer/web-app.md); the communities in [the load](../../developer/discogs-etl.md#network) and [the database](../../developer/database.md); and the reason for the GPL in [D8](../decisions.md#d8), where igraph now works out other things |

A database from before this still works: the columns that are left over are not read.

### Building it {#build}

Two pull requests:

1. **The way along albums** ([#217](https://github.com/mark-me/groove-atlas/issues/217)). It needs nothing else of this release.
2. **Everyone at once goes** ([#218](https://github.com/mark-me/groove-atlas/issues/218)), after the universe on the first page and the tab of the scenes, so nothing is taken away before there is something in its place. The first page links to `show=all` in the text below the sky, which goes with the sky.

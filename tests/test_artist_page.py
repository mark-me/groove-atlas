"""Tests for the page of an artist: what is in view, and the text about them."""

import re

import fake_discogs
import pytest


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        ("With [a=Neil Fraser (2)] on [l=4AD].", "With Neil Fraser on 4AD."),
        ("[b]Bold[/b], [i]slanted[/i] [u]line[/u]", "Bold, slanted line"),
        ("By [a12]", 'By <a href="https://www.discogs.com/artist/12" target="_blank" rel="noopener">Max</a>'),
        ("By [a13]", 'By <a href="https://www.discogs.com/artist/13" target="_blank" rel="noopener">another artist</a>'),
        ("On [m=5]", 'On <a href="https://www.discogs.com/master/5" target="_blank" rel="noopener">a release</a>'),
        ("[url=https://x.org/?a=1&b=2]Site of [a=Max][/url]", '<a href="https://x.org/?a=1&amp;b=2" target="_blank" rel="noopener">Site of Max</a>'),
        ("[url=javascript:alert(1)]Site[/url]", "Site"),
        ('[a=<script>] & <b> "q" [url=https://x"><script>]y[/url]',
         '&lt;script&gt; &amp; &lt;b&gt; &#34;q&#34; <a href="https://x&#34;&gt;&lt;script&gt;" target="_blank" rel="noopener">y</a>'),
        ("Born [1965], half [b open", "Born [1965], half [b open"),
        (None, ""),
    ],
)
def test_the_codes_of_discogs_become_text(app_dir, text, shown):
    from app_explorer.analytics.profile import to_html

    assert to_html(text, {12: "Max (2)"}) == shown


def test_only_the_ids_of_artists_are_looked_up(app_dir):
    from app_explorer.analytics.profile import artist_ids

    assert artist_ids("[a12] and [A13] on [l14] with [a=15]") == {12, 13}
    assert artist_ids(None) == set()


@pytest.fixture
def discogs(monkeypatch):
    """Gives an artist another profile, or a record other genres and styles."""

    def change(profile: dict | None = None, labels: dict | None = None) -> None:
        give = fake_discogs._artist
        monkeypatch.setattr(
            fake_discogs, "_artist", lambda id_: give(id_) | {"profile": (profile or {}).get(id_, "A profile")}
        )
        releases = dict(fake_discogs.RELEASES)
        for id_release, (genres, styles) in (labels or {}).items():
            title, artists, _, _, credits = releases[id_release]
            releases[id_release] = (title, artists, genres, styles, credits)
        monkeypatch.setattr(fake_discogs, "RELEASES", releases)

    return change


def test_a_profile_names_who_the_collection_knows(load, client, discogs):
    discogs(profile={1: "Of [a3], [a4] and [a77]. <script>"})
    load(11)

    text = client.get("/artist/1").text.partition('id="profile"')[2].partition("</div>")[0]

    assert re.findall(r"artist/(\d+)\"[^>]*>([^<]+)<", text) == [("3", "Ann O&#39;Neil"), ("4", "Bob"), ("77", "another artist")]
    assert "&lt;script&gt;" in text


def test_an_artist_without_a_profile_has_no_place_for_it(load, client, discogs):
    discogs(profile={5: ""})
    load(14)

    assert 'id="profile"' not in client.get("/artist/5").text


def labels(text: str) -> list:
    return re.findall(r'class="artist-label[^"]*">([^<]+)<', text)


def test_the_labels_of_the_most_records_are_in_view_genres_first(load, client, discogs):
    discogs(labels={11: (["Blues", "Rock"], list("CDEFGHIJ")), 15: (["Rock"], ["J"])})
    load(11, 15)

    head = client.get("/artist/1").text.partition("</header>\n\n  <section")[0]
    shown, _, rest = head.partition("<summary>+2")

    assert labels(shown) == ["Rock", "Blues", "J", "C", "D", "E", "F", "G"]
    assert labels(rest) == ["H", "I"]


def test_what_matters_most_is_there_without_opening_anything(load, client):
    load(11, 12, 13, 15)

    page = client.get("/artist/1").text
    in_view = re.sub(r"<details.*?</details>", "", page, flags=re.DOTALL)

    assert "<h1>The Duo</h1>" in in_view and "<title>Groove Atlas - The Duo</title>" in in_view
    assert "accordion" not in page
    records = in_view.partition('id="records"')[2].partition("</section>")[0]
    assert re.findall(r'href="/collection_item/(\d+)"', records) == ["11", "15"]
    figures = re.sub(r"<[^>]+>", "", in_view.partition('class="artist-figures"')[2].partition("</ul>")[0])
    assert "2 records you have" in figures


def test_each_figure_leads_to_its_part(load, client):
    load(11, 12, 13, 14, 15)

    for id_artist in (1, 2, 3, 5):
        page = client.get(f"/artist/{id_artist}").text
        targets = re.findall(r'href="#([\w-]+)"', page)
        assert "records" in targets
        assert all(f' id="{target}"' in page for target in targets)


def test_a_part_without_anything_has_no_heading(load, client):
    load(14)

    page = client.get("/artist/5").text

    assert re.findall(r"<h2>([^<]+)</h2>", page) == [
        "Your records", "The work at a glance", "Not in your collection", "Also appears on",
    ]


def test_each_part_of_the_page_before_is_still_there(load, client):
    load(11, 12, 13, 14, 15)

    page = client.get("/artist/3").text

    assert re.findall(r"<h[23][^>]*>([^<]+)</h[23]>", page) == [
        "Your records", "Not in your collection", "Around Ann O&#39;Neil", "Member of groups", "Similar artists", "On your records by others",
    ]


def tabs(page: str) -> tuple:
    """The tabs with what they open, and the ids of the parts in each."""
    links = re.findall(r'<a href="#(miss|others)">([^<]+)</a>', page)
    held = {
        id_: re.findall(r'<section id="([\w-]+)"', rest.partition('class="artist-tab"')[0])
        for id_, rest in re.findall(r'<div id="(miss|others)" class="artist-tab">(.*?)(?=<div id="others" class="artist-tab">|</main>)', page, re.DOTALL)
    }
    return links, held


def test_the_parts_are_in_two_tabs(load, client):
    load(11, 12, 13, 14, 15)

    links, held = tabs(client.get("/artist/3").text)

    assert links == [("miss", "What you miss"), ("others", "With others")]
    assert held == {"miss": ["missing"], "others": ["around", "on-records"]}


def test_a_tab_without_anything_is_left_out(load, client, query, app_dir):
    from db_operations import DBStorage

    load(11, 12, 13, 14, 15)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM artist_masters")
    page = client.get("/artist/3").text

    # With one left its parts are there without tabs
    assert tabs(page) == ([], {"others": ["around", "on-records"]})
    assert "artist-tabs" not in page


def test_an_artist_with_only_records_has_no_tabs(load, client, app_dir):
    from db_operations import DBStorage

    load(14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM artist_masters")
    page = client.get("/artist/5").text

    assert tabs(page) == ([], {}) and "artist-tab" not in page
    assert re.findall(r"<h2>([^<]+)</h2>", page) == ["Your records"]

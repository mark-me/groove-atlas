"""Makes the scenes that the pages of The Lines Between Your Records play: docs/graphs/play/scenes.js.

A scene is a list of steps. A step says one sentence, and gives the places, sizes and colours that
change; the rest stays as it was. `play.js` draws them and moves from one step to the next. Groups
and places come from the methods the pages explain, with igraph, on a small collection of six real albums and on made-up ones.

    uv run python docs-site/graph_scenes.py
"""

import importlib.util
import json
import math
import random
from itertools import combinations
from pathlib import Path

import igraph as ig
import numpy as np

OUT = Path(__file__).resolve().parent / "docs" / "graphs" / "play" / "scenes.js"
WIDTH = 640

# The small collection of the pages. The albums are real, and who is on them is from their sleeves: the
# main players only, without guests and producers. The styles are those of Discogs, of 2026-12-31. The
# Beastie Boys are one name, as nobody else on the six ties their members to anyone
ON = {
    "Maiden Voyage": ("Herbie Hancock", "Freddie Hubbard", "Ron Carter", "Tony Williams"),
    "Speak No Evil": ("Wayne Shorter", "Freddie Hubbard", "Herbie Hancock", "Ron Carter"),
    "Miles Smiles": ("Miles Davis", "Wayne Shorter", "Herbie Hancock", "Ron Carter", "Tony Williams"),
    "The Low End Theory": ("Q-Tip", "Phife Dawg", "Ali Shaheed Muhammad", "Ron Carter"),
    "Midnight Marauders": ("Q-Tip", "Phife Dawg", "Ali Shaheed Muhammad"),
    "Ill Communication": ("Beastie Boys", "Q-Tip"),
}
STYLES = {
    "Maiden Voyage": ("Hard Bop", "Modal"), "Speak No Evil": ("Hard Bop", "Post Bop"), "Miles Smiles": ("Hard Bop", "Post Bop", "Modal"),
    "The Low End Theory": ("Conscious", "Jazzy Hip-Hop", "Boom Bap"), "Midnight Marauders": ("Conscious", "Jazzy Hip-Hop", "Boom Bap"),
    "Ill Communication": ("Conscious", "Cut-up/DJ", "Hardcore", "Jazz-Funk"),
}
JAZZ = ("Maiden Voyage", "Speak No Evil", "Miles Smiles")
BRIDGE, BASS = "The Low End Theory", "Ron Carter"
# Where its albums are in a drawing of the graph
DRAWN = {
    "Maiden Voyage": (80, 70), "Speak No Evil": (80, 270), "Miles Smiles": (225, 170),
    "The Low End Theory": (400, 170), "Midnight Marauders": (555, 70), "Ill Communication": (555, 270),
}


def of_the_app(name: str):
    """A module of the app that only does arithmetic, without starting the app."""
    file = Path(__file__).resolve().parent.parent / "src" / "app_explorer" / "discogs_extractor" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def how_alike() -> tuple[dict, dict]:
    """How alike the six albums are by who is on them and by style, as the app works it out."""
    alike, names = of_the_app("alike"), list(ON)
    by_people = alike.alike_by_people({i: set(ON[name]) for i, name in enumerate(names)}, len(names))
    styles = {i: set(STYLES[name]) for i, name in enumerate(names)}
    by_style = alike.alike_by_style(styles, *alike.style_kinship(styles, {}), len(names))
    pairs = list(combinations(range(len(names)), 2))
    return tuple({(names[i], names[j]): float(found[i, j]) for i, j in pairs if found[i, j] > 0} for found in (by_people, by_style))


class Scene:
    """A picture that changes in steps."""

    def __init__(self, title: str, height: int):
        """Starts a scene.

        Args:
            title (str): What it shows, for the heading above it.
            height (int): Its height, where the width is always 640.
        """
        self.title, self.height, self.steps = title, height, []

    def step(self, say: str, points: dict | None = None, lines: dict | None = None, ms: int = 900) -> None:
        """Adds a step.

        Args:
            say (str): The sentence below the picture.
            points (dict | None): What changes per point: `x`, `y`, `w` and `h` (its size), `s` (1 for
                a round one), `c` (its colour), `o` (how visible), `t` (its text), `a` (where that
                is), `d` (how many ms it waits) and `p` (the places it goes along).
            lines (dict | None): What changes per line, by its two points: `w`, `c`, `o` and `d`.
            ms (int): How long the change takes.
        """
        found = {"say": say, "n": points or {}, "l": {f"{a}|{b}": v for (a, b), v in (lines or {}).items()}}
        self.steps.append(found | ({"ms": ms} if ms != 900 else {}))

    def as_dict(self) -> dict:
        """The scene as `play.js` reads it."""
        return {"title": self.title, "h": self.height, "steps": self.steps}


def person(x: float, y: float, text: str, **more) -> dict:
    """A round point with its name below it."""
    return {"x": x, "y": y, "w": 26, "h": 26, "s": 1, "c": "who", "t": text, "a": "below", "o": 1} | more


def album(x: float, y: float, text: str = "", **more) -> dict:
    """A square point with its name below it."""
    return {"x": x, "y": y, "w": 30, "h": 30, "c": "album", "t": text, "a": "below", "o": 1} | more


def words(x: float, y: float, text: str, **more) -> dict:
    """Only a text."""
    return {"x": x, "y": y, "w": 0, "h": 0, "c": "none", "t": text, "a": "middle", "o": 1} | more


def show(ids, **what) -> dict:
    """The same change for several points or lines."""
    return {i: dict(what) for i in ids}


def counts() -> Scene:
    """Which credits make a tie."""
    scene = Scene("Who counts on Miles Smiles", 350)
    who = ["Miles Davis, trumpet", "Wayne Shorter, saxophone", "Herbie Hancock, piano", "Ron Carter, bass", "Tony Williams, drums", "Vernon Smith, photo", "Frank Laico, recording", "Eddie Harris, wrote a song"]
    at = [(320, 25), (505, 75), (560, 165), (480, 255), (320, 300), (160, 255), (80, 165), (135, 75)]
    everyone = {f"p{i}": person(x, y, name) for i, ((x, y), name) in enumerate(zip(at, who))}
    lines = list(combinations(everyone, 2))
    scene.step("Eight of the names that come with this record.", everyone)
    scene.step(f"Tie everyone to everyone, and there are {len(lines)} lines. One record is a ball already.", {}, show(lines, w=2, o=0.8, c="line"))
    out = ("p5", "p6", "p7")
    scene.step("Who took the photograph, ran the tape or wrote one of the songs did not shape how it was played. They do not count.", show(out, o=0.2), show([k for k in lines if set(k) & set(out)], o=0))
    kept = [k for k in lines if not set(k) & set(out)]
    assert len(kept) == 10, kept
    scene.step("Ten lines are left, and each of them says: these two played together.", show([k for k in everyone if k not in out], c="on"), show(kept, w=4, c="on"))
    return scene


def points() -> Scene:
    """Artists or albums as points."""
    scene = Scene("One artist in two corners", 320)
    left, right = [(70, 80), (60, 190), (150, 250), (165, 60)], [(570, 80), (580, 190), (490, 250), (475, 60)]
    first = {f"a{i}": person(x, y, "", c="g1") for i, (x, y) in enumerate(left)} | {f"b{i}": person(x, y, "", c="g2") for i, (x, y) in enumerate(right)}
    corners = [(f"{s}{i}", f"{s}{j}") for s in "ab" for i, j in ((0, 1), (1, 2), (2, 3), (0, 3))]
    scene.step("Two corners of a collection, with artists as points: jazz on the left, hip-hop on the right.", first, show(corners, w=2, o=0.8, c="line"))
    pull = [("v", k) for k in first]
    near = {k: {"x": 320 + (v["x"] - 320) * 0.5, "y": 155 + (v["y"] - 155) * 0.75} for k, v in first.items()}
    scene.step("Ron Carter played in both, a quarter of a century apart. As one point he is tied to everyone, and pulls the two corners into one.", near | {"v": person(320, 155, "Ron Carter", c="on", w=34, h=34)}, show(pull, w=2, o=0.8, c="on"))
    apart = {f"a{i}": album(x, y, "", c="g1") for i, (x, y) in enumerate(left)} | {f"b{i}": album(x, y, "", c="g2") for i, (x, y) in enumerate(right)}
    scene.step("Now with albums as points. An album has one line-up and one year, so each stays in its own corner.", apart | {"v": {"o": 0}}, show(pull, o=0))
    thread = [("a1", "a0"), ("a0", "a3"), ("a3", "b3")]
    years = {k: {"t": year, "c": "on"} for k, year in (("a1", "1965"), ("a0", "1966"), ("a3", "1967"), ("b3", "1991"))}
    scene.step("He is not a point any more but a thread, running past his albums. He can be in both corners, and they stay apart.", years, show(thread, w=5, o=1, c="on"))
    return scene


def on_the_table(what: dict) -> tuple[dict, dict]:
    """The six albums in a row, and below them who or what is on them, with a line for each time.

    Args:
        what (dict): Per album what is on it.

    Returns:
        tuple[dict, dict]: The points and the lines.
    """
    # One higher than the next, so that the names have room and no line runs over a point
    albums = {name: album(68 + 100 * i, 80 if i % 2 else 22, name) for i, name in enumerate(what)}
    below = list(dict.fromkeys(one for found in what.values() for one in found))
    gap = 514 / (len(below) - 1)
    others = {name: person(63 + gap * i, 205 + 50 * (i % 3), name) for i, name in enumerate(below)}
    return albums | others, {(name, one): {"w": 2, "o": 0.7, "c": "line"} for name, found in what.items() for one in found}


def pairs_of(what: dict) -> dict:
    """Which two are together on an album, and on how many."""
    found = {}
    for group in what.values():
        for pair in combinations(group, 2):
            pair = pair if pair in found or pair[::-1] not in found else pair[::-1]
            found[pair] = found.get(pair, 0) + 1
    return found


def to_albums() -> Scene:
    """From who is on what to a graph of albums, with the numbers of the app."""
    lines, by_style = how_alike()
    both = {k: (lines.get(k, 0) + by_style.get(k, 0)) / 2 for k in lines | by_style}
    scene = Scene("From sleeves to a graph of albums", 345)
    table, on = on_the_table(ON)
    everyone = [k for k in table if k not in ON]
    scene.step("Six sleeves on the table. Nothing ties them yet.", {k: table[k] for k in ON})
    scene.step(f"Write down who is on them, once per person, and draw a line for each time. That makes {len(on)} lines, and all of them come straight from a sleeve.", {k: table[k] for k in everyone}, on)
    his = [k for k in on if k[1] == BASS]
    ties = [k for k in lines if all(BASS in ON[name] for name in k)]
    assert (len(his), len(ties)) == (4, 6)
    scene.step("Take Ron Carter. He is on four albums, so those four have something in common: him.", {BASS: {"c": "on"}} | show([k[0] for k in his], c="on"), show(his, w=5, o=1, c="on") | show([k for k in on if k not in his], o=0.12))
    scene.step("So he becomes six lines, one between each two of his albums.", {}, show(ties, w=5, o=1, c="on") | show(his, o=0.3))
    scene.step("Do that for everyone, and they can go: they are in the lines now. Miles Davis is on one of these six only, so here he ties nothing.", show(everyone, o=0) | show(ON, c="album"), show(on, o=0) | show(lines, w=3, o=0.8, c="line"))
    scene.step("Give each album some room. The rarer the people two albums share, and the less else is on them, the heavier their line. This is a graph.", {k: {"x": x, "y": y} for k, (x, y) in DRAWN.items()}, {k: {"w": round(1 + 11 * v, 1)} for k, v in lines.items()}, ms=1600)
    heaviest = max(both, key=both.get)
    assert heaviest == (BRIDGE, "Midnight Marauders")
    scene.step("Then the styles are added in the same way. The two albums by A Tribe Called Quest are alike in both, and have the heaviest line.", {}, {k: {"w": round(1 + 11 * v, 1), "o": 0.8, "c": "line"} for k, v in both.items()})
    out = [k for k in both if BRIDGE in k and set(k) & set(JAZZ)]
    scene.step("And look at The Low End Theory: at home on the right, with three thin lines to the left. Nobody drew those on purpose. They came off the sleeves.", {BRIDGE: {"c": "on"}}, show(out, c="on", o=1, w=2.5))
    return scene


def to_people() -> Scene:
    """The same albums, as a graph of people."""
    scene = Scene("The same sleeves, as a graph of people", 345)
    table, on = on_the_table(ON)
    pairs = pairs_of(ON)
    key = {frozenset(k): k for k in pairs}
    scene.step("The same six albums, with the same people on them.", table, on)
    first = [k for k in on if k[0] == "Miles Smiles"]
    ten = [key[frozenset(k)] for k in combinations(ON["Miles Smiles"], 2)]
    assert len(ten) == 10
    scene.step("Now take an album. Five people are on Miles Smiles, so it becomes ten lines between them.", {"Miles Smiles": {"c": "on"}} | show(ON["Miles Smiles"], c="on"), show(first, w=5, o=1, c="on") | show([k for k in on if k not in first], o=0.12) | show(ten, w=4, o=1, c="on"))
    room = {"Miles Davis": (55, 160), "Wayne Shorter": (125, 55), "Tony Williams": (125, 275), "Freddie Hubbard": (265, 40), "Herbie Hancock": (245, 285), BASS: (330, 160), "Ali Shaheed Muhammad": (430, 275), "Phife Dawg": (440, 50), "Q-Tip": (505, 160), "Beastie Boys": (590, 160)}
    scene.step("Do that for every album, and the albums can go. The more albums two people share, the heavier their line.", show(ON, o=0) | {k: {"x": x, "y": y, "c": "who"} for k, (x, y) in room.items()}, show(on, o=0) | {k: {"w": 1 + 3 * n, "o": 0.7, "c": "line"} for k, n in pairs.items()}, ms=1600)
    over = [key[frozenset((BASS, name))] for name in ON[BRIDGE] if name != BASS]
    scene.step("Here it is Ron Carter who ties the two sides. Those three lines are one album: The Low End Theory. In this graph a record is lines, in the other one it is a point.", show(ON[BRIDGE], c="on"), show(over, c="on", o=1, w=5))
    return scene


def to_styles() -> Scene:
    """And once more, as a graph of styles."""
    scene = Scene("And once more, as a graph of styles", 345)
    table, on = on_the_table(STYLES)
    pairs = pairs_of(STYLES)
    scene.step("The same albums, now with their styles below them.", table, on)
    first = [k for k in on if k[0] == "Maiden Voyage"]
    scene.step("Maiden Voyage is Hard Bop and Modal, so those two meet, and that becomes a line.", {"Maiden Voyage": {"c": "on"}, "Hard Bop": {"c": "on"}, "Modal": {"c": "on"}}, show(first, w=5, c="on", o=1) | show([k for k in on if k not in first], o=0.12) | {("Hard Bop", "Modal"): {"w": 6, "c": "on", "o": 1}})
    room = {"Hard Bop": (80, 80), "Modal": (80, 255), "Post Bop": (205, 165), "Jazzy Hip-Hop": (345, 70), "Boom Bap": (345, 265), "Conscious": (440, 165), "Hardcore": (560, 55), "Jazz-Funk": (590, 165), "Cut-up/DJ": (560, 275)}
    scene.step("Do that for every album, and take the albums away. Two families are left.", show(STYLES, o=0) | {k: {"x": x, "y": y, "c": "who"} for k, (x, y) in room.items()}, show(on, o=0) | {k: {"w": 1 + 3 * n, "o": 0.7, "c": "line"} for k, n in pairs.items()}, ms=1600)
    of_jazz = {s for name in JAZZ for s in STYLES[name]}
    assert not [k for k in pairs if len(set(k) & of_jazz) == 1]
    scene.step("Nothing ties one to the other. By its styles The Low End Theory is hip-hop and no more than that. What makes it special is who is on it.", show(STYLES[BRIDGE], c="on"))
    return scene


def number() -> Scene:
    """From weights to one number, with the numbers of the app for the small collection."""
    scene = Scene("How alike by who is on them", 300)
    weight = {k: round(v, 2) for k, v in of_the_app("alike").rarity(ON, len(ON)).items()}
    by_people, _ = how_alike()
    short = {"Herbie Hancock": "Hancock", "Freddie Hubbard": "Hubbard", BASS: "Carter", "Tony Williams": "Williams", "Wayne Shorter": "Shorter", "Phife Dawg": "Phife Dawg", "Ali Shaheed Muhammad": "Ali Shaheed", "Q-Tip": "Q-Tip"}
    start = {"n1": words(20, 40, "Maiden Voyage", a="right"), "n2": words(20, 160, "Speak No Evil", a="right"), "out": words(320, 262, "", big=1)}

    def row(key: str, who: list, y: int, is_even: bool = False) -> dict:
        found, x = {}, 20
        for name in who:
            wide = 110 if is_even else weight[name] * 170
            found[f"{key}{name}"] = {"x": round(x + wide / 2, 1), "y": y, "w": round(wide, 1), "h": 40, "c": "who", "o": 1, "t": short[name], "a": "middle"}
            x += wide + 8
        return found

    shared = [BASS, "Herbie Hancock", "Freddie Hubbard"]
    one, other, third = [*shared, "Tony Williams"], [*shared, "Wayne Shorter"], [BASS, "Q-Tip", "Phife Dawg", "Ali Shaheed Muhammad"]
    assert (set(one), set(other), set(third)) == tuple(set(ON[k]) for k in ("Maiden Voyage", "Speak No Evil", BRIDGE))
    scene.step("Two albums, and who is on them. Everyone counts the same: three of four are shared.", start | row("a", one, 80, True) | row("b", other, 200, True))
    scene.step("But who is on few of your albums says more. Hubbard is on two of the six, Hancock on three and Carter on four, so Carter gets the narrowest block.", row("a", one, 80) | row("b", other, 200))
    both = [(f"a{k}", f"b{k}") for k in shared]
    scene.step("Three of them are on both.", show([k for pair in both for k in pair], c="on"), show(both, w=4, o=1, c="on"))
    scene.step("Set what is shared against all that is there. Williams and Shorter are not shared, and the rest is.", {"out": {"t": f"{by_people['Maiden Voyage', 'Speak No Evil']:.2f}"}})
    new = {k: v | {"c": "on" if k == f"c{BASS}" else "who"} for k, v in row("c", third, 200).items()}
    scene.step("Now with The Low End Theory. It shares only Carter, who is on most of the six, and everyone else is not shared. That is very little.", {"n2": {"t": BRIDGE}, "out": {"t": f"{by_people['Maiden Voyage', BRIDGE]:.2f}"}} | show([f"a{k}" for k in shared[1:]], c="who") | show([f"b{k}" for k in other], o=0) | new, show(both, o=0) | {(f"a{BASS}", f"c{BASS}"): {"w": 4, "o": 1, "c": "on"}})
    return scene


def family() -> Scene:
    """Styles that are family."""
    scene = Scene("Two styles become family", 300)
    alike, names = of_the_app("alike"), list(STYLES)
    styles = {i: set(STYLES[name]) for i, name in enumerate(names)}
    known, kin = alike.style_kinship(styles, {})
    one, other = names.index("Maiden Voyage"), names.index("Speak No Evil")
    by_letter, related = (float(alike.alike_by_style(styles, known, k, len(names))[one, other]) for k in (np.eye(len(known)), kin))
    near = float(kin[known.index("Modal"), known.index("Post Bop")])
    style = lambda x, text, c="g1": {"x": x, "y": 215, "w": 128, "h": 40, "c": c, "t": text, "a": "middle", "o": 1}
    scene.step("Maiden Voyage is Hard Bop and Modal, Speak No Evil is Hard Bop and Post Bop. By the letter they share only Hard Bop, which is on all three jazz records and says little.", {"mv": album(120, 70, "Maiden Voyage"), "sn": album(520, 70, "Speak No Evil"), "mo": style(120, "Modal"), "pb": style(520, "Post Bop"), "out": words(320, 45, f"{by_letter:.2f} alike")}, {("mv", "mo"): {"w": 3, "o": 1, "c": "line"}, ("sn", "pb"): {"w": 3, "o": 1, "c": "line"}})
    scene.step("Miles Smiles is Modal as well as Post Bop. So on your own records these two styles meet.", {"ms": album(320, 120, "Miles Smiles", c="on"), "out": {"o": 0}}, {("ms", "mo"): {"w": 3, "o": 1, "c": "on"}, ("ms", "pb"): {"w": 3, "o": 1, "c": "on"}})
    scene.step(f"The more often that happens, the closer they are family. Here that is {near:.2f}.", {"kin": words(320, 240, f"{near:.2f} family")}, {("mo", "pb"): {"w": 6, "o": 1, "c": "on"}})
    scene.step("A related style counts for a part. So the first two albums are more alike than the letter says, without a book that calls these styles neighbours.", {"ms": {"o": 0.25}, "out": {"o": 1, "t": f"{related:.2f} alike"}}, {("mv", "sn"): {"w": 5, "o": 1, "c": "on"}, ("ms", "mo"): {"o": 0.2}, ("ms", "pb"): {"o": 0.2}})
    return scene


def made_up(qty: int, corners: int, seed: int) -> np.ndarray:
    """How alike the albums of a made-up collection are, with corners that run into each other."""
    rng = np.random.default_rng(seed)
    spots = np.array([(math.cos(a), math.sin(a)) for a in np.arange(corners) * 2 * math.pi / corners])
    at = spots[np.arange(qty) % corners] + rng.normal(0, SPREAD, (qty, 2))
    alike = np.exp(-2.2 * ((at[:, None] - at[None]) ** 2).sum(-1)) * rng.uniform(0.55, 1, (qty, qty))
    alike = np.maximum(alike, alike.T)
    np.fill_diagonal(alike, 0)
    return alike


def strongest(alike: np.ndarray, most: int) -> np.ndarray:
    """Only the strongest lines of each album."""
    kept = np.zeros_like(alike)
    for i, row in enumerate(alike):
        best = np.argsort(-row)[:most]
        kept[i, best] = row[best]
    return np.maximum(kept, kept.T)


def leiden(tied: np.ndarray, resolution: float = 1.0) -> list:
    """The groups, the largest first."""
    one, other = np.nonzero(np.triu(tied))
    graph = ig.Graph(n=len(tied), edges=list(zip(one.tolist(), other.tolist())))
    ig.set_random_number_generator(random.Random(1))
    parts = graph.community_leiden("modularity", weights=tied[one, other].tolist(), resolution=resolution, n_iterations=10)
    return sorted((sorted(p) for p in parts), key=lambda p: (-len(p), p))


def order_of_moves(tied: np.ndarray, found: list) -> dict:
    """In which order the albums end up in their group when they move one by one to where they add the most."""
    n, part, last, clock = len(tied), list(range(len(tied))), {}, 0
    degree, total = tied.sum(1), tied.sum()
    for _ in range(20):
        has_moved = False
        for i in range(n):
            gain = {p: sum(tied[i, j] for j in range(n) if part[j] == p and j != i) - degree[i] * sum(degree[j] for j in range(n) if part[j] == p and j != i) / total for p in set(part)}
            best = max(gain, key=lambda p: (gain[p], -p))
            if best != part[i] and gain[best] > gain[part[i]] + 1e-9:
                part[i], has_moved, clock = best, True, clock + 1
                last[i] = clock
        if not has_moved:
            break
    ranks = {i: k for k, i in enumerate(sorted(range(n), key=lambda i: (last.get(i, 0), i)))}
    return ranks


def together(found: list, centres: list, step: float = 15) -> dict:
    """A place for each album in its group, as the seeds of a sunflower."""
    places = {}
    for group, (x, y) in zip(found, centres):
        for k, i in enumerate(group):
            r, a = step * math.sqrt(k + 0.3), math.radians(137.508 * k)
            places[i] = (round(x + r * math.cos(a), 1), round(y + r * math.sin(a), 1))
    return places


CENTRES = {2: [(180, 180), (460, 180)], 3: [(130, 180), (320, 180), (510, 180)], 4: [(170, 95), (470, 95), (170, 265), (470, 265)], 5: [(110, 95), (320, 95), (530, 95), (210, 265), (430, 265)], 6: [(110, 95), (320, 95), (530, 95), (110, 265), (320, 265), (530, 265)]}
QTY, KEPT, SPREAD = 48, 5, 0.36


def collection() -> tuple:
    """The made-up collection of the pictures about galaxies, with its lines and where the albums start."""
    alike = made_up(QTY, 4, 2)
    rng = np.random.default_rng(3)
    ring = rng.permutation(QTY)
    start = {int(i): (round(320 + 1.45 * r * math.cos(a), 1), round(180 + r * math.sin(a), 1)) for k, i in enumerate(ring) for r, a in [(24 * math.sqrt(k + 0.3), math.radians(137.508 * k))]}
    return alike, strongest(alike, KEPT), start


def groups() -> Scene:
    """Strongest lines, groups, and how fine to look."""
    scene = Scene("Groups come out of the lines", 360)
    alike, tied, start = collection()
    dot = lambda i, x, y: {"x": x, "y": y, "w": 15, "h": 15, "s": 1, "c": "album", "o": 1}
    every = [(i, j) for i, j in combinations(range(QTY), 2) if alike[i, j] > 0.06]
    kept = {(i, j) for i, j in combinations(range(QTY), 2) if tied[i, j] > 0}
    name = lambda k: (f"n{k[0]}", f"n{k[1]}")
    scene.step(f"{QTY} albums. Each is a little like many others: {len(every)} lines, and nothing to see.", {f"n{i}": dot(i, *start[i]) for i in range(QTY)}, {name(k): {"w": round(0.4 + 2 * float(alike[k]), 1), "o": 0.35, "c": "line"} for k in every})
    scene.step(f"Each album keeps only its {KEPT} strongest lines (the app keeps fifteen of each kind). {len(kept)} are left.", {}, {name(k): {"o": 0} for k in every if k not in kept} | {name(k): {"o": 0.8} for k in kept})
    four = leiden(tied)
    assert len(four) == 4, len(four)
    rank = order_of_moves(tied, four)
    colour = {i: f"g{k + 1}" for k, group in enumerate(four) for i in group}
    scene.step("Every album starts alone, and moves to the group where it adds the most ties. That goes on until no move makes it better.", {f"n{i}": {"c": colour[i], "d": rank[i] * 60} for i in range(QTY)}, ms=500)
    inside = {k for k in kept if colour[k[0]] == colour[k[1]]}
    places = together(four, CENTRES[4])
    scene.step(f"Drawn by group you see it: {len(inside)} lines are inside a group, and only {len(kept) - len(inside)} run between two. Nobody told it that there are {len(four)}.", {f"n{i}": {"x": x, "y": y} for i, (x, y) in places.items()}, {name(k): {"o": 0.35} for k in kept - inside}, ms=1600)
    for resolution, say in ((0.2, "Look less closely, and there are {n}: groups that have the most to do with each other become one. The lines did not change."), (2.0, "Look more closely, and there are {n}. None of these is the true number. It is how fine you want to look.")):
        parts = leiden(tied, resolution)
        assert len(parts) in CENTRES and len(parts) != 4, (resolution, len(parts))
        # A group keeps the colour of the one that most of it was in
        new, taken = {}, set()
        for group in parts:
            wish = sorted({colour[i] for i in group}, key=lambda c: -sum(colour[i] == c for i in group))
            new[group[0]] = next(c for c in [*wish, *(f"g{k}" for k in range(1, 7))] if c not in taken)
            taken.add(new[group[0]])
        spots = together(parts, CENTRES[len(parts)])
        scene.step(say.format(n=len(parts)), {f"n{i}": {"x": spots[i][0], "y": spots[i][1], "c": new[g[0]]} for g in parts for i in g}, ms=1600)
    return scene


def still() -> Scene:
    """A new album, with and without dividing again."""
    scene = Scene("A new album comes in", 360)
    alike, tied, _ = collection()
    before = leiden(tied)
    # The album that upsets the division the most, of many tried
    rng, best = np.random.default_rng(8), None
    for _ in range(400):
        i, j = rng.choice(QTY, 2, replace=False)
        row = np.maximum(alike[i], alike[j]) * rng.uniform(0.5, 1, QTY)
        more = np.pad(alike, (0, 1))
        more[QTY, :QTY] = more[:QTY, QTY] = row
        after = leiden(strongest(more, KEPT))
        if len(after) not in (4, 5):
            continue
        # Per new group the old one it has the most of; who is not from there has moved
        was = {a: k for k, group in enumerate(before) for a in group}
        moved = sum(len([a for a in g if a < QTY]) - max(sum(was[a] == k for a in g if a < QTY) for k in range(len(before))) for g in after)
        if best is None or moved > best[0]:
            best = moved, row, after, was
    moved, row, after, was = best
    lines = strongest(np.pad(alike, (0, 1)) + np.pad(np.zeros((QTY, QTY)), (0, 1)), KEPT)
    near = [int(a) for a in np.argsort(-row)[:KEPT]]
    places = together(before, CENTRES[4])
    kept = [(i, j) for i, j in combinations(range(QTY), 2) if lines[i, j] > 0]
    old = {f"n{i}": {"x": x, "y": y, "w": 15, "h": 15, "s": 1, "c": f"g{was[i] + 1}", "o": 1} for i, (x, y) in places.items()}
    new = {"x": 320, "y": 180, "w": 22, "h": 22, "s": 1, "c": "on", "o": 1, "t": "new", "a": "below"}
    scene.step("Your collection is divided, and you know your way in it. Then you buy a record.", old | {"new": new}, {(f"n{i}", f"n{j}"): {"w": 1, "o": 0.3, "c": "line"} for i, j in kept})
    scene.step("Which albums is it the most like?", {}, {("new", f"n{a}"): {"w": 4, "o": 1, "c": "on"} for a in near})
    pull = {k: sum(row[a] for a in near if was[a] == k) / math.sqrt(len(before[k])) for k in range(4)}
    home = max(pull, key=pull.get)
    x, y = CENTRES[4][home]
    edge = 15 * math.sqrt(len(before[home])) + 12
    scene.step("Most of its pull comes from one group. It gets a place at its edge, and nothing else moves.", {"new": {"x": x, "y": round(y + (edge if y < 180 else -edge), 1), "t": ""}})
    # The new groups, each at the old one it has the most of
    spots, free = {}, [k for k in range(4)]
    centres = {}
    for number, group in enumerate(after):
        k = max(free or range(4), key=lambda k: sum(was.get(a) == k for a in group))
        if free:
            free.remove(k)
            centres[number] = CENTRES[4][k], k + 1
        else:
            centres[number] = (320, 180), 5
    for number, group in enumerate(after):
        spots |= {a: (p, centres[number][1]) for a, p in together([group], [centres[number][0]]).items()}
    change = {("new" if a == QTY else f"n{a}"): {"x": p[0], "y": p[1]} | ({} if a == QTY else {"c": f"g{c}"}) for a, (p, c) in spots.items()}
    scene.step(f"Divide everything again, and this one album sends {moved} others to another group. You would have to find them again. So the app waits until one in twenty is new.", change, ms=1800)
    return scene


def bridge() -> Scene:
    """The album that ties two galaxies, by who is on them."""
    scene = Scene("The Low End Theory is the bridge", 320)
    lines, _ = how_alike()
    at = {name: (x, y - 10, "g1" if name in JAZZ else "g2") for name, (x, y) in DRAWN.items()}
    scene.step("The six albums, tied by who is on them. The thicker the line, the more alike.", {k: album(x, y, k, c=c) for k, (x, y, c) in at.items()}, {k: {"w": round(1 + 8 * v, 1), "o": 0.9, "c": "line"} for k, v in lines.items()})
    over = [k for k in lines if len(set(k) & set(JAZZ)) == 1]
    assert len(over) == 3 and all(BRIDGE in k for k in over), over
    scene.step("Three lines run from one side to the other. All of them come from Ron Carter, and all end at The Low End Theory.", {BRIDGE: {"c": "on", "w": 38, "h": 38}}, show(over, c="on", o=1, w=3))
    its = [k for k in lines if BRIDGE in k]
    scene.step("Take that one album away, and by who is on them the two sides have nothing to do with each other.", {BRIDGE: {"o": 0}} | {k: {"x": at[k][0] - 12 if k in JAZZ else at[k][0] + 12} for k in at if k != BRIDGE}, show(its, o=0))
    scene.step("So this is the record that can get someone from one corner to the other.", {BRIDGE: {"o": 1}} | {k: {"x": at[k][0]} for k in at if k != BRIDGE}, show(its, o=1))
    return scene


def way() -> Scene:
    """The shortest way, looking further one step at a time."""
    start, end = "Miles Davis", "Beastie Boys"
    scene = Scene(f"From {start} to the {end}", 370)
    at = {
        start: (58, 170), "Miles Smiles": (150, 170), "Wayne Shorter": (170, 40), "Herbie Hancock": (212, 240), "Tony Williams": (120, 315), BASS: (395, 120),
        "Speak No Evil": (290, 40), "Maiden Voyage": (290, 315), "Freddie Hubbard": (318, 180), BRIDGE: (440, 245),
        "Phife Dawg": (490, 40), "Q-Tip": (495, 145), "Ali Shaheed Muhammad": (520, 305), "Midnight Marauders": (566, 185), "Ill Communication": (572, 85), end: (590, 18),
    }
    points = {k: (album if k in ON else person)(x, y, k) for k, (x, y) in at.items()}
    lines = [(a, p) for a, who in ON.items() for p in who]
    scene.step(f"People are round, albums are square. A line means: is on it. How do you get from {start} to the {end}?", {k: v | {"c": "on"} if k in (start, end) else v for k, v in points.items()}, show(lines, w=2, o=0.5, c="line"))
    reached, here, back = {start}, [start], {}
    texts = ["Look at all albums he is on, and at everyone on those. The other four of the quintet are one step away.", "Then at everyone who is on an album with them. A Tribe Called Quest is two steps away.", "And once more. There they are, in three steps."]
    for say in texts:
        albums = [a for a, who in ON.items() if a not in reached and set(who) & set(here)]
        people = sorted({p for a in albums for p in ON[a]} - reached)
        for a in albums:
            back[a] = next(p for p in ON[a] if p in here)
        for p in people:
            back[p] = next(a for a in albums if p in ON[a])
        scene.step(say, {k: {"c": "g1"} for k in albums} | {k: {"c": "g1" if k != end else "on", "d": 500} for k in people}, {(a, p): {"c": "g1", "w": 4, "o": 1, "d": 0 if p in here else 400} for a in albums for p in ON[a] if p in here or p in people})
        reached |= {*albums, *people}
        here = people
    path = [end]
    while path[-1] != start:
        path.append(back[path[-1]])
    assert path == [end, "Ill Communication", "Q-Tip", BRIDGE, BASS, "Miles Smiles", start], path
    steps = {tuple(k) for k in zip(path, path[1:])} | {tuple(k) for k in zip(path[1:], path)}
    scene.step("Back along the lines, and there is the way: over Miles Smiles, The Low End Theory and Ill Communication. Ron Carter and Q-Tip are the two who make it possible.", {k: {"c": "on"} if k in path else {"c": "album" if k in ON else "who", "o": 0.25} for k in at}, {k: {"c": "on", "w": 6, "o": 1} if k in steps else {"c": "line", "w": 2, "o": 0.12} for k in lines})
    return scene


def earned() -> Scene:
    """How a line of a scene is earned, with the rule of the app."""
    scene = Scene("A scene, album by album", 400)
    at = {"Freddie Hubbard": (75, 60), "Herbie Hancock": (285, 60), BASS: (285, 170), "Tony Williams": (180, 275), "Wayne Shorter": (75, 170), "Miles Davis": (50, 275), "Q-Tip": (345, 265), "Phife Dawg": (185, 355), "Ali Shaheed Muhammad": (325, 355)}
    made = [("Maiden Voyage", "1965", "by Herbie Hancock"), ("Speak No Evil", "1966", "by Wayne Shorter"), ("Miles Smiles", "1967", "by Miles Davis"), (BRIDGE, "1991", "by A Tribe Called Quest"), ("Midnight Marauders", "1993", "by A Tribe Called Quest")]
    texts = [
        "1965: four players are on one album. Once can be chance, so the lines are only faint.",
        "1966: three of them meet again, for another artist. Those three lines are earned.",
        "1967: and again, for a third one. Shorter and Williams earn their lines to piano and bass. Miles Davis is there for the first time.",
        "1991: Ron Carter is on a record with three others. That is once, and a quarter of a century later.",
        "1993: those three are together again, but for the same artist. That is a band, and no scene, so it stays faint.",
    ]
    seen, there = {}, set()
    for number, ((name, year, by), say) in enumerate(zip(made, texts)):
        for pair in combinations(sorted(ON[name]), 2):
            seen.setdefault(pair, []).append((int(year), by))
        lines = {k: {"w": 6, "o": 1, "c": "on"} if is_earned(v) else {"w": 2, "o": 0.45, "c": "line"} for k, v in seen.items()}
        new = {k: person(*at[k], k) for k in ON[name] if k not in there}
        there |= set(new)
        scene.step(say, {k: new.get(k, {}) | ({"w": 34, "h": 34} if k in ON[name] else {"w": 26, "h": 26}) for k in at if k in there} | {f"y{number}": album(405, 40 + 62 * number, f"{year}, {name}", a="right", c="g1"), f"b{number}": words(430, 60 + 62 * number, by, a="right")}, lines)
    held = {p for k, v in seen.items() if is_earned(v) for p in k}
    assert held == {"Herbie Hancock", BASS, "Freddie Hubbard", "Tony Williams", "Wayne Shorter"}, held
    scene.step("The lines that were earned hold five people together. That is a scene: the ones who were on each other's records in those years.", show(held, c="on", w=34, h=34) | show(there - held, o=0.35))
    return scene


def is_earned(met: list) -> bool:
    """Whether two people met often enough: `TOGETHER`, `ARTISTS` and `YEARS` of `scenes.py`."""
    near = [[other for other in met if 0 <= other[0] - one[0] <= 8] for one in met]
    return any(len(found) >= 2 and len({by for _, by in found}) >= 2 for found in near)


def career() -> Scene:
    """From galaxies to tracks, and why the albums by one artist stay together."""
    scene = Scene("The career of a drummer", 350)
    years = {0: 1984, 1: 1988, 2: 1992, 3: 1996, 4: 2001, 5: 2004, 6: 2008, 7: 1999, 8: 2011, 9: 2015}
    other = [7, 8, 9]
    first = [0, 1, 2, 3, 6]
    corners = together([first, [4, 5, *other]], [(170, 160), (470, 160)], 26)
    scene.step("Ten albums with the same drummer, in the two galaxies they belong to.", {f"n{i}": album(x, y, "", c="g1" if i in first else "g2", w=24, h=24) for i, (x, y) in corners.items()} | {"t1": words(170, 285, "one galaxy"), "t2": words(470, 285, "another galaxy")})
    along = lambda i: round(40 + (years[i] - 1984) * 17.5, 1)
    scene.step("Lay them out by year, with a track for each galaxy. It looks as if there were two jobs from 2001 on.", {f"n{i}": {"x": along(i), "y": 110 if i in first else 235} for i in years} | {"t1": {"x": 28, "y": 70, "t": "one galaxy", "a": "right"}, "t2": {"x": 28, "y": 195, "t": "another galaxy", "a": "right"}, **{f"s{y}": words(40 + (y - 1984) * 17.5, 320, str(y)) for y in (1990, 2000, 2010)}}, ms=1500)
    scene.step("But two of those below are by the same band as the ones above. Discogs only gave them another style.", {f"n{i}": {"c": "on"} for i in (4, 5)})
    scene.step("For the drummer that is one job. So the albums by one artist stay on one track, and the track is named after whom they played with.", {f"n{i}": {"y": 110, "c": "g1"} for i in (4, 5)} | {"t1": {"t": "with the band"}, "t2": {"t": "with someone else"}})
    return scene


def sunflower() -> Scene:
    """How the stars of a group get their places."""
    scene = Scene("A group fills up", 360)
    place = lambda k: (round(320 + 19 * math.sqrt(k + 0.3) * math.cos(math.radians(137.508 * k)), 1), round(180 + 19 * math.sqrt(k + 0.3) * math.sin(math.radians(137.508 * k)), 1))
    star = lambda k, **m: {"x": place(k)[0], "y": place(k)[1], "w": 18, "h": 18, "s": 1, "c": "album", "o": 1} | m
    hidden = {f"n{k}": {"x": 320, "y": 180, "w": 18, "h": 18, "s": 1, "c": "album", "o": 0} for k in range(1, 70)}
    scene.step("The album that is the most like all the others gets the middle.", {"n0": star(0, c="on")} | hidden)
    scene.step("The next one goes beside it. Each turns 137.5 degrees further than the one before, as the seeds of a sunflower do.", {f"n{k}": star(k, d=(k - 1) * 450) for k in range(1, 6)}, ms=500)
    scene.step("Go on like that and the circle fills evenly, however many there are. At the edge is what only just belongs to it.", {f"n{k}": star(k, d=(k - 6) * 45, c="album" if k < 55 else "g1") for k in range(6, 70)}, ms=500)
    a, b = min(combinations(range(8, 50), 2), key=lambda p: (math.dist(place(p[0]), place(p[1])) - abs(p[0] - p[1]) * 0.05))
    scene.step("Two that are next to each other need not be alike. They are only about as typical.", {f"n{k}": {"o": 1 if k in (a, b) else 0.35, "c": "on" if k in (a, b) else "album"} for k in range(70)})
    return scene


def springs() -> Scene:
    """A map by springs: the places after each round of pulling, by stress majorization."""
    scene = Scene("Springs pull the map into shape", 370)
    names = ["Swing", "Bop", "Hard Bop", "Modal", "Soul-Jazz", "Funk", "Soul", "Blues", "Blues Rock", "Rock & Roll"]
    kin = {(0, 1): 0.4, (1, 2): 0.6, (2, 3): 0.5, (2, 4): 0.45, (4, 5): 0.4, (5, 6): 0.6, (6, 7): 0.35, (7, 8): 0.5, (8, 9): 0.45, (6, 9): 0.3, (1, 3): 0.35, (0, 7): 0.2}
    graph = ig.Graph(n=len(names), edges=list(kin))
    far = np.array(graph.distances(weights=[1 / math.sqrt(v) for v in kin.values()]))
    # A start where no two names are on each other
    spots = np.random.default_rng(5282).uniform(-1, 1, (len(names), 2)) * far.max() / 4
    weight = np.divide(1, far**2, out=np.zeros_like(far), where=far > 0)
    lap = np.linalg.pinv(np.diag(weight.sum(1)) - weight)
    rounds = [spots]
    for _ in range(60):
        gap = np.sqrt(((spots[:, None] - spots[None]) ** 2).sum(-1))
        ratio = np.divide(weight * far, gap, out=np.zeros_like(gap), where=gap > 0)
        spots = lap @ ((np.diag(ratio.sum(1)) - ratio) @ spots)
        rounds.append(spots)
    # Turned so that it is wide, and all rounds on one scale
    turn = np.linalg.svd(spots - spots.mean(0))[2].T
    rounds = [(r - spots.mean(0)) @ turn for r in rounds]
    low, high = rounds[-1].min(0), rounds[-1].max(0)
    fit = lambda r: [(round(float(np.clip(70 + (x - low[0]) / (high[0] - low[0]) * 500, 45, 595)), 1), round(float(np.clip(45 + (y - low[1]) / (high[1] - low[1]) * 255, 25, 325)), 1)) for x, y in r]
    path = [fit(rounds[k]) for k in (0, 1, 2, 3, 5, 8, 13, 22, 60)]
    scene.step("Ten styles, thrown down anywhere. A line is a spring: short between close family, long between distant cousins.", {f"n{i}": {"x": path[0][i][0], "y": path[0][i][1], "w": 18, "h": 18, "s": 1, "c": "album", "t": t, "a": "below", "o": 1} for i, t in enumerate(names)}, {(f"n{a}", f"n{b}"): {"w": round(1 + 7 * v, 1), "o": 0.7, "c": "line"} for (a, b), v in kin.items()})
    scene.step("Let go. Everything pulls and pushes at once, until it comes to rest.", {f"n{i}": {"x": path[-1][i][0], "y": path[-1][i][1], "p": [p[i] for p in path[1:]]} for i in range(len(names))}, ms=4500)
    scene.step("What is family is together, and Soul-Jazz is in between, as it belongs to both sides.", {"n4": {"c": "on", "w": 26, "h": 26}}, {("n2", "n4"): {"c": "on"}, ("n4", "n5"): {"c": "on"}})
    scene.step("Mirror it, and every distance is the same. So left and right mean nothing on this map, and near and far do.", {f"n{i}": {"x": round(640 - path[-1][i][0], 1)} for i in range(len(names))}, ms=1600)
    return scene


SCENES = {f.__name__: f for f in (counts, points, to_albums, to_people, to_styles, number, family, groups, still, bridge, way, earned, career, sunflower, springs)}


def main() -> None:
    """Writes the scenes."""
    found = {name: make().as_dict() for name, make in SCENES.items()}
    text = json.dumps(found, separators=(",", ":"), ensure_ascii=False)
    OUT.write_text(f"// Made by docs-site/graph_scenes.py: change it there\nwindow.GRAPH_SCENES = {text};\n", encoding="utf-8")
    print(f"{len(found)} scenes, {OUT.stat().st_size // 1024} KB")
    for name, scene in found.items():
        print(f"  {name}: {len(scene['steps'])} steps")


if __name__ == "__main__":
    main()

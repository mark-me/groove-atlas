"""The lines of the explorer for a moment without a reason to tell: you chose a star yourself, you go back, or nobody knows who is there.

What happened is always said too, so a line needs no explanation. The logbook keeps the short name of a line and not its text: so it can be worded
in another way, and one that is not here any more is left out.
"""

import random

# By the moment: the plain lines, and those that are from somewhere else
LINES = {
    "chosen": (
        {
            "beaten-path": "Going off the beaten path", "no-map": "No map for this one", "leap": "A leap in the dark", "because": "Just because you can",
            "off-charts": "Off the charts", "nose": "Following your nose", "nobody": "Nobody told you to go here", "uncharted": "Uncharted, and why not",
            "hunch": "You had a hunch",
        },
        {
            # Monkey Island, Peter Pan, Sun Ra, Pink Floyd, Monty Python, Back to the Future, The Wizard of Oz, Alice in Wonderland,
            # The Hitchhiker's Guide to the Galaxy, and old sea charts
            "monkey": "Look behind you, a three-headed monkey!", "second-star": "Second star to the right, and straight on till morning",
            "space": "Space is the place", "controls": "Set the controls for the heart of the sun", "different": "And now for something completely different",
            "roads": "Where you’re going, you don’t need roads", "kansas": "We’re not in Kansas anymore", "curiouser": "Curiouser and curiouser",
            "panic": "Don’t panic", "dragons": "Here be dragons",
        },
    ),
    "back": (
        {"familiar": "Back to familiar ground", "feeling": "Once more, with feeling", "left": "You left something here"},
        # The Hobbit, The Terminator, and nearly Casablanca
        {"there-and-back": "There and back again", "be-back": "I’ll be back", "sam": "Play it again, Sam"},
    ),
}
# For as long as you do not know who it is
SIGNAL = "Take me to your leader"


def says(moment: str | None, line: str | None) -> str | None:
    """The text of a line, None when there is no such line for the moment.

    Args:
        moment (str | None): The `kind` of a stop.
        line (str | None): The short name of the line. It comes from an address or from a file that someone can change.
    """
    return next((some[line] for some in LINES.get(moment, ()) if isinstance(line, str) and line in some), None)


def next_lines(stops: list, just_now: str | None = None) -> dict:
    """A line for each moment that can come next. About half of them are from somewhere else, and none is that of the last time.

    Args:
        stops (list): The stops of the journey, as `journey.py` has them.
        just_now (str | None): The line of a stop that is not among them yet.

    Returns:
        dict: By the moment the `text`, with the short name (`key`) for the logbook. That of an unknown signal has none, as it is not kept.
    """
    found = {"signal": {"text": SIGNAL}}
    for moment, kinds in LINES.items():
        before = {just_now, next((stop["line"] for stop in reversed(stops) if stop.get("kind") == moment and isinstance(stop.get("line"), str)), None)}
        key = random.choice([one for one in random.choice(kinds) if one not in before])
        found[moment] = {"key": key, "text": says(moment, key)}
    return found

"""Tests for static/player.js: what the page says of a video that does not start.

Node runs it, with a page of its own and a clock that only goes on when the test says so.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

PLAYER = Path(__file__).parents[1] / "src" / "app_explorer" / "static" / "player.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="Node is not installed")

PAGE = """
import { readFileSync } from 'node:fs';
let now = 0, timers = new Map(), number = 0;
const later = every => (what, after) => { timers.set(++number, { what, at: now + after, every: every && after }); return number; };
globalThis.setTimeout = later(false);
globalThis.setInterval = later(true);
globalThis.clearTimeout = globalThis.clearInterval = id => timers.delete(id);
Date.now = () => now;
// The clock goes on, a tenth of a second at a time
const wait = seconds => {
    for (const end = now + seconds * 1000; now < end;) {
        now += 50;
        for (const [id, timer] of [...timers]) if (timers.has(id) && timer.at <= now) {
            if (timer.every) timer.at += timer.every; else timers.delete(id);
            timer.what();
        }
    }
};
const hears = new Set();
globalThis.addEventListener = (_, hear) => hears.add(hear);
globalThis.removeEventListener = (_, hear) => hears.delete(hear);
globalThis.location = { origin: 'http://here' };
globalThis.document = { createElement: () => {
    const frame = { isConnected: true, contentWindow: { postMessage() {} }, addEventListener: (_, load) => { frame.load = load; } };
    return frame;
} };
const { playerOf, silence } = await import('data:text/javascript,' + encodeURIComponent(readFileSync(process.argv[1], 'utf8')));
const said = [];
const texts = silence(text => said.push(text));
const video = () => {
    const frame = playerOf('id', 'title', {
        onPlaying: () => { said.push('plays'); texts.plays(); }, onEnded: () => said.push('ended'), onFailed: () => said.push('failed'),
        onSilent: () => texts.silent(),
    });
    frame.load();
    const tell = what => [...hears].forEach(hear => hear({ origin: 'https://www.youtube-nocookie.com', source: frame.contentWindow, data: JSON.stringify(what) }));
    return { frame, state: info => tell({ event: 'onStateChange', info }), error: () => tell({ event: 'onError', info: 150 }) };
};
"""
PRESS_PLAY = "Does it not start by itself? Then press play on the screen."
VPN = "Does nothing play? YouTube may not trust your connection. Turning a VPN off can help."


def said(script: str) -> list:
    """What came of a script with videos, in order: what the players called, and what the page says."""
    done = subprocess.run(
        [NODE, "--input-type=module", "-e", f"{PAGE}\n{script}\nconsole.log(JSON.stringify(said));", str(PLAYER)], capture_output=True, text=True, timeout=30
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_a_video_that_stays_silent_is_said_once_and_not_skipped():
    assert said("video(); wait(9);") == []
    # Neither ended nor failed, which are what goes on to the next
    assert said("video(); wait(120);") == [PRESS_PLAY]
    # It answers, but does not start
    assert said("video().state(-1); wait(120);") == [PRESS_PLAY]


def test_a_video_that_waits_for_a_press_on_play_still_plays():
    assert said("const one = video(); wait(20); one.state(1); wait(60); one.state(0);") == [PRESS_PLAY, "plays", "", "ended"]


def test_after_two_silent_ones_it_names_the_vpn_until_something_plays():
    script = "video().frame.isConnected = false; const gone = now; const one = video(); wait(20); one.frame.isConnected = false; const two = video(); wait(20);"
    assert said(script) == [PRESS_PLAY, VPN]
    assert said(f"{script} two.state(1); two.state(1); wait(60); two.frame.isConnected = false; video(); wait(20);") == [
        PRESS_PLAY, VPN, "plays", "", "plays", PRESS_PLAY,
    ]


@pytest.mark.parametrize(
    ("what", "says"),
    [
        ("one.state(1); wait(5); one.state(2);", ["plays"]),
        ("one.error();", ["failed"]),
        ("one.state(1); one.state(0);", ["plays", "ended"]),
        ("one.frame.isConnected = false;", []),
    ],
    ids=["paused", "error", "ended", "switched off"],
)
def test_one_that_played_failed_or_is_gone_is_not_silent(what, says):
    assert said(f"const one = video(); wait(2); {what} wait(120);") == says

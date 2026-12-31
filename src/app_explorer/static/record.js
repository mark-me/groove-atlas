// The page of a record: one side of the turntable at a time, the television, and the first of the people on it
import { television } from './television.js';

const sides = [...document.querySelectorAll('.turntable-side')];
const turns = document.querySelector('.turntable-turn');

function choose(side, track) {
    side.querySelectorAll('[data-track]').forEach(button => {
        const on = button.dataset.track === track;
        button.setAttribute('aria-pressed', on);
        button.closest('li').classList.toggle('is-on', on);
        if (on) side.querySelector('.turntable-arm').setAttribute('d', button.dataset.arm);
    });
    side.querySelectorAll('[data-ring]').forEach(ring => ring.classList.toggle('is-on', ring.dataset.ring === track));
}

function turn(place) {
    sides.forEach(side => { side.hidden = side.dataset.side !== place; });
    turns.querySelectorAll('[data-turn]').forEach(button => { button.hidden = button.dataset.turn === place; });
}

sides.forEach(side => side.addEventListener('click', event => {
    const part = event.target.closest('[data-track], [data-ring]');
    if (!part) return;
    // With the television on, a track is a channel
    if (!changeChannel(part.closest('li'))) choose(side, part.dataset.track ?? part.dataset.ring);
}));

if (turns) {
    turns.hidden = false;
    turn('0');
    turns.addEventListener('click', event => {
        const place = event.target.closest('[data-turn]')?.dataset.turn;
        if (!place) return;
        turn(place);
        // The button that had the focus is gone
        const side = sides[place];
        (side.querySelector('[data-track]') ?? turns.querySelector('button:not([hidden])')).focus({ preventScroll: true });
    });
}

const changeChannel = television(link => {
    const track = link.closest('li').querySelector('[data-track]');
    const side = link.closest('.turntable-side');
    if (side?.hidden) turn(side.dataset.side);
    if (track) choose(side, track.dataset.track);
}, () => turns?.querySelector('button:not([hidden])'));

const players = document.querySelector('.players');
const all = document.querySelector('[data-all]');
if (all) {
    // How many are first is in record.css, as it differs on a phone
    players.classList.add('is-short');
    all.hidden = false;
    all.addEventListener('click', () => {
        const next = [...players.children].find(person => !person.offsetParent);
        players.classList.remove('is-short');
        all.hidden = true;
        next?.querySelector('a').focus({ preventScroll: true });
    });
}

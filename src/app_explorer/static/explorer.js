// The explorer: each place you choose comes on the page without loading it anew, and is a stop of the logbook.
// Without this the links work too, and the logbook stays as it is. Behind it is the sky, when the browser can draw it
import { Sky } from './sky.js';
import { Road } from './road.js';
import { Sheets, narrow } from './sheets.js';
import { Sound } from './sound.js';

const place = document.getElementById('place');
const leave = document.getElementById('leave');
const ASK = { 'X-Groove-Atlas': '1' };
// Each choice has a number: of quick ones only the last counts, as answers can come back in another order
let chosen = 0;
// The stops are kept one after the other
let keeping = Promise.resolve();
let sky = null;
let sheets = null;
let road = null;
const sound = place && new Sound(document.getElementById('sound'), () => sky?.flight ?? null);
// The window to choose a track in says which one you hear, when that is of the album where you are. Before sets.js opens it
document.addEventListener('click', event => {
    const button = event.target.closest?.('#add-album');
    if (button) button.dataset.setWindow = sound?.windowOf(placeOf(place)) ?? button.dataset.setWindow.replace(/&heard=.*/, '');
}, true);
const goals = document.getElementById('course'), again = document.getElementById('begin-again');
const seeAll = document.getElementById('see-all');
const seeRoad = document.getElementById('see-road');

// Back leads to the page someone came from, also after going from star to star
const from = document.referrer && new URL(document.referrer);
if (from && from.origin === location.origin && !/^\/(explore|login)\b/.test(from.pathname)) sessionStorage.setItem('explorer-from', from.pathname + from.search);
leave.href = sessionStorage.getItem('explorer-from') ?? leave.href;

function say(text) {
    let line = document.getElementById('explorer-problem');
    if (!line) {
        line = Object.assign(document.createElement('p'), { id: 'explorer-problem' });
        line.className = 'explorer-problem';
        line.setAttribute('role', 'alert');
        document.querySelector('.explorer-bar').after(line);
    }
    line.textContent = text;
}

// Gives the page what is at an address. Only then it becomes a stop, if that is what was chosen: of two quick
// choices the first is none. With a `trip` the ship flies there, and the page is asked for meanwhile
async function go(address, isStop, focus, trip = null) {
    // The logbook keeps which line was said
    if (trip?.line?.key) address += `&line=${trip.line.key}`;
    const nth = ++chosen;
    // It makes room for where you go: a flight leaves from there
    road?.close(!trip);
    const wasOpen = ['log', 'songs'].filter(part => document.getElementById(part)?.open);
    place.setAttribute('aria-busy', 'true');
    let problem = 'The app cannot be reached. You are still where you were.';
    const before = placeOf(place);
    const flight = sky && trip && sky.here?.star.nth !== trip.star ? sky.fly(trip) : null;
    // Other ways, another choice of them and all stops of the logbook are on the same place
    const isElsewhere = focus === 'star';
    let told = null, hasTold = false;
    if (isElsewhere) sound?.leave();
    if (flight) {
        place.hidden = true;
        sheets.show('sky');
    }
    try {
        const answer = await fetch(address, { headers: ASK });
        if (nth !== chosen) return;
        // The login has ended: loading the page again leads to that, and back
        if (answer.status === 401) return location.reload();
        if (!answer.ok || !answer.headers.get('Content-Type')?.startsWith('text/html')) {
            problem = answer.status === 404 ? 'That album is not among the stars any more. You are still where you were.' : 'That did not work. You are still where you were.';
            throw new Error(problem);
        }
        const text = await answer.text();
        if (nth !== chosen) return;
        if (isElsewhere) {
            const next = placeOf(new DOMParser().parseFromString(text, 'text/html'));
            // At the star where you were it is the album that you chose, and not the artist
            const isAlbum = next.star === before.star && `${next.type}-${next.id}` !== `${before.type}-${before.id}`;
            told = sound?.go({ ...next, person: new URL(answer.url).searchParams.get('person'), isAlbum, isSecret: !!flight && !!trip.isHidden });
            told?.then(() => { hasTold = true; });
        }
        await flight;
        if (nth !== chosen) return;
        place.innerHTML = text;
        place.hidden = false;
        lookAround(false);
        place.querySelector('.explorer-panel').scrollTop = 0;
        document.getElementById('explorer-problem')?.remove();
        // The address is that of the place alone: how you came there is in the logbook
        const { type, id, name } = place.querySelector('[data-star]').dataset;
        const plain = `/explore/${type}/${id}`;
        if (plain !== location.pathname) history.pushState(null, '', plain);
        else if (location.search) history.replaceState(null, '', plain);
        document.title = `Groove Atlas - ${name} - Galactic Groove`;
        ready();
        sky?.show(here());
        sound?.land();
        for (const part of focus === 'star' ? [] : wasOpen) {
            const list = document.getElementById(part);
            if (list) list.open = true;
        }
        const target = document.getElementById(focus);
        target?.focus({ preventScroll: focus === 'star' });
        // Behind the sky it cannot have the focus, so what is there is said
        if (sheets && narrow.matches && !sheets.isOpen) {
            sheets.buttons[0].focus();
            document.getElementById('where').textContent = `You are at ${name}, with ${place.querySelector('.explorer-album h2').textContent}`;
        }
        if (focus === 'star') scrollTo(0, 0);
        if (isStop) {
            const asStop = () => { keeping = keeping.then(() => nth === chosen && keep(answer.url, nth)); };
            asStop();
            // Discogs answered only after the landing, and says what someone did here
            if (!hasTold) told?.then(tells => { if (tells && nth === chosen) asStop(); });
        }
    } catch {
        if (nth !== chosen) return;
        // Also when an earlier choice had it leave
        if (flight || sky?.isFlying) sky.goBack();
        if (isElsewhere) sound?.goBack();
        place.hidden = false;
        say(problem);
    } finally {
        if (nth === chosen) place.removeAttribute('aria-busy');
    }
}

// Writes the stop, and shows the logbook with it
async function keep(address, nth) {
    try {
        const answer = await fetch(address, { method: 'POST', headers: ASK });
        if (!answer.ok) throw new Error(`The app answers ${answer.status}`);
        const now = new DOMParser().parseFromString(await answer.text(), 'text/html');
        if (nth !== chosen) return;
        const wrong = now.querySelector('.explorer-panel > .alert'), log = now.getElementById('log'), before = document.getElementById('log');
        if (wrong && !place.querySelector('.explorer-panel > .alert')) place.querySelector('.explorer-panel').prepend(wrong);
        const why = now.querySelector('.explorer-why'), whyBefore = place.querySelector('.explorer-why');
        if (why && whyBefore) whyBefore.replaceWith(why);
        if (!log) return;
        log.open = before?.open ?? false;
        const hasFocus = before?.contains(document.activeElement);
        if (before) before.replaceWith(log);
        else place.querySelector('.provided').before(log);
        place.querySelector('[data-star]').toggleAttribute('data-road', !!now.querySelector('[data-road]'));
        ready();
        if (hasFocus) document.getElementById('log-title').focus();
    } catch {
        if (nth === chosen) say('This stop is not in the logbook, as the app cannot be reached.');
    }
}

// Which star and album a page is of
const placeOf = page => ({ ...page.querySelector('[data-star]').dataset });

const here = () => JSON.parse(document.getElementById('sky-here').textContent);

// All there is, without the panel, or where you are
function lookAround(isAll) {
    if (!sky) return;
    seeAll.setAttribute('aria-pressed', isAll);
    sky.seeAll(isAll);
    if (place) place.hidden = isAll;
}

// What was chosen in the sky
function travel({ way, album, star }) {
    if (way !== undefined) place.querySelectorAll('.way')[way]?.click();
    else if (album) go(`/explore/${album.type}/${album.id}?kind=chosen`, true, 'star');
    else if (place) go(`/explore/star/${star.id}?kind=chosen`, true, 'star', { star: star.nth, name: star.name, why: `You chose ${star.name} yourself`, line: here().lines.chosen });
    else location.assign(`/explore/star/${star.id}?kind=start`);
}

// Where a link in the panel leads, for the flight. None for another album of the same star
function tripOf(link) {
    if (link.classList.contains('way')) {
        const way = here().ways[[...place.querySelectorAll('.way')].indexOf(link)];
        return way?.isHidden ? { ...way, line: here().lines.signal } : way;
    }
    // A song that they have too
    if (link.dataset.fly) return { star: Number(link.dataset.fly), kind: 'song', name: link.textContent, why: link.dataset.why, from: place.querySelector('.explorer-album h2').textContent, to: link.dataset.to };
    return link.dataset.back ? { star: Number(link.dataset.back), name: link.textContent, why: `Back to ${link.textContent}`, line: here().lines.back } : null;
}

function ready() {
    const begin = document.getElementById('begin-log');
    if (begin) begin.hidden = !again?.showModal;
    const course = document.getElementById('course-buttons');
    if (course) course.hidden = !goals?.showModal;
    const add = document.getElementById('add-album');
    if (add) add.hidden = !goals?.showModal;
    // The road is the logbook too, from the second star on
    seeRoad.hidden = !road || !place.querySelector('[data-road]');
    document.getElementById('explorer').classList.toggle('has-road', !seeRoad.hidden);
}

// Sets a course to a star, or drops it. The ways are then others, and where you are is the same
async function steer(star) {
    let problem = 'The app cannot be reached, so nothing has changed.';
    try {
        const answer = await fetch('/explore/course', { method: 'POST', headers: ASK, body: new URLSearchParams(star ? { star } : {}) });
        if (answer.status === 401) return location.reload();
        if (answer.ok) {
            goals.close();
            return await go(location.pathname, false, 'ways-of');
        }
        problem = answer.headers.get('Content-Type')?.startsWith('application/json') ? (await answer.json()).problem : 'That did not work. Nothing has changed.';
    } catch { /* What it says already fits */ }
    if (goals.open) document.getElementById('course-problem').textContent = problem;
    else say(problem);
}

function openGoals() {
    document.getElementById('goals').replaceChildren();
    document.getElementById('course-problem').textContent = '';
    goals.querySelector('form').reset();
    goals.showModal();
    goals.querySelector('input').focus();
}

// Asks it in a window, with what you found and would lose
async function askToBegin(address) {
    const what = again.querySelector('[data-what]'), problem = again.querySelector('[data-problem]'), see = again.querySelector('[data-see]');
    what.textContent = 'The stops of this journey go.';
    problem.textContent = '';
    see.hidden = true;
    try {
        const answer = await fetch('/explore/brought', { headers: ASK });
        if (answer.status === 401) return location.reload();
        if (answer.ok) what.innerHTML = await answer.text();
    } catch { /* Beginning anew says it too */ }
    see.hidden = !what.querySelector('[data-brought]');
    again.dataset.begin = address;
    again.showModal();
    again.querySelector('[data-close]').focus();
}

async function beginAgain() {
    let problem = 'The app cannot be reached, so nothing has changed.';
    try {
        const answer = await fetch(again.dataset.begin, { method: 'POST', headers: ASK });
        if (answer.ok) return location.assign('/explore/');
        problem = (await answer.json()).problem;
    } catch { /* What it says already fits */ }
    again.querySelector('[data-problem]').textContent = problem;
}

// On the road, where each leads to its stop. Without a sky there is none, and they are in the window
function showBrought() {
    if (!road || sky.isFlying) {
        again.querySelector('[data-brought]').hidden = false;
        again.querySelector('[data-see]').hidden = true;
        again.querySelector('[data-close]').focus();
        return;
    }
    again.close();
    if (road.isOpen) road.show('brought');
    else road.open('', false, 'brought');
}

if (place) {
    ready();
    // A door of the app, such as Fly from here: that place is a stop too
    if (new URLSearchParams(location.search).has('kind')) go(location.pathname + location.search, true, 'star');
    else sound?.go(placeOf(place));
    place.addEventListener('click', event => {
        const begin = event.target.closest('#begin-log');
        if (begin) return void askToBegin(begin.dataset.begin);
        if (event.target.closest('#set-course')) return openGoals();
        if (event.target.closest('#drop-course')) return void steer(null);
        const link = event.target.closest('a');
        // In another tab, or a page of the app itself
        if (!link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        const isPart = ['again', 'log', 'only'].some(name => name in link.dataset);
        if (!isPart && !new URL(link.href).searchParams.has('kind')) return;
        event.preventDefault();
        if (sky?.isFlying) return;
        go(link.href, !isPart, 'again' in link.dataset ? 'other-ways' : 'log' in link.dataset ? 'log-title' : 'only' in link.dataset ? 'ways-of' : 'star', isPart ? null : tripOf(link));
    });
    goals.addEventListener('click', event => {
        const goal = event.target.closest('[data-goal]');
        if (goal) steer(goal.dataset.goal);
        else if (event.target === goals || event.target.closest('[data-close]')) goals.close();
    });
    again.addEventListener('click', event => {
        if (event.target.closest('[data-yes]')) beginAgain();
        else if (event.target.closest('[data-see]')) showBrought();
        else if (event.target === again || event.target.closest('[data-close]')) again.close();
    });
    goals.querySelector('form').addEventListener('submit', event => {
        event.preventDefault();
        goals.querySelector('[data-goal]')?.focus();
    });
    // Back and forward in the browser show a place again, and are no stop
    addEventListener('popstate', () => go(location.pathname + location.search, false, 'star'));
}

const isField = target => target.matches?.('input, textarea, select, [contenteditable]');
document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
    // A window over the page has the keys, and Escape closes it
    if (document.querySelector('dialog[open]')) return;
    if (event.key === 'Escape') {
        // With something open it only closes that
        if (sky?.isFlying) return;
        if (road?.isOpen) {
            road.close(true);
            return;
        }
        if (seeAll.getAttribute('aria-pressed') === 'true') {
            seeAll.click();
            return;
        }
        if (sheets?.isOpen) {
            sheets.close();
            return;
        }
        const open = document.querySelector('.explorer-songs[open], .explorer-log[open]');
        if (open) {
            open.open = false;
            open.querySelector('summary').focus();
        } else if (!document.querySelector(':popover-open')) location.assign(leave.href);
        return;
    }
    if (isField(event.target) || !place || place.hidden) return;
    if (/^[1-5]$/.test(event.key)) place.querySelectorAll('.way')[event.key - 1]?.click();
    else if (event.key.toLowerCase() === 'o') document.getElementById('other-ways')?.click();
});

function addRoad() {
    const root = document.getElementById('road');
    let scrolled = 0;
    road = new Road(root, sky, {
        say,
        fly: (stop, isSet) => go(`/explore/${stop.type}/${stop.id}?kind=back`, true, 'star', { star: stop.place, name: stop.name, why: `${isSet ? 'For your set: ' : 'Back to '}${stop.name}`, line: isSet ? null : here().lines.back }),
        onOpen() {
            scrolled = place.querySelector('.explorer-panel').scrollTop;
            seeAll.setAttribute('aria-pressed', false);
            seeRoad.setAttribute('aria-pressed', true);
            place.hidden = true;
            sheets.show('road');
        },
        onClose(isBack) {
            seeRoad.setAttribute('aria-pressed', false);
            sheets.show('sky');
            place.hidden = false;
            place.querySelector('.explorer-panel').scrollTop = scrolled;
            if (isBack) (narrow.matches ? sheets.buttons[0] : seeRoad).focus({ preventScroll: true });
        },
    });
    seeRoad.addEventListener('click', () => {
        if (sky.isFlying) return;
        if (road.isOpen) road.close(true);
        else road.open();
    });
    root.addEventListener('click', event => {
        const begin = event.target.closest('[data-begin]');
        if (begin) askToBegin(begin.dataset.begin);
    });
}

// The panel is there at once, and the sky when all stars are
const root = document.getElementById('sky');
Sky.on(root, travel).then(found => {
    if (!found) return;
    sky = found;
    sky.screen = document.getElementById('sound');
    root.hidden = false;
    document.documentElement.classList.add('has-sky');
    if (!place) return;
    sheets = new Sheets(document.getElementById('explorer'), document.getElementById('sound'), () => { if (!sky.isFlying) lookAround(false); });
    sky.show(here());
    addRoad();
    ready();
    seeAll.hidden = false;
    seeAll.addEventListener('click', () => {
        if (sky.isFlying) return;
        road.close(false);
        lookAround(seeAll.getAttribute('aria-pressed') !== 'true');
        sheets.show('sky');
    });
}).catch(error => console.warn('The sky cannot be drawn', error));

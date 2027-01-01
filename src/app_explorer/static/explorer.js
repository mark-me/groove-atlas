// The explorer: each place you choose comes on the page without loading it anew, and is a stop of the logbook.
// Without this the links work too, and the logbook stays as it is
const place = document.getElementById('place');
const leave = document.getElementById('leave');
const ASK = { 'X-Groove-Atlas': '1' };
// Each choice has a number: of quick ones only the last counts, as answers can come back in another order
let chosen = 0;
// The stops are kept one after the other
let keeping = Promise.resolve();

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
// choices the first is none
async function go(address, isStop, focus) {
    const nth = ++chosen;
    const hadLog = document.getElementById('log')?.open;
    place.setAttribute('aria-busy', 'true');
    let problem = 'The app cannot be reached. You are still where you were.';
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
        place.innerHTML = text;
        document.getElementById('explorer-problem')?.remove();
        // The address is that of the place alone: how you came there is in the logbook
        const { type, id, name } = place.querySelector('[data-star]').dataset;
        const plain = `/explore/${type}/${id}`;
        if (plain !== location.pathname) history.pushState(null, '', plain);
        else if (location.search) history.replaceState(null, '', plain);
        document.title = `Groove Atlas - ${name} - The explorer`;
        ready();
        if (hadLog && focus !== 'star' && document.getElementById('log')) document.getElementById('log').open = true;
        const target = document.getElementById(focus);
        target?.focus({ preventScroll: focus === 'star' });
        if (focus === 'star') scrollTo(0, 0);
        if (isStop) keeping = keeping.then(() => nth === chosen && keep(address, nth));
    } catch {
        if (nth === chosen) say(problem);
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
        if (!log) return;
        log.open = before?.open ?? false;
        const hasFocus = before?.contains(document.activeElement);
        if (before) before.replaceWith(log);
        else place.querySelector('.provided').before(log);
        ready();
        if (hasFocus) document.getElementById('log-title').focus();
    } catch {
        if (nth === chosen) say('This stop is not in the logbook, as the app cannot be reached.');
    }
}

function ready() {
    const begin = document.getElementById('begin-log');
    if (begin) begin.hidden = false;
}

async function beginAgain(button) {
    if (!confirm('Begin a new log? The stops of this journey go. What you look for stays on your list.')) return;
    let problem = 'The app cannot be reached, so nothing has changed.';
    try {
        const answer = await fetch(button.dataset.begin, { method: 'POST', headers: ASK });
        if (answer.ok) return location.assign('/explore/');
        problem = (await answer.json()).problem;
    } catch { /* What it says already fits */ }
    say(problem);
}

if (place) {
    ready();
    // A door of the app, such as Fly from here: that place is a stop too
    if (new URLSearchParams(location.search).has('kind')) go(location.pathname + location.search, true, 'star');
    place.addEventListener('click', event => {
        const begin = event.target.closest('#begin-log');
        if (begin) return void beginAgain(begin);
        const link = event.target.closest('a');
        // In another tab, or a page of the app itself
        if (!link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        const isPart = 'again' in link.dataset || 'log' in link.dataset;
        if (!isPart && !new URL(link.href).searchParams.has('kind')) return;
        event.preventDefault();
        go(link.href, !isPart, 'again' in link.dataset ? 'other-ways' : 'log' in link.dataset ? 'log-title' : 'star');
    });
    // Back and forward in the browser show a place again, and are no stop
    addEventListener('popstate', () => go(location.pathname + location.search, false, 'star'));
}

const isField = target => target.matches?.('input, textarea, select, [contenteditable]');
document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
    if (event.key === 'Escape') {
        // With something open it only closes that
        const open = document.querySelector('.explorer-log[open]');
        if (open) {
            open.open = false;
            open.querySelector('summary').focus();
        } else if (!document.querySelector('dialog[open], :popover-open')) location.assign(leave.href);
        return;
    }
    if (isField(event.target) || !place) return;
    if (/^[1-5]$/.test(event.key)) place.querySelectorAll('.way')[event.key - 1]?.click();
    else if (event.key.toLowerCase() === 'o') document.getElementById('other-ways')?.click();
});

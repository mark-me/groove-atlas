// The universe: says which album a star is, and lights up what ties two galaxies. Stars and lines are
// small, so it takes the one closest to the pointer, and a star before a line. Opening a galaxy, the card
// of an album and lighting up an artist come from the server, which puts another picture in place of this one
import { oneStop } from './one_stop.js';

const get = id => document.getElementById(id);
const REACH = 18;
const REACH_LINE = 10;
const MISSED = 'groove-atlas-missed';
// These are of the page, and stay when there is another picture
let bundles;
let names;
// And these are of the picture
let universe;
let tip;
let card;
let stars;
let byId;
let places = null;
let lines = null;
let pointed = null;
let tied = null;
let cameFrom = null;
let byFinger = false;
// Goes through the years by itself
let playing = null;
// What to do once the next picture is there
let next = null;

// Where the stars and the lines are, from the left top of the picture. Of the two sets of lines one is there
function measure() {
    const corner = universe.getBoundingClientRect();
    places = stars.map(star => {
        const box = (star.firstElementChild ?? star).getBoundingClientRect();
        return { star, x: box.x + box.width / 2 - corner.x, y: box.y + box.height / 2 - corner.y, r: box.width / 2 };
    });
    const svg = [...universe.querySelectorAll('.universe-lines')].find(one => one.getClientRects().length);
    const scale = svg ? svg.clientWidth / svg.viewBox.baseVal.width : 1;
    lines = [...svg?.querySelectorAll('path') ?? []].map(path => {
        const long = path.getTotalLength();
        const points = Array.from({ length: 25 }, (_, n) => path.getPointAtLength(long * n / 24));
        return { bundle: Number(path.parentNode.dataset.bundle), points: points.map(({ x, y }) => [x * scale, y * scale]) };
    });
}

function awayFrom([x1, y1], [x2, y2], x, y) {
    const [wide, high] = [x2 - x1, y2 - y1];
    const part = Math.max(0, Math.min(1, ((x - x1) * wide + (y - y1) * high) / (wide ** 2 + high ** 2 || 1)));
    return Math.hypot(x - x1 - part * wide, y - y1 - part * high);
}

// What is closest: a star, or the number of a bundle
function closest(event) {
    if (!places) measure();
    const corner = universe.getBoundingClientRect();
    const [x, y] = [event.clientX - corner.x, event.clientY - corner.y];
    let found = null;
    let least = REACH;
    // Between all galaxies only those that are lit up count
    const onlyLit = universe.matches('.has-lit:not(.is-opened)');
    for (const place of places) {
        if (onlyLit && !place.star.classList.contains('is-lit')) continue;
        const away = Math.hypot(x - place.x, y - place.y) - place.r;
        if (away < least) [found, least] = [place.star, away];
    }
    if (found) return found;
    least = REACH_LINE;
    for (const { bundle, points } of lines) {
        for (let n = 1; n < points.length; n++) {
            const away = awayFrom(points[n - 1], points[n], x, y);
            if (away < least) [found, least] = [bundle, away];
        }
    }
    return found;
}

// From the open star that is chosen to the albums in the picture that it belongs with
function drawBelongs() {
    universe.querySelector('.universe-belongs')?.remove();
    if (!universe.querySelector('.is-missed.is-open')) return;
    if (!places) measure();
    const from = places.find(place => place.star.matches('.is-missed.is-open'));
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'universe-belongs');
    svg.setAttribute('aria-hidden', 'true');
    places.filter(place => place.star.classList.contains('is-near')).forEach(to => {
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        const part = from.r / Math.hypot(to.x - from.x, to.y - from.y);
        // From its edge, as it is open
        const [x1, y1] = [from.x + (to.x - from.x) * part, from.y + (to.y - from.y) * part];
        Object.entries({ x1, y1, x2: to.x, y2: to.y }).forEach(([name, value]) => line.setAttribute(name, value));
        svg.append(line);
    });
    // Below the stars
    universe.prepend(svg);
}

// Takes the open stars away, or asks for the picture that has them. The choice stays in this browser
function switchMissed() {
    const isOn = localStorage.getItem(MISSED) !== 'off';
    localStorage.setItem(MISSED, isOn ? 'off' : 'on');
    const hasCard = universe.querySelector('.is-missed.is-open');
    go(hasCard ? get('universe-close').getAttribute('href') : location.pathname + location.search, () => get('universe-missed').focus({ preventScroll: true }));
}

function setUpMissed() {
    const button = get('universe-missed');
    if (!button) return;
    // Who comes to an album that they miss wants to see it
    if (universe.querySelector('.is-missed.is-open')) localStorage.setItem(MISSED, 'on');
    const isOn = localStorage.getItem(MISSED) !== 'off';
    button.hidden = false;
    button.setAttribute('aria-pressed', isOn);
    button.addEventListener('click', switchMissed);
    if (!isOn) universe.querySelectorAll('.is-missed').forEach(star => star.remove());
}

// The lines and the albums of the bundle that is pointed at, or else of the one that was chosen
function light() {
    const bundle = typeof pointed === 'number' ? pointed : tied;
    const { ties, ends = '' } = bundles[bundle]?.dataset ?? {};
    const lit = new Set(ends.split(' ').concat(ties));
    stars.forEach(star => {
        star.classList.toggle('is-end', lit.has(star.dataset.star));
        star.classList.toggle('is-middle', star.dataset.star === ties);
        star.classList.toggle('is-chosen', star === pointed);
    });
    universe.querySelectorAll('[data-bundle]').forEach(one => one.classList.toggle('is-chosen', Number(one.dataset.bundle) === bundle));
    universe.classList.toggle('is-tied', tied !== null);
}

function point(what, more = '', event = null) {
    if (what === pointed && !more) return;
    pointed = what;
    light();
    tip.hidden = what === null;
    universe.style.cursor = what === null ? '' : 'pointer';
    if (what === null) return;
    if (!places) measure();
    const corner = universe.getBoundingClientRect();
    const isLine = typeof what === 'number';
    const at = isLine ? { x: event.clientX - corner.x, y: event.clientY - corner.y, r: 6 } : places.find(place => place.star === what);
    tip.textContent = (isLine ? `${byId.get(bundles[what].dataset.ties).getAttribute('aria-label')} ties two galaxies` : what.getAttribute('aria-label')) + more;
    // Above it, or below it at the top, and never outside the picture
    const top = at.y - at.r - tip.offsetHeight - 6;
    tip.style.top = `${top < 0 ? at.y + at.r + 6 : top}px`;
    tip.style.left = `${Math.max(4, Math.min(at.x - tip.offsetWidth / 2, universe.clientWidth - tip.offsetWidth - 4))}px`;
}

// Lights up a bundle with a card that says what it ties, or ends that with null
function tie(bundle, from = null) {
    if (bundle === tied) return;
    point(null);
    tied = bundle;
    card.hidden = bundle === null;
    light();
    if (bundle === null) {
        cameFrom?.focus({ preventScroll: true });
        cameFrom = null;
        return;
    }
    cameFrom = from;
    get('universe-album')?.remove();
    stars.forEach(star => star.classList.remove('is-open'));
    card.lastElementChild.replaceChildren(...bundles[bundle].cloneNode(true).childNodes);
    // Here an album leads to its place in the picture
    card.querySelectorAll('a').forEach(album => { album.href = `/galaxies?album=${album.getAttribute('href').split('/').at(-1)}`; });
    card.scrollTop = 0;
    // On the side where the most of it is not
    if (!places) measure();
    const lit = places.filter(place => place.star.classList.contains('is-end'));
    card.classList.toggle('is-left', lit.reduce((sum, place) => sum + place.x, 0) / lit.length > universe.clientWidth / 2);
    card.focus({ preventScroll: true });
}

// The galaxy that a place is in, to open it without pointing at its name
function galaxyAt(event) {
    return [...universe.querySelectorAll('[data-galaxy]')].find(name => {
        const box = name.parentNode.querySelector('svg').getBoundingClientRect();
        return event.clientX > box.left && event.clientX < box.right && event.clientY > box.top && event.clientY < box.bottom;
    });
}

// Asks for another picture, with `then` for when it is there
function go(address, then) {
    next = then;
    // Another choice before the answer is there ends this one
    htmx.ajax('GET', address, { source: '#universe', target: '#universe' }).catch(() => {});
}

function openStar(star) {
    go(star.getAttribute('href'), () => showCard());
}

// The card of the album is what to read next, or without one where you are
function showCard() {
    const place = get('universe-album') ?? get('universe-where');
    place?.focus({ preventScroll: true });
    if (!aboveCard()) toTop();
}

// On a phone the card is over the lower part of the window, so its star goes above that
function aboveCard() {
    const star = universe.querySelector('.is-open');
    if (!star || getComputedStyle(get('universe-album')).position !== 'fixed') return false;
    scrollBy(0, (star.firstElementChild ?? star).getBoundingClientRect().top - 150);
    return true;
}

function toTop() {
    if (get('universe').getBoundingClientRect().top < 70) get('universe').scrollIntoView();
}

function backTo(galaxy) {
    go(get('universe-all').getAttribute('href'), () => {
        document.querySelector(`[data-galaxy="${galaxy}"]`)?.focus({ preventScroll: true });
        toTop();
    });
}

function choose(event) {
    // Enter on a star comes without a place: that is the link itself
    const link = event.target.closest('a');
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.target.closest('.universe-card, .universe-name')) return;
    if (!event.detail) {
        if (!link) return;
        event.preventDefault();
        openStar(link);
        return;
    }
    event.preventDefault();
    const what = closest(event);
    if (typeof what === 'number') {
        point(null);
        tie(what);
    } else if (what === null) {
        const galaxy = tied === null && galaxyAt(event);
        point(null);
        tie(null);
        if (galaxy) galaxy.click();
    } else if (byFinger && what !== pointed) {
        // A finger cannot point first: one tap says what it is, the next opens it
        point(what, ' · tap again to open');
    } else {
        openStar(what);
    }
    byFinger = false;
}

// Shows another year of how it grew, with the texts of the list
function showYear(number) {
    const step = document.querySelector(`.universe-steps [data-number="${number}"]`);
    const [name, about] = step.querySelector('p').children;
    get('universe-step').replaceChildren(name.cloneNode(true), ' ', about.cloneNode(true));
    const until = get('universe-until');
    until.value = number;
    until.setAttribute('aria-valuetext', `${name.textContent} ${about.textContent}`);
    stars.forEach(star => {
        const came = Number(star.dataset.step);
        star.classList.toggle('is-new', came === number);
        star.classList.toggle('is-later', came > number);
    });
    step.querySelectorAll('[data-of]').forEach(text => {
        // The only galaxy of a small collection has no name in the picture
        const galaxy = universe.querySelector(`[data-galaxy="${text.dataset.of}"] span`);
        if (galaxy) galaxy.textContent = text.textContent;
    });
    history.replaceState(history.state, '', `/galaxies?until=${number}`);
}

function pause() {
    clearInterval(playing);
    playing = null;
    if (get('universe-play')) get('universe-play').textContent = 'Play';
}

function play() {
    const until = get('universe-until');
    const [first, last] = [Number(until.min), Number(until.max)];
    if (Number(until.value) === last) showYear(first);
    get('universe-play').textContent = 'Pause';
    playing = setInterval(() => {
        showYear(Number(until.value) + 1);
        if (Number(until.value) === last) pause();
    }, 1200);
}

function setUpGrowth() {
    pause();
    if (!get('universe-until')) return;
    get('universe-until').addEventListener('input', event => {
        pause();
        showYear(Number(event.target.value));
    });
    const button = get('universe-play');
    button.hidden = matchMedia('(prefers-reduced-motion: reduce)').matches;
    button.addEventListener('click', () => (playing === null ? play() : pause()));
}

// After opening the page, and each time there is another picture. Says whether there was one
function setUp() {
    if (!get('universe') || get('universe').dataset.ready) return false;
    get('universe').dataset.ready = 'true';
    universe = document.querySelector('.universe');
    tip = get('universe-tip');
    card = get('universe-card');
    setUpMissed();
    stars = [...universe.querySelectorAll('[data-star]')];
    byId = new Map(stars.map(star => [star.dataset.star, star]));
    places = lines = pointed = tied = cameFrom = null;
    // A star has the name that its album has in the list
    stars.forEach(star => {
        // An open one has it already, as another takes its place when it is hidden
        if (names.has(star.dataset.star)) star.setAttribute('aria-label', names.get(star.dataset.star));
        star.removeAttribute('aria-hidden');
    });
    universe.querySelectorAll('.universe-galaxy svg').forEach(svg => svg.removeAttribute('aria-hidden'));
    oneStop(stars, star => { if (!byFinger) point(star); });
    universe.addEventListener('pointerdown', event => { byFinger = event.pointerType === 'touch'; });
    universe.addEventListener('pointermove', event => {
        if (event.pointerType === 'touch') return;
        point(event.target.closest('.universe-card, .universe-name') ? null : closest(event), '', event);
    });
    universe.addEventListener('pointerleave', event => { if (event.pointerType !== 'touch') point(null); });
    universe.addEventListener('focusout', () => { if (!byFinger) point(null); });
    universe.addEventListener('click', choose);
    card.querySelector('.btn-close').addEventListener('click', () => tie(null));
    setUpGrowth();
    const open = universe.querySelector('.is-open');
    if (open) {
        measure();
        get('universe-album').classList.toggle('is-left', places.find(place => place.star === open).x > universe.clientWidth / 2);
    }
    drawBelongs();
    // Not for the height: that changes when the address bar of a phone slides away
    let width = universe.clientWidth;
    new ResizeObserver(([{ target }]) => {
        // One that made place for another picture has no width any more
        if (target !== universe || !target.isConnected || universe.clientWidth === width) return;
        width = universe.clientWidth;
        places = null;
        point(null);
        drawBelongs();
    }).observe(universe);
    return true;
}

// Once for the page, or for one that the browser brings back
function setUpList() {
    const all = get('universe-list');
    if (!all || all.dataset.ready) return;
    all.dataset.ready = 'true';
    bundles = [...all.querySelectorAll('[data-ties]')];
    names = new Map([...all.querySelectorAll('.universe-list a')].map(album => [album.getAttribute('href').split('/').at(-1), album.textContent]));
    bundles.forEach((about, bundle) => {
        const button = about.parentNode.querySelector('button');
        const show = () => {
            tie(null);
            tie(bundle, button);
            toTop();
        };
        button.hidden = false;
        button.addEventListener('click', () => {
            // Its albums are in two galaxies
            if (get('universe-all') || get('universe-unlit')) go('/galaxies', show);
            else show();
        });
    });
}

document.addEventListener('click', event => {
    const link = event.target.closest?.('a');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const address = link.getAttribute('href');
    if (address?.startsWith('#galaxy-')) {
        get('universe-list').open = true;
        document.querySelector(address).focus({ preventScroll: true });
    }
    if (event.defaultPrevented || !link.closest('#universe, #universe-missed-list') || link.closest('[data-star]') || !/^\/galaxies(\?|$)/.test(address)) return;
    event.preventDefault();
    pause();
    if (link.id === 'universe-years') go(address, () => get('universe-until').focus({ preventScroll: true }));
    else if (link.id === 'universe-now') go(address, () => get('universe-years').focus({ preventScroll: true }));
    else if (link.closest('.universe-steps')) {
        showYear(Number(link.closest('[data-number]').dataset.number));
        get('universe-until').focus({ preventScroll: true });
        toTop();
    } else if (link.id === 'universe-all') backTo(get('universe-where').dataset.galaxy);
    else if (link.id === 'universe-close') go(address, () => document.querySelector(`[data-star="${link.dataset.album}"]`)?.focus({ preventScroll: true }));
    else if (link.id === 'universe-unlit') go(address, () => get('universe-artist').focus({ preventScroll: true }));
    else go(address, showCard);
});
document.addEventListener('submit', event => {
    // Enter in the slider asks for what is there already
    if (event.target.matches('.universe-growth')) event.preventDefault();
    const form = event.target.closest('.universe-tools form');
    if (!form) return;
    event.preventDefault();
    const asked = [...new FormData(form)].filter(([, value]) => value.trim());
    go(asked.length ? `/galaxies?${new URLSearchParams(asked)}` : '/galaxies');
});
document.addEventListener('input', event => {
    if (event.target.id !== 'universe-artist') return;
    // A name that was chosen from the list, or a field that was emptied, needs no Enter
    const isName = [...get('universe-artists').options].some(name => name.value === event.target.value);
    const isTyped = event.inputType && event.inputType !== 'insertReplacementText';
    if ((isName && !isTyped) || (!event.target.value && get('universe-unlit'))) event.target.form.requestSubmit();
});
document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !universe || event.target.matches?.('input:not([type="range"])')) return;
    if (tied !== null) tie(null);
    else (get('universe-close') ?? get('universe-all') ?? get('universe-now'))?.click();
});
document.addEventListener('htmx:afterSettle', () => {
    // Not for the names to choose from, which come the same way
    if (!setUp()) return;
    next?.();
    next = null;
});
document.addEventListener('htmx:historyRestore', () => {
    setUpList();
    setUp();
});
setUpList();
setUp();
if (universe) aboveCard();

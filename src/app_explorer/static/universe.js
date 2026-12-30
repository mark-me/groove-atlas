// The universe: says which album a star is, and lights up what ties two galaxies. Stars and lines are
// small, so it takes the one closest to the pointer, and a star before a line
import { oneStop } from './one_stop.js';

const universe = document.querySelector('.universe');
const tip = document.getElementById('universe-tip');
const card = document.getElementById('universe-card');
const list = document.getElementById('universe-list');
const stars = [...universe.querySelectorAll('[data-star]')];
const byId = new Map(stars.map(star => [star.dataset.star, star]));
const bundles = [...list.querySelectorAll('[data-ties]')];
// A star has the name that its album has in the list
const names = new Map([...list.querySelectorAll('.universe-list a')].map(album => [album.getAttribute('href'), album.textContent]));
stars.forEach(star => {
    star.setAttribute('aria-label', names.get(star.getAttribute('href')));
    star.removeAttribute('aria-hidden');
});
universe.querySelectorAll('.universe-galaxy svg').forEach(svg => svg.removeAttribute('aria-hidden'));
const REACH = 18;
const REACH_LINE = 10;
let places = null;
let lines = null;
let pointed = null;
let tied = null;
let cameFrom = null;
let byFinger = false;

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
    for (const place of places) {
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
    card.lastElementChild.replaceChildren(...bundles[bundle].cloneNode(true).childNodes);
    card.scrollTop = 0;
    // On the side where the most of it is not
    if (!places) measure();
    const lit = places.filter(place => place.star.classList.contains('is-end'));
    card.classList.toggle('is-left', lit.reduce((sum, place) => sum + place.x, 0) / lit.length > universe.clientWidth / 2);
    card.focus({ preventScroll: true });
}

oneStop(stars, star => { if (!byFinger) point(star); });
universe.addEventListener('pointerdown', event => { byFinger = event.pointerType === 'touch'; });
universe.addEventListener('pointermove', event => {
    if (event.pointerType === 'touch') return;
    point(event.target.closest('.universe-card, .universe-name') ? null : closest(event), '', event);
});
universe.addEventListener('pointerleave', event => { if (event.pointerType !== 'touch') point(null); });
universe.addEventListener('focusout', () => { if (!byFinger) point(null); });
universe.addEventListener('click', event => {
    // Enter on a star comes without a place: that is the link itself
    if (!event.detail || event.target.closest('.universe-card, .universe-name')) return;
    const what = closest(event);
    if (what === null || typeof what === 'number') {
        event.preventDefault();
        point(null);
        tie(what);
    } else if (byFinger && what !== pointed) {
        // A finger cannot point first: one tap says what it is, the next opens it
        event.preventDefault();
        point(what, ' · tap again to open');
    } else if (event.target.closest('a') !== what) {
        event.preventDefault();
        location.href = what.getAttribute('href');
    }
    byFinger = false;
});
card.querySelector('.btn-close').addEventListener('click', () => tie(null));
document.addEventListener('keydown', event => { if (event.key === 'Escape') tie(null); });
bundles.forEach((about, bundle) => {
    const button = about.parentNode.querySelector('button');
    button.hidden = false;
    button.addEventListener('click', () => {
        tie(null);
        tie(bundle, button);
        universe.scrollIntoView({ block: 'nearest' });
    });
});
// The name of a galaxy leads to its part of the list
universe.querySelectorAll('.universe-name').forEach(name => name.addEventListener('click', () => {
    list.open = true;
    document.querySelector(name.getAttribute('href')).focus({ preventScroll: true });
}));
// Not for the height: that changes when the address bar of a phone slides away
let width = universe.clientWidth;
new ResizeObserver(() => {
    if (universe.clientWidth === width) return;
    width = universe.clientWidth;
    places = null;
    point(null);
}).observe(universe);

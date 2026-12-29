// The starry sky: says who a star is, and who a line ties. Both are small, so it takes the one closest
// to the pointer, and a star before a line
import { oneStop } from './one_stop.js';

const sky = document.querySelector('.sky');
const label = document.getElementById('sky-name');
const stars = [...sky.querySelectorAll('.sky-galaxy a')];
const lines = [...sky.querySelectorAll('line')];
const REACH = 22;
const REACH_LINE = 10;
let places = null;
let chosen = null;
let byFinger = false;

// Where the stars are, from the left top of the sky
function measure() {
    const corner = sky.getBoundingClientRect();
    places = stars.map(star => {
        const box = star.getBoundingClientRect();
        return { star, x: box.x + box.width / 2 - corner.x, y: box.y + box.height / 2 - corner.y, r: box.width / 2 };
    });
}

function closest(event) {
    if (!places) measure();
    const corner = sky.getBoundingClientRect();
    let found = null;
    let least = REACH;
    for (const place of places) {
        const away = Math.hypot(event.clientX - corner.x - place.x, event.clientY - corner.y - place.y) - place.r;
        if (away < least) [found, least] = [place.star, away];
    }
    return found ?? closestLine(event);
}

// Of the two skies only one is there. Where a line is, is asked anew: there are at most eight
function closestLine(event) {
    let found = null;
    let least = REACH_LINE;
    for (const line of lines) {
        const matrix = line.getScreenCTM();
        if (!line.getClientRects().length || !matrix) continue;
        const [from, to] = [['x1', 'y1'], ['x2', 'y2']].map(([x, y]) => new DOMPoint(line[x].baseVal.value, line[y].baseVal.value).matrixTransform(matrix));
        const [wide, high] = [to.x - from.x, to.y - from.y];
        const along = ((event.clientX - from.x) * wide + (event.clientY - from.y) * high) / (wide ** 2 + high ** 2);
        const part = Math.max(0, Math.min(1, along));
        const away = Math.hypot(event.clientX - from.x - part * wide, event.clientY - from.y - part * high);
        if (away < least) [found, least] = [line, away];
    }
    return found;
}

// Where the name goes: at the star, or at the middle of the line
function placeOf(chosen) {
    if (!places) measure();
    const star = places.find(place => place.star === chosen);
    if (star) return star;
    const corner = sky.getBoundingClientRect();
    const box = chosen.getBoundingClientRect();
    return { x: box.x + box.width / 2 - corner.x, y: box.y + box.height / 2 - corner.y, r: 4 };
}

const wayOf = chosen => chosen.dataset.way ?? chosen.getAttribute('href');

// `star` can also be a line
function choose(star, more = '') {
    if (star === chosen && !more) return;
    chosen?.classList.remove('is-chosen');
    chosen = star;
    label.hidden = !star;
    sky.style.cursor = star ? 'pointer' : '';
    const id = star?.getAttribute('href')?.split('/').pop();
    lines.forEach(line => line.classList.toggle('is-chosen', line === star || line.dataset.stars.split(' ').includes(id)));
    if (!star) return;
    star.classList.add('is-chosen');
    label.textContent = (star.dataset.about ?? star.getAttribute('aria-label')) + more;
    const { x, y, r } = placeOf(star);
    // Above the star, or below it at the top, and never outside the sky
    const top = y - r - label.offsetHeight - 6;
    label.style.top = `${top < 0 ? y + r + 6 : top}px`;
    label.style.left = `${Math.max(4, Math.min(x - label.offsetWidth / 2, sky.clientWidth - label.offsetWidth - 4))}px`;
}

oneStop(stars, star => { if (!byFinger) choose(star); });
sky.addEventListener('pointerdown', event => { byFinger = event.pointerType === 'touch'; });
sky.addEventListener('pointermove', event => { if (event.pointerType !== 'touch') choose(closest(event)); });
sky.addEventListener('pointerleave', event => { if (event.pointerType !== 'touch') choose(null); });
sky.addEventListener('focusout', () => { if (!byFinger) choose(null); });
sky.addEventListener('click', event => {
    // Enter on a star comes without a place: that is the link itself
    if (!event.detail) return;
    const star = closest(event);
    if (byFinger && star !== chosen) {
        // A finger cannot point first: one tap says what it is, the next opens it
        event.preventDefault();
        choose(star, star ? ' · tap again to open' : '');
    } else if (star && !event.target.closest('a')) {
        location.href = wayOf(star);
    }
    byFinger = false;
});
// Not for the height: that changes when the address bar of a phone slides away
let width = sky.clientWidth;
new ResizeObserver(() => {
    if (sky.clientWidth === width) return;
    width = sky.clientWidth;
    places = null;
    choose(null);
}).observe(sky);

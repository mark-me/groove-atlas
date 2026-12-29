// The starry sky: says who a star is. Stars are small, so it takes the one closest to the pointer
import { oneStop } from './one_stop.js';

const sky = document.querySelector('.sky');
const label = document.getElementById('sky-name');
const stars = [...sky.querySelectorAll('.sky-galaxy a')];
const lines = [...sky.querySelectorAll('line')];
const REACH = 22;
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
    return found;
}

function choose(star, more = '') {
    if (star === chosen && !more) return;
    chosen?.classList.remove('is-chosen');
    chosen = star;
    label.hidden = !star;
    sky.style.cursor = star ? 'pointer' : '';
    const id = star?.getAttribute('href').split('/').pop();
    lines.forEach(line => line.classList.toggle('is-chosen', line.dataset.stars.split(' ').includes(id)));
    if (!star) return;
    star.classList.add('is-chosen');
    label.textContent = star.getAttribute('aria-label') + more;
    if (!places) measure();
    const { x, y, r } = places.find(place => place.star === star);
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
        // A finger cannot point first: one tap says who it is, the next opens the page
        event.preventDefault();
        choose(star, star ? ' · tap again to open' : '');
    } else if (star && !event.target.closest('a')) {
        location.href = star.getAttribute('href');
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

// The map of where the artists come from. The server gives the places, and world.json the countries
const WIDTH = 2000;  // Of the map, in its own units
// The middle of each part of the world, and how wide it is
const VIEWS = { World: [1050, 504, 1990], Europe: [1044, 333, 260], 'North America': [467, 412, 400] };
const NARROWEST = 60;
const NEAR = 320;  // How wide the map is around what a search finds
const SHOWN = { artists: 15, places: 12, countries: 8 };  // On the card at most

const { places, pressed } = JSON.parse(document.getElementById('places-data').textContent);
const root = document.getElementById('places-map');
const find = selector => root.querySelector(selector);
const [svg, land, ways, spots, names, card] = ['svg', '.places-land', '.places-ways', '.places-spots', '.places-names', '.places-card'].map(find);
const search = find('#places-find');
const isCalm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const count = (number, word) => `${number.toLocaleString('en')} ${word}${number === 1 ? '' : 's'}`;
const artistsOf = some => some.reduce((sum, place) => sum + place.artists.length, 0);
const radius = number => Math.min(26, 4 + 2.7 * Math.sqrt(number));  // In pixels

let world = {};
let view = [...VIEWS.World];
let chosen = [];  // The places that are chosen: one, or those that share a dot
let isPressedOn = false;
let moving = 0;

// An element with what is in it. Text of others is never read as HTML
function make(tag, attributes = {}, ...content) {
    const isDrawn = ['g', 'circle', 'path', 'text', 'title'].includes(tag);
    const element = isDrawn ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    element.append(...content);
    return element;
}

// Places closer than their dots are wide share one, until the map is large enough
function together(unit) {
    const dots = [];
    for (const place of places) {
        const isAlone = chosen.length === 1 && chosen[0] === place;
        let dot = { x: place.x, y: place.y, places: [place], qty: place.artists.length, isAlone };
        const touches = other => !other.isAlone && Math.hypot(other.x - dot.x, other.y - dot.y) < (radius(other.qty) + radius(dot.qty)) * 0.85 * unit;
        let at = isAlone ? -1 : dots.findIndex(touches);
        while (at >= 0) {
            const [other] = dots.splice(at, 1);
            const qty = other.qty + dot.qty;
            dot = {
                x: (other.x * other.qty + dot.x * dot.qty) / qty,
                y: (other.y * other.qty + dot.y * dot.qty) / qty,
                places: [...other.places, ...dot.places],
                qty,
                isAlone: false,
            };
            at = dots.findIndex(touches);
        }
        dots.push(dot);
    }
    for (const dot of dots) dot.places.sort((one, other) => other.artists.length - one.artists.length);
    return dots.sort((one, other) => other.isAlone - one.isAlone || other.qty - one.qty);
}

const asked = () => search.value.trim().toLowerCase();
const fits = (place, text) => place.name.toLowerCase().includes(text) || place.artists.some(artist => artist.name.toLowerCase().includes(text));

function draw() {
    const width = svg.clientWidth;
    if (!width) return;
    const unit = view[2] / width;
    const height = svg.clientHeight * unit;
    svg.setAttribute('viewBox', `${view[0] - view[2] / 2} ${view[1] - height / 2} ${view[2]} ${height}`);
    const text = asked();
    const focused = document.activeElement?.closest?.('.places-spot')?.dataset.id;
    spots.replaceChildren();
    names.replaceChildren();
    const taken = [];
    together(unit).forEach((dot, number) => {
        // Where it is on the screen, from the middle
        const x = (dot.x - view[0]) / unit;
        const y = (dot.y - view[1]) / unit;
        if (Math.abs(x) > width / 2 + 30 || Math.abs(y) > svg.clientHeight / 2 + 30) return;
        const [first] = dot.places;
        const isFound = !text || dot.places.some(place => fits(place, text));
        const isChosen = dot.places.some(place => chosen.includes(place));
        const about = `${first.name}${dot.places.length > 1 ? ` and ${dot.places.length - 1} more nearby` : ''}, ${count(dot.qty, 'artist')}`;
        const size = radius(dot.qty);
        const spot = make('g', {
            class: `places-spot${isChosen ? ' is-chosen' : ''}${isFound ? '' : ' is-dim'}`,
            role: 'button', tabindex: 0, 'aria-label': about, 'aria-pressed': isChosen, 'data-id': first.id,
        }, make('title', {}, about), make('circle', { class: 'places-touch', cx: dot.x, cy: dot.y, r: Math.max(size, 15) * unit }), make('circle', { cx: dot.x, cy: dot.y, r: size * unit }));
        spot.places = dot.places;
        spots.append(spot);
        if (first.id === focused) spot.focus({ preventScroll: true });
        // The name of the large ones, and of the others where nothing is in the way
        const half = first.name.length * 4;
        const box = [x - half, y - size - 19, x + half, y - size - 3];
        const isFree = !taken.some(other => other[0] < box[2] && other[2] > box[0] && other[1] < box[3] && other[3] > box[1]);
        if (isFound && (dot.isAlone || (isFree && (number < 8 || view[2] < 500 || dot.qty > 1)))) {
            taken.push(box);
            names.append(make('text', { x: dot.x, y: dot.y - (size + 6) * unit, 'font-size': 13 * unit }, first.name));
        }
        // The next names stay off this dot
        taken.push([x - size, y - size, x + size, y + size]);
    });
    drawPressed(unit);
}

// In which countries the records of the artists of some places were pressed, the most first, and how many
// have no single country. A record by two of them counts once
function pressedOf(some) {
    const found = {};
    for (const place of some) for (const artist of place.artists) for (const [code, records] of Object.entries(artist.pressed)) {
        found[code] ??= new Set();
        for (const record of records) found[code].add(record);
    }
    const { '': vague, ...countries } = found;
    const made = Object.entries(countries).map(([code, records]) => [code, records.size]).sort((one, other) => other[1] - one[1]);
    return { made, vague: vague?.size ?? 0 };
}

function drawPressed(unit) {
    ways.replaceChildren();
    if (!isPressedOn || !chosen.length) return;
    const [from] = chosen;
    for (const [code, qty] of pressedOf(chosen).made.slice(0, SHOWN.countries)) {
        const at = world[code]?.at;
        if (!at) continue;
        const [x, y] = at;
        const bend = Math.hypot(x - from.x, y - from.y) * 0.28;
        ways.append(
            make('path', { d: `M${from.x} ${from.y}Q${(x + from.x) / 2} ${(y + from.y) / 2 - bend} ${x} ${y}`, 'stroke-width': 1.5 + Math.min(7, Math.sqrt(qty) * 1.3) }),
            make('circle', { cx: x, cy: y, r: 6 * unit }),
        );
    }
}

function colourLand() {
    const most = Math.max(1, ...Object.values(pressed));
    for (const country of land.children) {
        const qty = isPressedOn ? pressed[country.dataset.code] : 0;
        country.classList.toggle('is-pressed', Boolean(qty));
        country.style.opacity = qty ? 0.3 + 0.7 * Math.sqrt(qty / most) : '';
    }
}

function tell() {
    if (!chosen.length) {
        card.replaceChildren(
            make('h2', { class: 'h4' }, 'Choose a place'),
            make('p', {}, 'Then you see who comes from there, and what you have of them.'),
            make('ul', {}, ...places.slice(0, 6).map(place => {
                const button = make('button', { type: 'button', class: 'places-go' }, place.name);
                button.addEventListener('click', () => { choose([place]); goTo(place); card.querySelector('h2').focus(); });
                return make('li', {}, button, make('small', {}, count(place.artists.length, 'artist')));
            })),
        );
        return;
    }
    const some = [...chosen].sort((one, other) => other.artists.length - one.artists.length);
    const [first] = some;
    const nearby = some.length - 1;
    const parts = [
        make('h2', { class: 'h4', tabindex: -1 }, first.name),
        make('p', {}, `${first.country ? `${first.country}, ` : ''}${count(artistsOf(some), 'artist')}${nearby ? `, with ${count(nearby, 'place')} nearby. Zoom in to take them apart` : ''}.`),
    ];
    const { made: all, vague } = pressedOf(some);
    const made = all.slice(0, SHOWN.countries);
    const elsewhere = all.slice(SHOWN.countries).reduce((sum, [, qty]) => sum + qty, 0);
    if (made.length || vague) {
        const rows = made.map(([code, qty]) => make('li', {}, make('span', {}, world[code]?.name ?? code), make('i', { style: `width: ${(qty / made[0][1]) * 100}%`, 'aria-hidden': 'true' }), make('b', {}, String(qty))));
        parts.push(make('h3', {}, 'Their records were pressed in'), make('ul', { class: 'places-made' }, ...rows));
        const rest = [elsewhere && `${elsewhere} in other countries`, vague && `${vague} without a single country, such as “Europe”`].filter(Boolean);
        if (rest.length) parts.push(make('p', { class: 'places-rest' }, `${made.length ? 'And ' : ''}${rest.join(', and ')}.`));
    }
    for (const place of some.slice(0, SHOWN.places)) {
        if (nearby) parts.push(make('h3', {}, place.name));
        const rows = place.artists.slice(0, SHOWN.artists).map(artist => {
            const albums = artist.albums.flatMap((album, number) => [number ? ', ' : '', make('a', { href: `/collection_item/${album.id}` }, album.title)]);
            const rest = artist.qty - artist.albums.length;
            return make('li', {}, make('a', { href: `/artist/${artist.id}`, class: 'places-who' }, artist.name), ` ${artist.how} here`, make('small', {}, ...albums, rest ? ` and ${rest} more` : ''));
        });
        if (place.artists.length > SHOWN.artists) rows.push(make('li', {}, `And ${count(place.artists.length - SHOWN.artists, 'more artist')}, in the list below the map`));
        parts.push(make('ul', {}, ...rows));
    }
    if (some.length > SHOWN.places) parts.push(make('p', {}, `And ${count(some.length - SHOWN.places, 'more place')}.`));
    card.replaceChildren(...parts);
    card.scrollTop = 0;
}

// The address has what is chosen, so it can be kept and the back button of another page returns to it
function keep() {
    const address = new URL(location);
    address.searchParams.delete('place');
    address.searchParams.delete('pressed');
    if (chosen.length) address.searchParams.set('place', chosen[0].id);
    if (isPressedOn) address.searchParams.set('pressed', 1);
    history.replaceState(null, '', address);
}

function choose(some) {
    chosen = some;
    draw();
    tell();
    keep();
}

function press(on) {
    isPressedOn = on;
    find('#places-pressed').setAttribute('aria-pressed', on);
    find('.places-key-pressed').hidden = !on;
    colourLand();
    draw();
    keep();
}

function markView(name) {
    for (const button of find('.places-views').children) button.setAttribute('aria-pressed', button.textContent === name);
}

function move(to) {
    cancelAnimationFrame(moving);
    to[2] = Math.min(VIEWS.World[2], Math.max(NARROWEST, to[2]));
    const from = [...view];
    if (isCalm) {
        view = to;
        draw();
        return;
    }
    const began = performance.now();
    const step = now => {
        const part = Math.max(0, Math.min(1, (now - began) / 450));
        const eased = part * part * (3 - 2 * part);
        view = [from[0] + (to[0] - from[0]) * eased, from[1] + (to[1] - from[1]) * eased, from[2] * (to[2] / from[2]) ** eased];
        draw();
        if (part < 1) moving = requestAnimationFrame(step);
    };
    moving = requestAnimationFrame(step);
}

function goTo(place) {
    markView('');
    move([place.x, place.y, Math.min(view[2], NEAR)]);
}

function listen() {
    for (const name of Object.keys(VIEWS)) {
        const button = make('button', { type: 'button', class: 'pill', 'aria-pressed': name === 'World' }, name);
        button.addEventListener('click', () => { markView(name); move([...VIEWS[name]]); });
        find('.places-views').append(button);
    }
    for (const button of root.querySelectorAll('[data-zoom]')) {
        button.addEventListener('click', () => {
            const [middle] = chosen;
            markView('');
            move([middle?.x ?? view[0], middle?.y ?? view[1], view[2] / Number(button.dataset.zoom)]);
        });
    }
    find('#places-pressed').addEventListener('click', () => press(!isPressedOn));
    search.addEventListener('input', () => {
        const text = asked();
        const found = text ? places.filter(place => fits(place, text)) : [];
        find('#places-found').textContent = text ? `${count(found.length, 'place')} found` : '';
        choose(text.length > 2 && found.length === 1 ? found : []);
        if (chosen.length) goTo(chosen[0]);
    });
    spots.addEventListener('keydown', event => {
        if (event.key !== 'Enter' && event.key !== ' ') return;
        event.preventDefault();
        choose(event.target.closest('.places-spot').places);
        card.querySelector('h2').focus({ preventScroll: true });
    });
    root.addEventListener('keydown', event => {
        if (event.key !== 'Escape' || !chosen.length || event.target === search) return;
        const { id } = chosen[0];
        choose([]);
        spots.querySelector(`[data-id="${id}"]`)?.focus({ preventScroll: true });
    });
    drag();
}

// With a mouse the map moves along. A finger scrolls the page up and down, and moves the map sideways
function drag() {
    let from = null;
    let isMoved = false;
    svg.addEventListener('pointerdown', event => {
        from = [event.clientX, event.clientY, ...view];
        isMoved = false;
    });
    addEventListener('pointermove', event => {
        if (!from) return;
        const unit = view[2] / svg.clientWidth;
        const [x, y] = [event.clientX - from[0], event.clientY - from[1]];
        if (Math.hypot(x, y) > 6) isMoved = true;
        if (!isMoved) return;
        cancelAnimationFrame(moving);
        markView('');
        view = [Math.min(WIDTH, Math.max(0, from[2] - x * unit)), Math.min(960, Math.max(0, from[3] - y * unit)), view[2]];
        draw();
    });
    for (const name of ['pointerup', 'pointercancel']) addEventListener(name, () => { from = null; });
    svg.addEventListener('click', event => {
        if (isMoved) return;
        choose(event.target.closest('.places-spot')?.places ?? []);
    });
}

async function start() {
    const answer = await fetch('/static/world.json');
    if (!answer.ok) throw new Error(`world.json gives ${answer.status}`);
    world = await answer.json();
    root.hidden = false;
    for (const [code, country] of Object.entries(world)) {
        // In tenths, which keeps the file small
        if (country.d) land.append(make('path', { d: country.d, transform: 'scale(.1)', 'data-code': code }));
    }
    listen();
    const address = new URL(location).searchParams;
    const place = places.find(one => one.id === address.get('place'));
    if (address.has('pressed')) press(true);
    if (place) {
        choose([place]);
        goTo(place);
    } else tell();
    new ResizeObserver(draw).observe(svg);
}

// Without the countries there is no map, and the list below it has everything
start();

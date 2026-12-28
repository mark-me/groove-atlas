// The picture of a load: a record with a ring. The satellite goes round it once during the whole
// load, and leaves the ring yellow. Stars come with the records; the last step ties them together.
const SVG = 'http://www.w3.org/2000/svg';
const STARS = 120;
const STARS_AT_START = 8;
const TILT = -14 * Math.PI / 180;  // As the ring in the template

const byId = id => document.getElementById(id);
const sky = makeSky();
let drawn = 0;

// The same sky each time, so a page that is opened again shows the stars where they were
function makeSky() {
    let seed = 7;
    const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    const stars = [];
    while (stars.length < STARS) {
        const star = { x: 12 + random() * 776, y: 12 + random() * 376, r: 1 + random() * 1.8 };
        const besideRecord = Math.hypot((star.x - 400) / 1.1, star.y - 200) > 135;
        const besideMoon = Math.hypot(star.x - 696, star.y - 72) > 44;
        if (besideRecord && besideMoon) stars.push(star);
    }
    return stars;
}

// Each star with the nearest one that is not too close, on its own side of the record
function pairs() {
    const found = [];
    for (const from of sky.slice(0, 70)) {
        let nearest = null;
        let distance = 95;
        for (const to of sky) {
            const between = Math.hypot(from.x - to.x, from.y - to.y);
            const sameSide = (from.x < 400) === (to.x < 400);
            const tied = found.some(([a, b]) => a === to && b === from);
            if (between > 18 && between < distance && sameSide && !tied) {
                nearest = to;
                distance = between;
            }
        }
        if (nearest) found.push([from, nearest]);
    }
    return found;
}

function add(parent, name, attributes) {
    const element = document.createElementNS(SVG, name);
    for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
    parent.append(element);
    return element;
}

function drawRing(share) {
    const front = byId('load-ring-front');
    const back = byId('load-ring-back');
    front.setAttribute('stroke-dasharray', `${Math.min(share, .5) * 200} 300`);
    back.setAttribute('stroke-dasharray', `${Math.max(share - .5, 0) * 200} 300`);
    // The round end of a line shows even when it has no length
    front.style.opacity = share > 0 ? 1 : 0;
    back.style.opacity = share > .5 ? 1 : 0;

    // The satellite is where the yellow part ends: at the back it goes behind the record
    const inFront = share <= .5 || share === 1;
    const half = share <= .5 ? front : back;
    const along = half.getTotalLength() * (share <= .5 ? share : share - .5) * 2;
    const { x, y } = half.getPointAtLength(along);
    const [dx, dy] = [x - 400, y - 200];
    const place = byId(inFront ? 'load-before' : 'load-behind');
    byId(inFront ? 'load-behind' : 'load-before').replaceChildren();
    if (!place.firstChild) add(place, 'use', { href: '#load-satellite' });
    const right = 400 + dx * Math.cos(TILT) - dy * Math.sin(TILT);
    const down = 200 + dx * Math.sin(TILT) + dy * Math.cos(TILT);
    place.setAttribute('transform', `translate(${right.toFixed(1)} ${down.toFixed(1)})`);
}

function drawStars(share) {
    const group = byId('load-stars');
    const wanted = Math.round(STARS_AT_START + share * (STARS - STARS_AT_START));
    if (wanted < drawn) {
        group.replaceChildren();
        drawn = 0;
    }
    for (const { x, y, r } of sky.slice(drawn, wanted)) add(group, 'circle', { class: 'load-star', cx: x, cy: y, r });
    drawn = wanted;
}

function drawLines(connected) {
    const group = byId('load-lines');
    if (!connected) {
        group.replaceChildren();
    } else if (!group.firstChild) {
        pairs().forEach(([from, to], i) => {
            const line = add(group, 'line', { pathLength: 1, x1: from.x, y1: from.y, x2: to.x, y2: to.y });
            line.style.animationDelay = `${i * 90}ms`;
        });
    }
}

// `share` is the part of the load that is done, from 0 to 1
export function drawLoad(share, connected) {
    drawRing(share);
    drawStars(share);
    drawLines(connected);
}

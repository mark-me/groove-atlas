// The sky of the explorer: the picture with the names, the planets and the ways over it, and looking around in it.
// The panel has all of it in words, so the keyboard and a screen reader go there
import { CLOSE, LOOKS_DOWN, Ship, lineTo, matrixOf, projected } from './ship.js';
import { angleAt, beltOf, onBelt, onOrbit, orbitsOf } from './orbits.js';
import { legsOf, starsOf, viewOf } from './road_view.js';
import { narrow } from './sheets.js';
import { Picture, line, strip, unpacked } from './sky_picture.js';

// The room the panel takes on a wide screen, in pixels
const PANEL = 440;
const POINTED = [1, .82, .4], SIGNAL = [1, .4, .35], ROAD = [1, .5, .42], COURSE = [.26, .8, .78];
const HERE = [1, .8, .35], YOURS = [.95, .88, .7], NOT_YOURS = [.38, .62, .66];
// The way to someone you do not have: as their orbits, but lighter, or a line this thin is hard to see
const TO_OTHERS = [.5, .8, .86];
// The line of a journey and of a set, and what was chosen of it
const [TRAVELLED, SET, CHOSEN] = [[1, .42, .34], [.68, .58, 1], [1, .8, .3]];
const ALONG = {
    course: 'On your course', person: 'Along a musician', signal: 'To an unknown signal', home: 'To a guest of this record', song: 'Along a song', studio: 'Along a studio', label: 'Along a label',
};
// A way to an artist you have. The next step of a course has its own line, whoever it goes to
const isBroad = way => !!way.isYours && way.kind !== 'course';
const STEPS = 120;

const isCalm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const isNarrow = () => narrow.matches;
// The height of the four buttons on a phone, in pixels
const TABS = 62;
const between = (least, value, most) => Math.min(most, Math.max(least, value));

function element(kind, className, text = '', more = {}) {
    return Object.assign(document.createElement(kind), { className, textContent: text, ...more });
}

// Only for a mouse or a finger
const button = (className, text, choose) => element('button', className, text, { type: 'button', tabIndex: -1, onclick: choose });

export class Sky {
    // Null when this browser cannot draw it, or the stars cannot be had: then the panel is all there is
    static async on(root, travel) {
        const picture = Picture.on(root.querySelector('canvas'));
        if (!picture) return null;
        const answer = await fetch('/explore/sky', { headers: { 'X-Groove-Atlas': '1' } });
        if (!answer.ok) return null;
        const about = await answer.json();
        const stars = await fetch(`/explore/stars?v=${about.version}`);
        if (!stars.ok) return null;
        return new Sky(root, picture, about, unpacked(await stars.arrayBuffer(), about), travel);
    }

    constructor(root, picture, about, { places, looks }, travel) {
        Object.assign(this, { root, picture, about, places, travel });
        picture.setStars(looks);
        this.ship = new Ship(isCalm);
        this.canvas = root.querySelector('canvas');
        this.labels = root.querySelector('.sky-labels');
        this.words = root.querySelector('.sky-flight');
        this.aside = [0, 0];
        this.here = null;
        this.road = null;
        this.planets = [];
        this.ways = [];
        this.names = Array.from({ length: 24 }, () => {
            const name = button('sky-name', '', () => this._choose(name.star));
            name.hidden = true;
            this.labels.append(name);
            return name;
        });
        this.goal = element('div', 'sky-goal');
        this.goal.append(element('i'), element('b'));
        this.tag = element('div', 'sky-tag');
        this.goal.hidden = this.tag.hidden = true;
        this.labels.append(this.goal, this.tag);
        this._listen();
        this.last = performance.now();
        const frame = now => {
            this._frame(now);
            requestAnimationFrame(frame);
        };
        requestAnimationFrame(frame);
    }

    at(star) {
        return [...this.places.subarray(star * 3, star * 3 + 3)];
    }

    get isFlying() { return !!this.ship.flight; }

    // The flight that is under way, for the sound. Without movement there is none
    get flight() { return isCalm ? null : this.ship.flight; }

    // Shows a place, as the server gives it in `place_alone.html`. Without a flight the ship is there at once
    show(here) {
        // Back in the browser shows a place during a flight to another, which is then broken off
        if (this.isFlying) {
            this._land();
            this.ship.hangAt(this.at(here.star.nth));
            this.here = null;
        }
        const isNew = this.here?.star.nth !== here.star.nth;
        const isOther = this.here?.album !== here.album || isNew;
        this.here = here;
        this.star = this.at(here.star.nth);
        if (isNew && this.ship.at?.join() !== this.star.join()) this.ship.hangAt(this.star);
        this.chosen = null;
        if (isOther) {
            // A star leans its own way, whatever its place in the list
            this.lean = here.star.id % 1000;
            this.orbits = orbitsOf(here.planets, this.lean);
            this.belt = beltOf(here.belt.map(([type, id, year, own]) => ({ type, id, year, own })), this.orbits);
            if (isNew) this.landed = performance.now();
            this.planets.forEach(planet => planet.remove());
            this.planets = here.planets.map(album => this._planet(album));
        }
        this.ways.forEach(way => way.remove());
        this.ways = here.ways.map((way, nth) => {
            const label = button(`sky-way is-${way.kind}${isBroad(way) ? ' is-yours' : ''}`, way.name ?? '?', () => this.travel({ way: nth }));
            this.labels.append(label);
            return label;
        });
        this.picture.setVisited([...here.road.map(([star]) => star), here.star.nth]);
        this._lines();
        this._turnToWays();
    }

    // Shows a road from a distance, with its stops as the server gives them. `room` is the panel next to or below it, and `choose` hears which stop
    // was chosen. Where the ship was is kept
    showRoad(stops, isSet, room, choose) {
        if (this.isFlying || !this.here) return;
        // From afar there is no view to keep. On the way back from a road it is the view that the ship goes to
        const back = this.road ? this.road.back : this.isFar ? null : { ...(this.ship.glide?.to ?? this.ship.view), focus: this.star };
        this.chosen = null;
        this.isFar = false;
        this.road = { stops, isSet, room, choose, back, stars: starsOf(stops), at: null };
        this.picture.setVisited(this.road.stars.map(star => star.place));
        this._lines();
        const places = this.road.stars.map(star => this.at(star.place));
        if (places.length) this.ship.glideTo(this._viewOf(places), 2200);
    }

    _viewOf(places) {
        const { left, top, right, bottom } = this.free, high = Math.tan(.5) * .82 * (bottom - top) / innerHeight;
        return viewOf(places, this.ship.yaw, Math.tan(.5) * .82 * (right - left) / innerHeight, high);
    }

    // A stop of the road: its star in the middle, and the lines to it and from it stand out
    chooseStop(at, words) {
        const stop = this.road.stops[at];
        this.road.at = at;
        this.chosen = stop.place === null ? null : { nth: stop.place };
        if (this.chosen) {
            this.tag.replaceChildren(...words);
            this.ship.glideTo({ ...this.ship.view, focus: this.at(stop.place), distance: Math.min(this.ship.wanted, 260) }, 1100);
        }
        this._lines();
    }

    // No road any more. The ship goes back to what it left, unless a flight or another place follows
    endRoad(isBack) {
        if (!this.road) return;
        const { back } = this.road;
        this.road = this.chosen = null;
        this.picture.setVisited([...this.here.road.map(([star]) => star), this.here.star.nth]);
        this._lines();
        this.ship.rest = null;
        if (isBack) this.ship.glideTo(back ?? { focus: this.star, yaw: this.ship.yaw, pitch: LOOKS_DOWN, distance: CLOSE }, 1900, true);
    }

    // Flies to a star. Says on the way what ties the two, and gives a promise for when it is there
    fly({ star, name, kind, why, also, from, also_by: alsoBy, to, isHidden, line }) {
        this.chosen = null;
        this.endRoad(false);
        this.seeAll(false);
        const words = [element('p', 'explorer-kind', ALONG[kind] ?? 'On your way')];
        if (line) {
            // What happened comes first for who hears it, and the line for who sees it
            const both = element('div', 'own-way');
            both.append(element('p', '', why), element('h2', '', line.text));
            words.push(both);
        } else words.push(element('h2', '', why));
        if (also) words.push(element('p', '', `Also: ${also}`));
        if (from) {
            const titles = element('p', 'way-titles');
            titles.append('From ', element('cite', '', from), ...(alsoBy ? [`, also by ${alsoBy},`] : []), ' to ', isHidden ? 'a record you do not know yet' : element('cite', '', to));
            words.push(titles);
        }
        this.words.replaceChildren(...words);
        this.words.hidden = false;
        this.goal.lastChild.textContent = isHidden ? 'Unknown signal' : name;
        this.goalAt = this.at(star);
        return new Promise(done => {
            this.ship.flyTo(this.goalAt, () => {
                this._land();
                done();
            });
            this._lines();
        });
    }

    _land() {
        this.landed = performance.now();
        this.words.hidden = this.goal.hidden = true;
        // Of the star it left, until what is here is known
        for (const old of [...this.planets, ...this.ways]) old.remove();
        this.planets = this.ways = [];
        this.orbits = [];
        this.belt = { dots: [], outside: 0 };
    }

    // When a place cannot be had, the ship is where it was
    goBack() {
        const here = this.here;
        this._land();
        if (!here) return;
        this.ship.hangAt(this.star);
        this.here = null;
        this.show(here);
    }

    seeAll(isAll) {
        this.isFar = isAll;
        if (!this.isFlying) this.ship.seeAll(isAll);
    }

    // The ways, and the road that you came along
    _lines() {
        const lines = [];
        if (this.road) {
            const { stops, at, isSet } = this.road;
            this.picture.setRoad(legsOf(stops, at, star => this.at(star)).flatMap(({ from, to, strong, isChosen }) => strip(from, to, isChosen ? CHOSEN : isSet ? SET : TRAVELLED, strong)));
            this.picture.setWays([]);
            return;
        }
        const ways = this.here && !this.isFlying ? this.here.ways : [];
        this.picture.setRoad(ways.filter(isBroad).flatMap(way => strip(this.star, this.at(way.star), YOURS, .62)));
        const road = this.here?.road ?? [];
        road.forEach(([star, isJump], nth) => { if (nth && !isJump) lines.push(...line(this.at(road[nth - 1][0]), this.at(star), ROAD, .75)); });
        for (const way of ways) if (!isBroad(way)) lines.push(...line(this.star, this.at(way.star), way.isHidden ? SIGNAL : way.kind === 'course' ? COURSE : TO_OTHERS, .8, .18));
        // The way that you have set, from where you are or were when you left
        if (this.here) [this.here.star.nth, ...this.here.course].forEach((star, nth, all) => { if (nth) lines.push(...line(this.at(all[nth - 1]), this.at(star), COURSE, .6)); });
        this.picture.setWays(lines);
    }

    // To the side where most of the ways go, so they are in the picture
    _turnToWays() {
        let x = 0, z = 0;
        for (const { star } of this.here.ways) {
            const to = this.at(star), right = to[0] - this.star[0], deep = to[2] - this.star[2], far = Math.hypot(right, deep) || 1;
            x += right / far;
            z += deep / far;
        }
        if (Math.hypot(x, z) >= .3) this.ship.turnTo(Math.atan2(-x, -z));
    }

    _planet(album) {
        const planet = button(`sky-planet${album.own ? ' is-own' : ''}${album.isHere ? ' is-here' : ''}`, '', () => this.travel({ album }));
        planet.title = [album.title, album.year].filter(Boolean).join(', ');
        if (album.thumb) planet.append(element('img', '', '', { src: album.thumb, alt: '', onerror() { this.remove(); } }));
        this.labels.append(planet);
        return planet;
    }

    _frame(now) {
        // A slow frame is a slow picture, and no jump
        const time = Math.min(50, now - this.last);
        // But a flight takes as long as it takes, and so does the way to the road and back
        this.ship.step(this.isFlying || this.ship.glide ? now - this.last : time);
        this.last = now;
        this.picture.fit();
        // All others step back, but stay
        this.picture.dim += ((this.road ? .3 : 1) - this.picture.dim) * (isCalm ? 1 : Math.min(1, time * .004));
        this._makeRoom(time);
        const { width, height } = this.canvas;
        this.matrix = matrixOf(this.ship, width, height, this.aside);
        this._around(now);
        this.picture.draw(this.matrix, this.ship.distance);
        this._placePlanets(now);
        this._placeWays();
        this._placeNames();
        this._placeGoal();
        this._placeTag();
    }

    // The room for the panel is made during the flight, and not when it appears
    _makeRoom(time) {
        const hasPanel = !this.isFar && !this.road && (this.here || this.isFlying), slow = isCalm ? 1 : Math.min(1, time * .0022);
        const { left, top, right, bottom } = this.free;
        // On a phone the star is in the middle of what the video leaves
        const wanted = this.road ? [(left + right) / innerWidth - 1, 1 - (top + bottom) / innerHeight] : !hasPanel ? [0, 0] : isNarrow() ? [(left + right) / innerWidth - 1, 1 - (top + bottom) / innerHeight] : [-126 / innerWidth, 0];
        this.aside = this.aside.map((value, axis) => value + (wanted[axis] - value) * slow);
    }

    // How large the orbits can be, for all of it to fit next to the panel
    get size() {
        const { left, right } = this.free;
        const wide = isNarrow() ? (right - left) / 2 : (innerWidth / 2 - 353) * 1.25;
        return between(.4, wide / (innerHeight * .915 / 11) / Math.max(6.1, this.belt?.outside ?? 0), 1);
    }

    _in(place) {
        return projected(this.matrix, place, innerWidth, innerHeight);
    }

    // The orbits and the belt. From afar there is only the star
    _around(now) {
        const distance = this.ship.distance, time = isCalm ? 0 : now;
        const isNear = this.here && !this.isFlying && !this.road && this.orbits?.length;
        const shows = (until, slow) => isNear ? Math.min(1, (now - this.landed) / slow) * between(0, (until - distance) / 20, 1) : 0;
        const orbits = [], dots = [];
        const strong = shows(45, 900), dotted = shows(60, 1400), size = this.size;
        if (strong > 0) {
            this.orbits.forEach((orbit, nth) => {
                const { isHere, own } = this.here.planets[nth];
                const colour = isHere ? HERE : own ? YOURS : NOT_YOURS, full = (isHere ? .75 : own ? .42 : .34) * strong;
                const start = angleAt(orbit, time);
                // Brightest just behind the planet
                const at = step => full * (.38 + .62 * (1 - step / STEPS) ** 2.2);
                let last = onOrbit(orbit, start, this.star, size);
                for (let step = 1; step <= STEPS; step++) {
                    const next = onOrbit(orbit, start + step / STEPS * Math.PI * 2, this.star, size);
                    orbits.push(...line(last, next, colour, at(step - 1), at(step)));
                    last = next;
                }
            });
        }
        if (dotted > 0) {
            const thin = this.belt.dots.length > 1500 ? .62 : 1;
            for (const dot of this.belt.dots) {
                const isPointed = dot === this.pointed;
                dots.push(
                    ...onBelt(dot, time, this.star, size, this.lean), ...(isPointed ? POINTED : dot.own ? [1, .94, .78] : [.5, .72, .74]),
                    (isPointed ? 1 : dot.own ? .95 : .46 * thin) * dotted, isPointed ? .13 : dot.own ? .05 : .03,
                );
            }
        }
        this.picture.setOrbits(orbits);
        this.picture.setBelt(dots);
    }

    _put(label, x, y, more = '') {
        label.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%)${more}`;
    }

    _placePlanets(now) {
        this.planets.forEach((planet, nth) => {
            const orbit = this.orbits[nth], isShown = this.here && !this.isFlying && !this.road && this.ship.distance <= 40;
            const [x, y, deep] = isShown ? this._in(onOrbit(orbit, angleAt(orbit, isCalm ? 0 : now), this.star, this.size)) : [0, 0, 0];
            planet.hidden = deep < .3;
            if (planet.hidden) return;
            const grown = between(.05, (now - this.landed) / 700, 1);
            this._put(planet, x, y, ` scale(${(between(.4, 9 / deep, 1.35) * (.62 + .38 * this.size) * grown).toFixed(3)})`);
            planet.style.zIndex = Math.round(1000 - deep * 10);
        });
    }

    // What is free of the panel, and on a phone of the video and the buttons
    get free() {
        const hasPanel = this.here && !this.isFar;
        if (this.road) return this._freeOfRoad;
        if (!isNarrow()) return { left: 0, top: 70, right: hasPanel ? innerWidth - PANEL : innerWidth - 20, bottom: innerHeight - 30 };
        const video = this.screen?.getBoundingClientRect(), isWide = innerWidth > innerHeight;
        return {
            left: isWide && video?.width ? video.right : 0, top: !isWide && video?.width ? video.bottom : 8,
            right: innerWidth, bottom: innerHeight - (hasPanel || this.isFar ? TABS : 0),
        };
    }

    // Here the whole line has to be in view, so the video does not lie over it
    get _freeOfRoad() {
        // The list is next to the map, or below it on a phone that is upright
        const list = this.road.room.getBoundingClientRect(), video = this.screen?.getBoundingClientRect(), isBelow = list.left < innerWidth / 4;
        const all = { left: 0, top: isNarrow() ? 0 : 70, right: isBelow ? innerWidth : list.left, bottom: isBelow ? list.top : innerHeight };
        if (!video?.width) return all;
        if (isBelow) return { ...all, top: video.bottom };
        // What is next to the video, or above it where that is more
        const next = { ...all, left: video.right }, above = { ...all, bottom: video.top };
        const size = room => Math.max(0, room.right - room.left) * Math.max(0, room.bottom - room.top);
        return size(next) >= size(above) ? next : above;
    }

    // The video lies over the sky, and nothing over the video
    _isCovered(x, y, [aside, above]) {
        const box = this.screen?.getBoundingClientRect();
        return !!box?.width && x > box.left - aside && x < box.right + aside && y > box.top - above && y < box.bottom + above;
    }

    // The name of a way is at its star, or where its line leaves what is free
    _placeWays() {
        const { left: start, top: above, right, bottom } = this.free, used = [];
        const least = [start + 90, above + 25], most = [right - 90, bottom - 20];
        // The lines begin at the star where you are
        const middle = this.here ? this._in(this.star).slice(0, 2).map((value, axis) => between(least[axis], value, most[axis])) : least;
        this.ways.forEach((label, nth) => {
            label.hidden = this.isFlying || this.isFar || !!this.road;
            if (label.hidden) return;
            const to = lineTo(this.matrix, this.star, this.at(this.here.ways[nth].star), innerWidth, innerHeight).map((value, axis) => value - middle[axis]);
            const fits = Math.min(1, ...to.map((value, axis) => {
                const room = value < 0 ? middle[axis] - least[axis] : most[axis] - middle[axis];
                return Math.abs(value) > room ? room / Math.abs(value) : 1;
            }));
            let [left, top] = to.map((value, axis) => middle[axis] + value * fits);
            for (let tries = 0; tries < 8 && used.some(([otherLeft, otherTop]) => Math.abs(otherLeft - left) < 150 && Math.abs(otherTop - top) < 34); tries++) {
                top += top + 36 > most[1] ? -72 : 36;
            }
            if (!isNarrow() && this._isCovered(left, top, [90, 20])) left = this.screen.getBoundingClientRect().right + 100;
            // A long name stays on the screen of a phone
            if (isNarrow()) left = between(start + label.offsetWidth / 2 + 6, left, right - label.offsetWidth / 2 - 6);
            used.push([left, top]);
            this._put(label, left, top);
        });
    }

    // The names of your own artists, the largest and the closest first. Not each time, or they come and go
    _placeNames() {
        this.frames = (this.frames ?? 0) + 1;
        if (this.frames % 6 === 1) this._chooseNames();
        for (const name of this.names) {
            if (!name.star || name.hidden) continue;
            const [x, y, deep] = this._in(this.at(name.star.nth));
            if (deep < 0) name.hidden = true;
            else this._put(name, x, y + 17);
        }
    }

    _chooseNames() {
        const { left, top, right, bottom } = this.free, found = [], kept = [];
        const fits = ([x, y, deep], edge) => deep > 0 && x > left + edge && x < right - edge && y > top && y < bottom && !this._isCovered(x, y, [60, 24]);
        if (this.road) {
            // All it is about are the stars you were at: where you are first, and then the last ones
            for (const star of this.road.stars) {
                const place = this._in(this.at(star.place)), isHere = star.place === this.here.star.nth;
                star.label ??= { nth: star.place, name: star.name, isHere, at: star.at };
                if (fits(place, 10)) found.push({ star: star.label, x: place[0], y: place[1], weight: isHere ? Infinity : star.at });
            }
        } else if (!this.isFlying && !(isNarrow() && this.here && !this.isFar)) {
            // On a phone they would run into those of the ways
            for (const star of this.about.own) {
                if (star.nth === this.here?.star.nth) continue;
                const [x, y, deep] = this._in(this.at(star.nth));
                if (deep > 1 && deep < 900 && x > left + 30 && x < right && y > top && y < bottom && !this._isCovered(x, y, [60, 24])) found.push({ star, x, y, weight: (2 + Math.sqrt(star.qty)) / deep });
            }
        }
        found.sort((one, other) => other.weight - one.weight);
        const most = this.road ? isNarrow() ? 8 : 24 : isNarrow() ? 6 : 15;
        for (const one of found) {
            if (kept.length >= most) break;
            if (!kept.some(other => Math.abs(other.x - one.x) < 120 && Math.abs(other.y - one.y) < 20)) kept.push(one);
        }
        // Who has a name already keeps it
        const todo = new Set(kept.map(one => one.star));
        for (const name of this.names) if (!todo.delete(name.star)) name.star = null;
        const rest = [...todo];
        for (const name of this.names) {
            if (!name.star && rest.length) {
                name.star = rest.pop();
                name.textContent = name.star.name;
            }
            name.hidden = !name.star;
            name.classList.toggle('is-here', !!name.star?.isHere);
        }
    }

    // The ring around the star it flies to
    _placeGoal() {
        const part = this.ship.progress;
        if (part === null) return;
        const [x, y, deep] = this._in(this.goalAt), edge = 90;
        this.goal.hidden = deep <= 0;
        const left = between(edge, x, innerWidth - edge), top = between(edge, y, innerHeight - edge);
        this.goal.style.transform = `translate(${left.toFixed(1)}px, ${top.toFixed(1)}px)`;
        this.goal.style.opacity = Math.min(1, part * 5, (1 - part) * 7);
        this.goal.firstChild.style.transform = `scale(${(.8 + .75 * part * part).toFixed(3)})`;
        // The sentence has the name too, so where the two meet it goes away
        const words = this.words.getBoundingClientRect(), half = this.goal.lastChild.offsetWidth / 2;
        const meets = top + 62 > words.top && top < words.bottom && left + half > words.left && left - half < words.right;
        this.goal.lastChild.style.opacity = meets ? 0 : 1;
    }

    _placeTag() {
        const [x, y, deep] = this.chosen && !this.isFlying ? this._in(this.at(this.chosen.nth)) : [0, 0, -1];
        this.tag.hidden = deep < 0;
        if (this.tag.hidden) return;
        const { left, top, right } = this.free, most = this.road ? right : innerWidth;
        this.tag.style.maxWidth = `min(19rem, ${Math.round(most - left - 8)}px)`;
        const half = this.tag.offsetHeight / 2, side = this.tag.offsetWidth / 2 + 4;
        this._put(this.tag, between(left + side, x, most - side), Math.max(top + half, y - 16 - half));
    }

    _choose(star) {
        if (!star || this.isFlying) return;
        if (this.road) this.road.choose(star.at);
        else this.travel({ star });
    }

    _listen() {
        const canvas = this.canvas, fingers = new Map();
        let last = null, moved = 0, wide = 0;
        canvas.addEventListener('pointerdown', event => {
            fingers.set(event.pointerId, [event.clientX, event.clientY]);
            canvas.setPointerCapture(event.pointerId);
            last = [event.clientX, event.clientY];
            moved = 0;
            this.ship.isHeld = true;
        });
        canvas.addEventListener('pointermove', event => {
            const at = [event.clientX, event.clientY];
            if (!fingers.has(event.pointerId)) {
                if (event.pointerType === 'mouse') this._point(at);
                return;
            }
            fingers.set(event.pointerId, at);
            if (fingers.size === 2) {
                const [one, other] = [...fingers.values()], now = Math.hypot(one[0] - other[0], one[1] - other[1]);
                if (wide) this.ship.zoom(wide / now);
                wide = now;
                moved = 9;
                // Or the finger that stays makes it jump
                last = at;
                return;
            }
            const [right, down] = [at[0] - last[0], at[1] - last[1]];
            moved += Math.abs(right) + Math.abs(down);
            last = at;
            this.ship.drag(right, down);
        });
        const release = event => {
            const isTap = moved < 6 && fingers.size === 1 && event.type === 'pointerup';
            fingers.delete(event.pointerId);
            wide = 0;
            if (fingers.size) last = [...fingers.values()][0];
            else this.ship.isHeld = false;
            if (isTap) this._pick([event.clientX, event.clientY]);
        };
        canvas.addEventListener('pointerup', release);
        canvas.addEventListener('pointercancel', release);
        canvas.addEventListener('wheel', event => {
            event.preventDefault();
            this.ship.zoom(Math.exp(event.deltaY * .0012));
        }, { passive: false });
    }

    // The dot of the belt at a place on the screen
    _dotAt([x, y]) {
        if (!this.here || this.isFlying || this.road || this.ship.distance > 60 || !this.belt) return null;
        const time = isCalm ? 0 : performance.now();
        let best = null, near = 11;
        for (const dot of this.belt.dots) {
            const [left, top, deep] = this._in(onBelt(dot, time, this.star, this.size, this.lean)), far = Math.hypot(left - x, top - y);
            if (deep > 0 && far < near) [best, near] = [dot, far];
        }
        return best;
    }

    _point(at) {
        this.pointed = this._dotAt(at);
        this.canvas.style.cursor = this.pointed ? 'pointer' : '';
        this.canvas.title = this.pointed ? `An album${this.pointed.year ? ` from ${this.pointed.year}` : ''}${this.pointed.own ? ' that you have' : ''}` : '';
    }

    _pick(at) {
        if (this.isFlying) return;
        if (this.road) {
            const near = this.road.stars.map(star => {
                const [x, y, deep] = this._in(this.at(star.place));
                return { star, far: deep > 0 ? Math.hypot(x - at[0], y - at[1]) : Infinity };
            }).sort((one, other) => one.far - other.far)[0];
            if (near?.far < 24) this.road.choose(near.star.at);
            return;
        }
        const dot = this._dotAt(at);
        if (dot) {
            this.travel({ album: dot });
            return;
        }
        let best = -1, least = Infinity;
        for (let star = 0; star < this.about.qty; star++) {
            const [x, y, deep] = this._in(this.places.subarray(star * 3, star * 3 + 3)), far = Math.hypot(x - at[0], y - at[1]);
            if (deep < 1 || far >= 15 || star === this.here?.star.nth) continue;
            // Of two at one place the closest
            if (far + deep * .02 < least) [best, least] = [star, far + deep * .02];
        }
        this._ask(best);
    }

    // A light says who it is first: there are so many that a click is soon next to the one you meant
    async _ask(nth) {
        this.chosen = null;
        const mine = this.asked = (this.asked ?? 0) + 1;
        if (nth < 0) return;
        const answer = await fetch(`/explore/light/${nth}`).catch(() => null);
        if (!answer?.ok || mine !== this.asked || this.isFlying) return;
        const star = await answer.json();
        const words = element('span');
        words.append(element('b', '', star.name), element('small', '', [star.qty ? 'One of yours' : 'Not in your collection', star.year && `around ${star.year}`].filter(Boolean).join(', ')));
        this.tag.replaceChildren(words, button('pill is-main', 'Fly', () => this._choose(star)));
        this.chosen = star;
    }
}


// From where a whole road is in view. It knows nothing of the page: sky.js says how much room there is
const [SIDES, PITCH] = [48, .6];
// The closest and the farthest it is seen from. Two stars next to each other need some sky around them
const [NEAREST, FARTHEST] = [75, 3500];

// The view in which all `places` fit, from the side from which they are largest. `wide` and `high` are how far from the middle of the room its
// edges are, for what is at a distance of one. It begins at the side `yaw`, and turns only for one that is clearly better
export function viewOf(places, yaw, wide, high) {
    const ends = [0, 1, 2].map(axis => places.reduce(([low, top], place) => [Math.min(low, place[axis]), Math.max(top, place[axis])], [Infinity, -Infinity]));
    const focus = ends.map(([low, top]) => (low + top) / 2);
    const flat = Math.cos(PITCH), up = Math.sin(PITCH);
    let best = null;
    for (let side = 0; side < SIDES; side++) {
        const turned = yaw + (side % 2 ? 1 : -1) * Math.ceil(side / 2) * Math.PI * 2 / SIDES;
        const [sine, cosine] = [Math.sin(turned), Math.cos(turned)];
        let distance = 0;
        for (const place of places) {
            const [x, y, z] = place.map((value, axis) => value - focus[axis]);
            const right = x * cosine - z * sine, back = (x * sine + z * cosine) * flat + y * up, above = y * flat - (x * sine + z * cosine) * up;
            distance = Math.max(distance, back + Math.max(Math.abs(right) / wide, Math.abs(above) / high));
        }
        if (!best || distance < best.distance * .97) best = { yaw: turned, distance };
    }
    return { focus, pitch: PITCH, yaw: best.yaw, distance: Math.min(FARTHEST, Math.max(NEAREST, best.distance)) };
}

// What is at each star of a road: a star you were at more than once stands for the last time. By its place in the list of all stars
export function starsOf(stops) {
    const found = new Map();
    stops.forEach((stop, at) => {
        if (stop.place !== null) found.set(stop.place, { place: stop.place, name: stop.name, at, qty: (found.get(stop.place)?.qty ?? 0) + 1 });
    });
    return [...found.values()];
}

// How strong the line to a stop is: the last ones are the brightest, and of a long journey the first are a trace
const LATELY = 25;
export const strengthOf = (at, qty) => qty - at < LATELY ? .8 - .018 * (qty - at) : .3 * Math.min(1, 45 / qty);

// The lines between the stops, each from one place to another with its strength. `chosen` is the stop that was chosen: the line to it and the one
// from it stand out. What you chose yourself is dotted
export function legsOf(stops, chosen, placeOf) {
    const legs = [];
    stops.forEach((stop, at) => {
        if (!stop.line) return;
        const from = placeOf(stops[at - 1].place), to = placeOf(stop.place);
        const isChosen = chosen !== null && (at === chosen || at === chosen + 1);
        const strong = isChosen ? 1 : strengthOf(at, stops.length) * (chosen === null ? 1 : .6);
        if (stop.line === 'way') {
            legs.push({ from, to, strong, isChosen });
            return;
        }
        const between = part => from.map((value, axis) => value + (to[axis] - value) * part);
        const dots = Math.max(3, Math.min(60, Math.round(Math.hypot(...from.map((value, axis) => value - to[axis])) / 5)));
        for (let dot = 0; dot < dots; dot++) legs.push({ from: between(dot / dots), to: between((dot + .45) / dots), strong: strong * .8, isChosen });
    });
    return legs;
}

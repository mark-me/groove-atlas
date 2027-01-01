// What goes round a star: the albums as planets, the oldest closest to it, and a belt of dots with all others
const TURN = Math.PI * 2;
// The first orbit, and how much there is for all of them
const FIRST = 1.75, ROOM = 3.9, MOST_BETWEEN = .62;
const part = value => value - Math.floor(value);

// The orbits of the planets, in the order in which they were given. `star` is a number that makes each star lean its own way
export function orbitsOf(planets, star) {
    const between = Math.min(MOST_BETWEEN, ROOM / Math.max(1, planets.length - 1));
    const old = planets.map((planet, nth) => ({ planet, nth })).sort((one, other) => (one.planet.year || 9999) - (other.planet.year || 9999));
    const orbits = [];
    old.forEach(({ nth }, place) => {
        const radius = FIRST + place * between;
        orbits[nth] = {
            radius, start: place * 2.399 + star % 7,
            // The inner ones go faster
            speed: .00016 / (radius / FIRST) ** 1.5,
            lean: [.1 * Math.sin(star + place * 1.9), .1 * Math.cos(star * 1.3 + place * 2.3)],
        };
    });
    return orbits;
}

// Where on an orbit something is, around a star. `size` makes all orbits smaller on a small screen
export function onOrbit(orbit, angle, star, size) {
    const x = Math.cos(angle) * orbit.radius * size, z = Math.sin(angle) * orbit.radius * size;
    return [star[0] + x, star[1] + x * orbit.lean[0] + z * orbit.lean[1], star[2] + z];
}

export const angleAt = (orbit, time) => orbit.start - time * orbit.speed;

// The dots of the belt, from old to new and from the inside out. Where one is follows from the album, so it is there again the next time
export function beltOf(albums, orbits) {
    const inside = Math.max(FIRST, ...orbits.map(orbit => orbit.radius)) + .6;
    const wide = Math.min(1.7, .22 + .045 * Math.sqrt(albums.length));
    const dots = albums.map((album, nth) => ({
        ...album,
        radius: inside + wide * Math.min(1, Math.max(0, (nth + .5) / albums.length + (part(album.id * .7548777) - .5) * .22)),
        start: part(album.id * .6180339 + nth * .3819) * TURN,
        height: (part(album.id * .5698403) - .5) * (.1 + wide * .1),
    }));
    return { dots, outside: albums.length ? inside + wide + .15 : inside };
}

export function onBelt(dot, time, star, size, lean) {
    const angle = dot.start - time * .0000135;
    const x = Math.cos(angle) * dot.radius * size, z = Math.sin(angle) * dot.radius * size;
    return [star[0] + x, star[1] + dot.height * size + x * .05 * Math.sin(lean) + z * .05 * Math.cos(lean), star[2] + z];
}

// Where the eye of the explorer is, and how it moves. It knows nothing of the page: explorer.js gives it the time
const TURN = Math.PI * 2;
// How far the ship hangs from a star, and how far all is seen from
export const CLOSE = 11, FAR = 900;
// It waits at most so many milliseconds for the sound, in open space: from this part of the flight it goes down to this pace
const [WAITS, SLOWS, LEAST] = [5000, .25, .06];
// The height from which it looks at a star, in radians
export const LOOKS_DOWN = .52;

const mix = (one, other, part) => one + (other - one) * part;
const between = (least, value, most) => Math.min(most, Math.max(least, value));
// The shortest way round
export const turned = angle => {
    const rest = angle % TURN;
    return rest > Math.PI ? rest - TURN : rest < -Math.PI ? rest + TURN : rest;
};
const eased = part => part < .5 ? 4 * part ** 3 : 1 - (2 - 2 * part) ** 3 / 2;

// The direction from what the ship looks at to the ship
function backwards(yaw, pitch) {
    return [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)];
}

export class Ship {
    constructor(isCalm = false) {
        this.isCalm = isCalm;
        // What it looks at, from which side, and how far it is
        this.focus = [0, 0, 0];
        this.yaw = .6;
        this.pitch = .5;
        this.distance = 760;
        // How far it wants to be, and the star it hangs at. Without one it looks at the middle
        this.wanted = 760;
        this.at = null;
        this.flight = null;
        this.isHeld = false;
        // A movement to another view of the same sky, and what it then looks at, when that is not the star
        this.glide = null;
        this.rest = null;
        // How far it still has to turn, and how fast it does
        this.toTurn = 0;
        this.turning = 0;
    }

    get eye() {
        const back = backwards(this.yaw, this.pitch);
        return this.focus.map((value, axis) => value + back[axis] * this.distance);
    }

    // Where on its way it is, from 0 to 1. None without a flight
    get progress() {
        return this.flight?.part ?? null;
    }

    // What is in view now, to come back to
    get view() {
        return { focus: [...this.focus], yaw: this.yaw, pitch: this.pitch, distance: this.wanted };
    }

    // Goes to another view in so many milliseconds. `isBack` is for one at the star, and any other stays what it looks at
    glideTo(view, time, isBack = false) {
        if (this.flight) return;
        this.toTurn = this.turning = 0;
        this.isFar = false;
        this.rest = isBack ? null : [...view.focus];
        this.wanted = view.distance;
        this.glide = { from: { ...this.view, distance: this.distance }, to: { ...view, yaw: this.yaw + turned(view.yaw - this.yaw) }, passed: 0, time: this.isCalm ? 1 : time };
    }

    hangAt(star) {
        this.flight = this.glide = this.rest = null;
        this.at = [...star];
        this.focus = [...star];
        this.distance = this.wanted = CLOSE;
        this.pitch = LOOKS_DOWN;
        this.toTurn = this.turning = 0;
    }

    // Flies to a star in one movement. `onArrival` is called in the step in which it is there, so the picture after it is of the new star
    flyTo(star, onArrival) {
        const from = this.eye;
        const far = Math.hypot(...star.map((value, axis) => value - this.focus[axis]));
        // It hangs on the side it comes from, so it never goes through the star
        const side = Math.atan2(from[0] - star[0], from[2] - star[2]);
        const back = backwards(side, LOOKS_DOWN);
        this.toTurn = this.turning = 0;
        this.glide = this.rest = null;
        this.flight = {
            from, to: star.map((value, axis) => value + back[axis] * CLOSE), star: [...star], onArrival, part: 0, pace: 1, waited: 0, isWaiting: false,
            time: this.isCalm ? 1 : 6500 + Math.min(4000, far * 10), up: Math.min(45, far * .1),
            yawFrom: this.yaw, yawTo: this.yaw + turned(side - this.yaw), pitchFrom: this.pitch,
        };
    }

    // Turns to a side, as a heavy ship does: it begins and ends slowly
    turnTo(yaw) {
        const way = turned(yaw - this.yaw);
        if (this.isCalm) this.yaw += way;
        else this.toTurn = Math.abs(way) < .35 ? 0 : way;
    }

    drag(right, down) {
        if (this.flight) return;
        this.glide = null;
        this.toTurn = 0;
        this.yaw -= right * .005;
        this.pitch = between(-1.45, this.pitch + down * .005, 1.45);
    }

    zoom(times) {
        if (this.flight) return;
        this.glide = null;
        // A long road can be seen from farther away
        this.wanted = between(5, this.wanted * times, Math.max(1500, this.wanted));
    }

    // To all there is, and back
    seeAll(isAll) {
        if (this.flight) return;
        this.glide = this.rest = null;
        this.isFar = isAll;
        this.wanted = isAll ? FAR : CLOSE;
        this.pitch = isAll ? .75 : LOOKS_DOWN;
    }

    // So many milliseconds later
    step(time) {
        if (this.flight) this._fly(time);
        else if (this.glide) this._glide(time);
        else this._hang(time);
    }

    _fly(time) {
        const flight = this.flight;
        // A window that was away for a while does not skip the flight
        const passed = Math.min(250, time);
        const pace = flight.isWaiting && flight.waited < WAITS ? between(LEAST, (.5 - flight.part) / SLOWS, 1) : 1;
        flight.pace += (pace - flight.pace) * Math.min(1, passed * .0025);
        flight.waited += passed * (1 - flight.pace);
        flight.part = Math.min(1, flight.part + passed * flight.pace / flight.time);
        const way = eased(flight.part);
        const eye = flight.from.map((value, axis) => mix(value, flight.to[axis], way) + (axis === 1 ? Math.sin(Math.PI * way) * flight.up : 0));
        const back = eye.map((value, axis) => value - flight.star[axis]);
        this.distance = Math.hypot(...back);
        // In the first half it turns to where it goes, and then keeps that in the middle
        const half = Math.min(1, flight.part * 2), toIt = half * half * (3 - 2 * half);
        flight.yawTo += turned(Math.atan2(back[0], back[2]) - flight.yawTo);
        this.yaw = mix(flight.yawFrom, flight.yawTo, toIt);
        this.pitch = mix(flight.pitchFrom, Math.asin(back[1] / this.distance), toIt);
        const looks = backwards(this.yaw, this.pitch);
        this.focus = eye.map((value, axis) => value - looks[axis] * this.distance);
        if (flight.part < 1) return;
        this.flight = null;
        this.at = flight.star;
        this.focus = [...flight.star];
        this.wanted = this.distance;
        this.isFar = false;
        flight.onArrival?.();
    }

    _glide(time) {
        const { from, to } = this.glide;
        this.glide.passed += Math.min(250, time);
        const part = Math.min(1, this.glide.passed / this.glide.time), way = eased(part);
        for (const name of ['yaw', 'pitch', 'distance']) this[name] = mix(from[name], to[name], way);
        this.focus = from.focus.map((value, axis) => mix(value, to.focus[axis], way));
        if (part === 1) this.glide = null;
    }

    _hang(time) {
        const near = this.isCalm ? 1 : Math.min(1, time * .006), calm = this.isCalm ? 1 : Math.min(1, time * .004);
        this.distance += (this.wanted - this.distance) * near;
        const target = this.rest ?? (this.isFar || !this.at ? [0, 0, 0] : this.at);
        this.focus = this.focus.map((value, axis) => value + (target[axis] - value) * calm);
        if (this.isHeld) {
            this.toTurn = this.turning = 0;
            return;
        }
        const seconds = Math.min(.05, time / 1000), pull = .85;
        this.turning += (this.toTurn * pull * pull - 2 * pull * this.turning) * seconds;
        this.yaw += this.turning * seconds;
        this.toTurn -= this.turning * seconds;
        if (Math.abs(this.toTurn) < .002 && Math.abs(this.turning) < .002) this.toTurn = this.turning = 0;
        // Never quite still
        if (!this.isCalm) this.yaw += time * .00002;
    }
}

// The matrix that puts a place in the picture. `aside` moves the middle, in halves of the picture, to make room for a panel
export function matrixOf(ship, width, height, aside = [0, 0]) {
    const back = backwards(ship.yaw, ship.pitch), eye = ship.eye;
    const flat = Math.hypot(back[0], back[2]);
    const right = [back[2] / flat, 0, -back[0] / flat];
    const up = [back[1] * right[2], back[2] * right[0] - back[0] * right[2], -back[1] * right[0]];
    const along = axis => -(axis[0] * eye[0] + axis[1] * eye[1] + axis[2] * eye[2]);
    const view = [right[0], up[0], back[0], 0, right[1], up[1], back[1], 0, right[2], up[2], back[2], 0, along(right), along(up), along(back), 1];
    const zoom = 1 / Math.tan(.5), nearest = .05, farthest = 6000;
    const lens = [
        zoom * height / width, 0, 0, 0, 0, zoom, 0, 0, -aside[0], -aside[1], (farthest + nearest) / (nearest - farthest), -1,
        0, 0, 2 * farthest * nearest / (nearest - farthest), 0,
    ];
    const all = new Float32Array(16);
    for (let column = 0; column < 4; column++) {
        for (let row = 0; row < 4; row++) {
            for (let n = 0; n < 4; n++) all[column * 4 + row] += lens[n * 4 + row] * view[column * 4 + n];
        }
    }
    return all;
}

// Where a place is in the picture, in pixels, and how deep: 0 or less is behind the ship
export function projected(matrix, [x, y, z], width, height) {
    const deep = matrix[3] * x + matrix[7] * y + matrix[11] * z + matrix[15], size = Math.abs(deep) || 1e-6;
    return [
        ((matrix[0] * x + matrix[4] * y + matrix[8] * z + matrix[12]) / size + 1) / 2 * width,
        (1 - (matrix[1] * x + matrix[5] * y + matrix[9] * z + matrix[13]) / size) / 2 * height,
        deep,
    ];
}

// Where a line from a place in view to another one is going on the screen, in pixels: to that place, or when that is behind
// the ship to the point where the line passes it. That is how the lines are drawn too: sky_picture.js
export function lineTo(matrix, from, to, width, height) {
    const near = projected(matrix, from, width, height)[2], deep = projected(matrix, to, width, height)[2], least = .1;
    const part = deep < least && near > least ? (near - least) / (near - deep) : 1;
    return projected(matrix, from.map((value, axis) => value + (to[axis] - value) * part), width, height).slice(0, 2);
}

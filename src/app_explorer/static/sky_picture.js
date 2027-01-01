// Draws the sky of the explorer with WebGL, without a library: the stars, and the lines, orbits and belt around where you are
const COLOURS = {
    'Jazz': [1, .72, .3], 'Rock': [.35, .8, .78], 'Pop': [1, .55, .75], 'Folk, World, & Country': [.6, .85, .45], 'Blues': [.4, .6, 1], 'Funk / Soul': [1, .5, .38],
    'Electronic': [.72, .55, 1], 'Classical': [.95, .95, 1], 'Stage & Screen': [.85, .75, .6], 'Latin': [1, .4, .5], 'Hip Hop': [.8, .8, .35], 'Reggae': [.4, .9, .5],
};
const OTHER = [.8, .8, .8];

// A light is a dot that is brightest in its middle. One you were at is larger from afar
const STAR = [`#version 300 es
layout(location=0) in vec3 place;
layout(location=1) in vec4 colour;
layout(location=2) in float radius;
layout(location=3) in float visited;
uniform mat4 matrix;
uniform float size, bright, dim;
out vec3 tint;
out float strength, middle;
void main() {
    gl_Position = matrix * vec4(place, 1.);
    float deep = max(gl_Position.w, .1);
    float wide = radius * size / deep;
    gl_PointSize = wide < 14. ? max(wide, 1.9) : 14. + (min(wide, 200.) - 14.) * .32;
    tint = colour.rgb;
    strength = (visited > .5 ? 1. : dim) * min(1., (visited > .5 ? 1. : colour.a) * bright) * clamp(wide / 1.6, .55, 1.) * smoothstep(.4, 3., deep);
    middle = visited > .5 ? 1. : colour.a;
}`, `#version 300 es
precision highp float;
in vec3 tint;
in float strength, middle;
out vec4 light;
void main() {
    vec2 from = gl_PointCoord * 2. - 1.;
    float far = dot(from, from);
    if (far > 1.) discard;
    light = vec4(tint * pow(1. - far, 3.) + vec3(1.) * pow(1. - far, 14.) * middle * .9, 1.) * strength;
}`];
const LINE = [`#version 300 es
layout(location=0) in vec3 place;
layout(location=1) in vec4 colour;
uniform mat4 matrix;
out vec4 tint;
void main() {
    gl_Position = matrix * vec4(place, 1.);
    tint = colour;
}`, `#version 300 es
precision highp float;
in vec4 tint;
out vec4 light;
void main() { light = vec4(tint.rgb * tint.a, tint.a); }`];

// A line of more than a pixel, which WebGL has not: two triangles along it. Each corner knows both ends, and on which side it is
const ROAD = [`#version 300 es
layout(location=0) in vec3 place;
layout(location=1) in vec3 other;
layout(location=2) in vec4 colour;
layout(location=3) in float side;
uniform mat4 matrix;
uniform vec2 screen;
uniform float wide;
out vec4 tint;
// What is behind the eye would be mirrored, so such an end moves along the line to just before it
vec4 before(vec4 one, vec4 two) { return one.w < .1 && two.w > .1 ? mix(one, two, (.1 - one.w) / (two.w - one.w)) : one; }
void main() {
    vec4 far = matrix * vec4(other, 1.), near = matrix * vec4(place, 1.);
    vec4 here = before(near, far), there = before(far, near);
    vec2 along = (there.xy / there.w - here.xy / here.w) * screen;
    vec2 across = length(along) > .001 ? normalize(vec2(-along.y, along.x)) : vec2(0.);
    gl_Position = here + vec4(across * side * wide / screen * here.w, 0., 0.);
    tint = colour;
}`, LINE[1]];

// The corners of such a line, for `setRoad`
export function strip(from, to, colour, strong) {
    const corner = (one, other, side) => [...one, ...other, ...colour, strong, side];
    // Seen from the other end, the same side is the other one
    const [a, b, c, d] = [corner(from, to, 1), corner(from, to, -1), corner(to, from, -1), corner(to, from, 1)];
    return [...a, ...b, ...c, ...b, ...c, ...d];
}

// The places of the stars, and how each looks, from what the server sends: analytics/sky.py says what is in it
export function unpacked(bytes, { qty, step, genres }) {
    const numbers = new DataView(bytes);
    const column = (nth, star) => 2 * (nth * qty + star);
    const places = new Float32Array(qty * 3), looks = new Float32Array(qty * 8);
    for (let star = 0; star < qty; star++) {
        for (let axis = 0; axis < 3; axis++) places[star * 3 + axis] = looks[star * 8 + axis] = numbers.getInt16(column(axis, star), true) * step;
        const kind = numbers.getUint16(column(3, star), true), known = numbers.getUint16(column(4, star), true);
        const ties = kind >> 8, own = known >> 8, fame = (known & 255) / 255;
        looks.set(COLOURS[genres[kind & 255]] ?? OTHER, star * 8 + 3);
        looks[star * 8 + 6] = own ? .95 : .13 + .3 * fame;
        looks[star * 8 + 7] = own ? 1.5 + Math.sqrt(own) * .45 : .75 + Math.min(ties, 12) * .07 + fame * .4;
    }
    return { places, looks };
}

// A line, for `lines` of the picture: its two ends, its colour, and how strong it is at each
export const line = (from, to, colour, strong, end = strong) => [...from, ...colour, strong, ...to, ...colour, end];

export class Picture {
    // Null when the browser cannot draw it
    static on(canvas) {
        const gl = canvas.getContext('webgl2', { antialias: true, alpha: false });
        // A phone can take it away from a page in the background. Loading the page again draws all of it anew
        canvas.addEventListener('webglcontextlost', event => event.preventDefault());
        canvas.addEventListener('webglcontextrestored', () => location.reload());
        return gl && new Picture(canvas, gl);
    }

    constructor(canvas, gl) {
        this.canvas = canvas;
        this.gl = gl;
        this.star = this._program(STAR);
        this.lineOf = this._program(LINE);
        this.roadOf = this._program(ROAD);
        // How bright the stars are where you were not, from 0 to 1
        this.dim = 1;
        this.qty = 0;
        this.ways = this._kept([[0, 3], [1, 4]]);
        this.orbits = this._kept([[0, 3], [1, 4]]);
        this.belt = this._kept([[0, 3], [1, 4], [2, 1]]);
        this.road = this._kept([[0, 3], [1, 3], [2, 4], [3, 1]]);
    }

    _program(sources) {
        const gl = this.gl, program = gl.createProgram();
        sources.forEach((source, nth) => {
            const shader = gl.createShader(nth ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
            gl.shaderSource(shader, source);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
            gl.attachShader(program, shader);
        });
        gl.linkProgram(program);
        const at = name => gl.getUniformLocation(program, name);
        return { program, matrix: at('matrix'), size: at('size'), bright: at('bright'), dim: at('dim'), screen: at('screen'), wide: at('wide') };
    }

    // Room for numbers that change, with how many of them each part of a point takes
    _kept(parts) {
        const gl = this.gl, kept = { points: gl.createVertexArray(), buffer: gl.createBuffer(), each: parts.reduce((sum, [, many]) => sum + many, 0), qty: 0 };
        gl.bindVertexArray(kept.points);
        gl.bindBuffer(gl.ARRAY_BUFFER, kept.buffer);
        let from = 0;
        for (const [place, many] of parts) {
            gl.enableVertexAttribArray(place);
            gl.vertexAttribPointer(place, many, gl.FLOAT, false, kept.each * 4, from * 4);
            from += many;
        }
        gl.bindVertexArray(null);
        return kept;
    }

    _fill(kept, numbers) {
        const gl = this.gl;
        kept.qty = numbers.length / kept.each;
        gl.bindBuffer(gl.ARRAY_BUFFER, kept.buffer);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(numbers), gl.DYNAMIC_DRAW);
    }

    setStars(looks) {
        const gl = this.gl;
        this.stars = this._kept([[0, 3], [1, 4], [2, 1]]);
        this._fill(this.stars, looks);
        this.qty = this.stars.qty;
        this.visited = gl.createBuffer();
        gl.bindVertexArray(this.stars.points);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.visited);
        gl.enableVertexAttribArray(3);
        gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 4, 0);
        gl.bindVertexArray(null);
        this.setVisited([]);
    }

    // The stars you were at, by their place in the list
    setVisited(stars) {
        const gl = this.gl, lit = new Float32Array(this.qty);
        for (const star of stars) lit[star] = 1;
        gl.bindBuffer(gl.ARRAY_BUFFER, this.visited);
        gl.bufferData(gl.ARRAY_BUFFER, lit, gl.DYNAMIC_DRAW);
    }

    setWays(lines) { this._fill(this.ways, lines); }
    setOrbits(lines) { this._fill(this.orbits, lines); }
    setRoad(strips) { this._fill(this.road, strips); }
    setBelt(dots) { this._fill(this.belt, dots); }

    // As many pixels as the screen has, two for each of the page at most
    fit() {
        const sharp = Math.min(devicePixelRatio || 1, 2), width = Math.round(innerWidth * sharp), height = Math.round(innerHeight * sharp);
        if (this.canvas.width !== width || this.canvas.height !== height) Object.assign(this.canvas, { width, height });
    }

    draw(matrix, distance) {
        const gl = this.gl;
        gl.viewport(0, 0, this.canvas.width, this.canvas.height);
        gl.clearColor(.018, .05, .07, 1);
        gl.clear(gl.COLOR_BUFFER_BIT);
        // Lights that are on each other are brighter together
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE);
        gl.useProgram(this.lineOf.program);
        gl.uniformMatrix4fv(this.lineOf.matrix, false, matrix);
        for (const kept of [this.ways, this.orbits]) this._show(kept, gl.LINES);
        gl.useProgram(this.roadOf.program);
        gl.uniformMatrix4fv(this.roadOf.matrix, false, matrix);
        gl.uniform2f(this.roadOf.screen, this.canvas.width, this.canvas.height);
        gl.uniform1f(this.roadOf.wide, 2.5 * this.canvas.width / innerWidth);
        this._show(this.road, gl.TRIANGLES);
        gl.useProgram(this.star.program);
        gl.uniformMatrix4fv(this.star.matrix, false, matrix);
        gl.uniform1f(this.star.size, this.canvas.height * 1.05);
        gl.uniform1f(this.star.bright, 1 + Math.min(2.6, distance / 260));
        gl.uniform1f(this.star.dim, this.dim);
        gl.vertexAttrib1f(3, 0);
        this._show(this.belt, gl.POINTS);
        if (this.stars) this._show(this.stars, gl.POINTS);
    }

    _show(kept, kind) {
        if (!kept.qty) return;
        this.gl.bindVertexArray(kept.points);
        this.gl.drawArrays(kind, 0, kept.qty);
    }
}

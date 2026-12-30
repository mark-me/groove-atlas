// Plays the scenes of The Lines Between Your Records: a picture that changes in steps, with a sentence at each.
// A page asks for one with <div class="graph-play" data-scene="…">. graph_scenes.py makes them.
(function () {
  const HERE = document.currentScript.src;
  const SVG = "http://www.w3.org/2000/svg";
  const START = { x: 0, y: 0, w: 0, h: 0, s: 0, o: 0, c: "none", t: "", a: "below" };
  const LINE = { w: 1, o: 0, c: "line" };
  const NUMBERS = { n: ["x", "y", "w", "h", "s", "o"], l: ["w", "o"] };
  let scenes = null;

  // The scenes are fetched once, and only for a page that plays one
  function fetched() {
    scenes ??= new Promise((done, failed) => {
      const script = document.createElement("script");
      script.src = new URL("scenes.js", HERE);
      script.onload = () => done(window.GRAPH_SCENES);
      script.onerror = failed;
      document.head.append(script);
    });
    return scenes;
  }

  // Everything as it is after each step: a step only has what changes
  function whole(steps) {
    const all = [];
    for (const step of steps) {
      const before = all.at(-1) ?? { n: {}, l: {} };
      const now = { n: { ...before.n }, l: { ...before.l } };
      for (const kind of ["n", "l"]) {
        for (const [id, change] of Object.entries(step[kind])) {
          const { d, p, ...rest } = change;
          now[kind][id] = { ...(before[kind][id] ?? (kind === "n" ? START : LINE)), ...rest };
        }
      }
      all.push(now);
    }
    return all;
  }

  const make = (name, parent) => parent.appendChild(document.createElementNS(SVG, name));
  const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2);
  const mix = (one, other, t) => one + (other - one) * t;

  function button(text, label) {
    const made = document.createElement("button");
    made.type = "button";
    made.textContent = text;
    if (label) made.setAttribute("aria-label", label);
    return made;
  }

  function play(box, scene) {
    const states = whole(scene.steps);
    const ids = { n: Object.keys(states.at(-1).n), l: Object.keys(states.at(-1).l) };
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    let at = 0;
    let frame = null;
    let timer = null;

    box.textContent = "";
    const title = box.appendChild(document.createElement("p"));
    title.className = "graph-play-title";
    title.textContent = scene.title;
    const svg = make("svg", box);
    svg.setAttribute("viewBox", `0 0 640 ${scene.h}`);
    svg.setAttribute("aria-hidden", "true");
    const lines = Object.fromEntries(ids.l.map((id) => [id, make("line", svg)]));
    const points = Object.fromEntries(
      ids.n.map((id) => {
        const group = make("g", svg);
        return [id, { group, shape: make("rect", group), text: make("text", group) }];
      }),
    );
    // The longest sentence decides the height, so that nothing moves below it
    const room = box.appendChild(document.createElement("div"));
    room.className = "graph-play-room";
    for (const step of scene.steps) {
      const ghost = room.appendChild(document.createElement("p"));
      ghost.textContent = step.say;
      ghost.setAttribute("aria-hidden", "true");
    }
    const say = room.appendChild(document.createElement("p"));
    say.setAttribute("aria-live", "polite");
    const bar = box.appendChild(document.createElement("div"));
    bar.className = "graph-play-bar";
    const start = button("Play");
    const back = button("Back", "One step back");
    const next = button("Next", "One step further");
    const count = document.createElement("span");
    bar.append(start, back, next, count);

    function draw(now) {
      for (const id of ids.n) {
        const { group, shape, text } = points[id];
        const it = now.n[id] ?? START;
        group.setAttribute("opacity", it.o);
        shape.setAttribute("x", it.x - it.w / 2);
        shape.setAttribute("y", it.y - it.h / 2);
        shape.setAttribute("width", it.w);
        shape.setAttribute("height", it.h);
        shape.setAttribute("rx", mix(Math.min(4, it.w / 4), it.w / 2, it.s));
        group.setAttribute("class", `is-${it.c}${it.big ? " is-big" : ""}`);
        text.textContent = it.t;
        text.setAttribute("class", `at-${it.a}`);
        text.setAttribute("x", it.a === "right" ? it.x + (it.w ? it.w / 2 + 10 : 0) : it.x);
        text.setAttribute("y", it.a === "below" ? it.y + it.h / 2 + 20 : it.y + 6);
      }
      for (const id of ids.l) {
        const it = now.l[id] ?? LINE;
        const [one, other] = id.split("|").map((end) => now.n[end] ?? START);
        for (const [key, value] of Object.entries({ x1: one.x, y1: one.y, x2: other.x, y2: other.y })) lines[id].setAttribute(key, value);
        lines[id].setAttribute("class", `is-${it.c}`);
        lines[id].setAttribute("stroke-width", it.w);
        lines[id].setAttribute("opacity", it.o);
      }
    }

    function between(from, to, step, passed, ms) {
      const now = { n: {}, l: {} };
      for (const kind of ["n", "l"]) {
        for (const id of ids[kind]) {
          const last = to[kind][id];
          if (!last) continue;
          // What was not there yet appears in its place, and does not come from the corner
          const first = from[kind][id] ?? { ...last, o: 0 };
          const { d = 0, p } = step[kind][id] ?? {};
          const t = Math.min(1, Math.max(0, (passed - d) / ms));
          const value = { ...(t > 0 ? last : first) };
          for (const key of NUMBERS[kind]) value[key] = mix(first[key], last[key], ease(t));
          if (p) {
            const stops = [[first.x, first.y], ...p];
            const place = ease(t) * (stops.length - 1);
            const k = Math.min(stops.length - 2, Math.floor(place));
            value.x = mix(stops[k][0], stops[k + 1][0], place - k);
            value.y = mix(stops[k][1], stops[k + 1][1], place - k);
          }
          // A text or a colour that goes away is there until it is gone
          if (last.o === 0) [value.t, value.c] = [first.t, first.c];
          now[kind][id] = value;
        }
      }
      return now;
    }

    function go(to, then) {
      cancelAnimationFrame(frame);
      const from = states[at];
      const step = scene.steps[to];
      const isOn = to === at + 1 && !calm.matches;
      at = to;
      say.textContent = step.say;
      count.textContent = `${to + 1} of ${states.length}`;
      back.disabled = to === 0;
      next.disabled = to === states.length - 1;
      if (!isOn) {
        draw(states[to]);
        then?.();
        return;
      }
      const ms = step.ms ?? 900;
      const wait = Math.max(0, ...[...Object.values(step.n), ...Object.values(step.l)].map((change) => change.d ?? 0));
      const began = performance.now();
      const tick = (clock) => {
        const passed = clock - began;
        if (!box.isConnected) return;
        if (passed >= ms + wait) {
          draw(states[to]);
          then?.();
          return;
        }
        draw(between(from, states[to], step, passed, ms));
        frame = requestAnimationFrame(tick);
      };
      frame = requestAnimationFrame(tick);
    }

    function pause() {
      clearTimeout(timer);
      timer = null;
      start.textContent = at === states.length - 1 ? "Again" : "Play";
    }

    // Long enough to read the sentence, and then the next step
    function onward() {
      if (at === states.length - 1) return pause();
      timer = setTimeout(() => {
        if (box.isConnected) go(at + 1, () => timer !== null && onward());
      }, 1200 + scene.steps[at].say.length * 45);
    }

    start.addEventListener("click", () => {
      if (timer !== null) return pause();
      if (at === states.length - 1) go(0);
      start.textContent = "Pause";
      onward();
    });
    back.addEventListener("click", () => {
      go(at - 1);
      pause();
    });
    next.addEventListener("click", () => {
      go(at + 1);
      pause();
    });
    draw(states[0]);
    go(0);
  }

  function all() {
    const boxes = document.querySelectorAll(".graph-play[data-scene]:not([data-is-made])");
    if (!boxes.length) return;
    fetched().then((found) => {
      for (const box of boxes) {
        if (box.dataset.isMade || !found[box.dataset.scene]) continue;
        box.dataset.isMade = "yes";
        play(box, found[box.dataset.scene]);
      }
    });
  }

  // The theme changes pages without loading them anew, and says so here
  if (window.document$) window.document$.subscribe(all);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", all);
  else all();
})();

// Discover: which album is next to the radar, and the stack that goes through them one at a time
const get = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
// The place in the list of the one that is shown, from 1. In the stack, one past the last is the end
let place = 1;
let inStack = false;

// On a phone a part of them is not there, and in the stack none
const circles = () => all('.radar-release').filter(circle => circle.offsetParent);
const placeOf = circle => Number(circle.dataset.place);

function show(wanted) {
    const ones = all('.one');
    const shown = circles();
    // The radar does not have what is without a year
    const circle = shown.find(one => placeOf(one) >= wanted) ?? shown.at(-1);
    place = !inStack && circle ? placeOf(circle) : Math.min(wanted, ones.length + 1);
    const one = ones[place - 1];
    ones.forEach(other => { other.hidden = other !== one; });
    all('.radar-release').forEach(other => {
        const isOn = other === circle;
        other.classList.toggle('is-chosen', isOn);
        other.setAttribute('aria-pressed', isOn);
        other.tabIndex = isOn ? 0 : -1;
    });
    document.querySelector('.ones-buttons').hidden = !one;
    get('stack-end').hidden = Boolean(one);
    if (one) {
        const link = one.querySelector('h3 a');
        const open = get('one-open');
        open.href = link.href;
        open.target = link.target;
        open.rel = link.rel;
        const hide = get('one-hide');
        // A guest has no such button
        if (hide) Object.assign(hide.dataset, { hide: one.dataset.hideAddress, title: link.textContent });
        // So the cover is there when it is its turn
        ones[place]?.querySelector('img').setAttribute('loading', 'eager');
    }
    say(one, ones.length - place);
}

// For the eyes how many there are to go, and for a screen reader also what is shown now
function say(one, left) {
    const line = get('stack-left');
    line.textContent = '';
    if (!inStack || !one) return;
    const name = document.createElement('span');
    name.className = 'visually-hidden';
    name.textContent = `${one.querySelector('h3').textContent}, ${one.querySelector('p').textContent}. `;
    line.append(name, left ? `${left} more to go` : 'This is the last one');
}

function turn(toStack) {
    inStack = toStack;
    get('radar').classList.toggle('is-stack', inStack);
    get('look-through').textContent = !inStack ? 'Look through them'
        : get('radar').classList.contains('is-empty') ? 'Back' : 'Back to the radar';
    get('stack-next').hidden = !inStack;
}

// After opening the page, and each time a part of it is put in anew
function setUp() {
    const radar = get('radar');
    if (!radar || radar.dataset.ready) return;
    radar.dataset.ready = 'true';
    get('look-through').hidden = false;
    all('.radar-release').forEach(circle => circle.setAttribute('role', 'button'));
    turn(inStack);
    show(place);
}

// A finger does not have to be exactly on it
function nearest(event) {
    const far = circle => {
        const box = circle.getBoundingClientRect();
        return Math.hypot(box.x + box.width / 2 - event.clientX, box.y + box.height / 2 - event.clientY);
    };
    const [distance, circle] = circles().map(one => [far(one), one]).sort((a, b) => a[0] - b[0])[0] ?? [];
    return distance < 24 ? circle : null;
}

document.addEventListener('click', event => {
    const screen = event.target.closest('.radar-screen');
    if (screen && !(event.ctrlKey || event.metaKey || event.shiftKey)) {
        // With the keyboard there is no place that was pointed at
        const circle = event.detail ? nearest(event) : event.target.closest('.radar-release');
        event.preventDefault();
        if (circle) {
            circle.focus({ preventScroll: true });
            show(placeOf(circle));
        }
        return;
    }
    const button = event.target.closest('button');
    if (button?.id === 'look-through') {
        turn(!inStack);
        show(1);
    } else if (button?.id === 'stack-next') {
        show(place + 1);
        // The button went with the last one
        if (get('stack-next').offsetParent === null) get('stack-end').focus();
    } else if (button?.id === 'stack-again') {
        show(1);
        get('stack-next').focus();
    }
});

document.addEventListener('keydown', event => {
    const circle = event.target.closest?.('.radar-release');
    if (!circle) return;
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (event.key === ' ') event.preventDefault();
    if (!step) return;
    event.preventDefault();
    const shown = circles();
    const next = shown[shown.indexOf(circle) + step];
    if (!next) return;
    show(placeOf(next));
    next.focus();
});

// Another choice starts at its best known. Hiding an album does not: the next one takes its place
document.addEventListener('htmx:beforeRequest', event => {
    if (event.detail.target.id === 'found') place = 1;
});
document.addEventListener('htmx:afterSettle', setUp);
document.addEventListener('htmx:historyRestore', () => {
    place = 1;
    setUp();
});
// hidden.js brought it back, to its place
document.addEventListener('missed:back', event => {
    const back = all('.one').findIndex(one => one.dataset.hideAddress === event.detail);
    if (back >= 0) show(back + 1);
});
// A window that gets smaller can lose the circle that was chosen
matchMedia('(max-width: 575px)').addEventListener('change', () => { if (get('radar')) show(place); });
setUp();

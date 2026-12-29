// Makes the parts of a picture one stop for the keyboard: the arrows go from one to the next.
// `chosen` is called with the part that is reached, or pointed at with a mouse
export function oneStop(parts, chosen) {
    const stop = part => parts.forEach(other => { other.setAttribute('tabindex', other === part ? 0 : -1); });
    if (parts.length) stop(parts[0]);
    parts.forEach((part, place) => {
        part.addEventListener('focus', () => { stop(part); chosen(part); });
        part.addEventListener('pointerenter', event => { if (event.pointerType !== 'touch') chosen(part); });
        part.addEventListener('keydown', event => {
            const next = parts[place + ({ ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key] ?? NaN)];
            if (!next) return;
            event.preventDefault();
            next.focus();
        });
    });
}

// A line below a picture says what the part you point at is
export function readBelow(selector, idLine) {
    const parts = [...document.querySelectorAll(selector)];
    const choose = part => {
        parts.forEach(other => other.classList.toggle('is-chosen', other === part));
        document.getElementById(idLine).textContent = part.getAttribute('aria-label');
    };
    oneStop(parts, choose);
    // A finger points at nothing, it taps
    let before;
    parts.forEach(part => {
        part.addEventListener('pointerdown', () => { before = part.classList.contains('is-chosen'); });
        part.addEventListener('click', event => {
            // One that opens something does so at the second tap, so the first one can say what it is
            if (event.pointerType === 'touch' && !before) event.preventDefault();
            choose(part);
        });
    });
}

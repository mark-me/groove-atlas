// The label of the record says which year you point at, and how many records it has
import { oneStop } from './one_stop.js';

oneStop([...document.querySelectorAll('.figures-year')], ray => {
    document.getElementById('ray-year').textContent = ray.dataset.year;
    document.getElementById('ray-qty').textContent = ray.dataset.qty;
});

// A line below a picture says what the part you point at is
function readBelow(selector, idLine) {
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

readBelow('.wave-load', 'wave-about');
readBelow('.stairs-step', 'stairs-about');
readBelow('.balloon', 'balloons-about');
readBelow('.fader', 'desk-about');
// The last load and the last purchase are in view first
document.querySelectorAll('.wave-scroll, .balloons-scroll').forEach(part => part.scrollTo({ left: 1e6 }));
// A slider that is open is in view, also on a phone
const open = document.querySelector('.fader.is-open');
if (open) open.closest('.figures-scroll').scrollTo({ left: open.offsetLeft - 120 });

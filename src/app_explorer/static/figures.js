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
    parts.forEach(part => part.addEventListener('click', () => choose(part)));
}

readBelow('.wave-load', 'wave-about');
readBelow('.stairs-step', 'stairs-about');
// The last load is what the sentence above is about
document.querySelector('.wave-scroll')?.scrollTo({ left: 1e6 });

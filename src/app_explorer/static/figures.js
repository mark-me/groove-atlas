// The label of the record says which year you point at, and how many records it has
import { oneStop } from './one_stop.js';

oneStop([...document.querySelectorAll('.figures-year')], ray => {
    document.getElementById('ray-year').textContent = ray.dataset.year;
    document.getElementById('ray-qty').textContent = ray.dataset.qty;
});

// The value over time: a line below the picture says what a load found
const loads = [...document.querySelectorAll('.wave-load')];
const about = document.getElementById('wave-about');

function choose(load) {
    loads.forEach(other => other.classList.toggle('is-chosen', other === load));
    about.textContent = load.getAttribute('aria-label');
}

oneStop(loads, choose);
// The last load is what the sentence above is about
document.querySelector('.wave-scroll')?.scrollTo({ left: 1e6 });
// A finger points at nothing, it taps
loads.forEach(load => load.addEventListener('click', () => choose(load)));

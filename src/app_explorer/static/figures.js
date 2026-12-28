// The label of the record says which year you point at, and how many records it has
import { oneStop } from './one_stop.js';

oneStop([...document.querySelectorAll('.figures-year')], ray => {
    document.getElementById('ray-year').textContent = ray.dataset.year;
    document.getElementById('ray-qty').textContent = ray.dataset.qty;
});

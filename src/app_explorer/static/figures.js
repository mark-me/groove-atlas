import { oneStop, readBelow } from './one_stop.js';

// Until v0.7.0 everything was on the first tab. What is after the # does not reach the server, so an
// old link to a part goes on from here
const tab = { value: 'value', changed: 'value', purchases: 'value', desk: 'value', wanted: 'rare' }[location.hash.slice(1)];
if (tab && !document.querySelector(location.hash)) location.replace(`/figures/${tab}${location.hash}`);

// The label of the record says which year you point at, and how many records it has
oneStop([...document.querySelectorAll('.figures-year')], ray => {
    document.getElementById('ray-year').textContent = ray.dataset.year;
    document.getElementById('ray-qty').textContent = ray.dataset.qty;
});

readBelow('.wave-load', 'wave-about');
readBelow('.stairs-step', 'stairs-about');
readBelow('.balloon', 'balloons-about');
readBelow('.fader', 'desk-about');
// The last load and the last purchase are in view first
document.querySelectorAll('.wave-scroll, .balloons-scroll').forEach(part => part.scrollTo({ left: 1e6 }));
// A slider that is open is in view, also on a phone
const open = document.querySelector('.fader.is-open');
if (open) open.closest('.figures-scroll').scrollTo({ left: open.offsetLeft - 120 });

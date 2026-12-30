import { readBelow } from './one_stop.js';

const read = () => {
    if (!document.querySelector('.radar-release.is-chosen, .radar-release[tabindex]')) readBelow('.radar-release', 'radar-about');
};

read();
// Hiding an album puts the radar in anew
document.addEventListener('htmx:afterSettle', read);

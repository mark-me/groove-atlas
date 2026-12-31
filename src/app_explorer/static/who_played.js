// Who of a band plays on which album: a line below the table says what the block is that you point at, and a
// button shows the members after the first ones. Without this script all of them are there
import { readBelow } from './one_stop.js';

function prepare() {
    const about = document.getElementById('played-about');
    // Going back puts in the page as it was, with this done already
    if (!about || about.dataset.ready) return;
    about.dataset.ready = '1';
    about.hidden = false;
    readBelow('.played-block', 'played-about');
    const more = document.getElementById('played-more');
    if (!more) return;
    const others = document.querySelectorAll('.played [data-more]');
    others.forEach(row => { row.hidden = true; });
    more.hidden = false;
    more.addEventListener('click', () => {
        others.forEach(row => { row.hidden = false; });
        more.hidden = true;
        // The button is gone, and what is new starts here
        others[0].querySelector('a').focus({ preventScroll: true });
    });
}

document.addEventListener('htmx:historyRestore', () => {
    delete document.getElementById('played-about')?.dataset.ready;
    prepare();
});
prepare();

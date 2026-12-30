// The map of styles. The server draws it, and htmx puts the one with another style chosen in its place
let left = 0;
let isListOpen = false;
let chosen = null;

const sky = () => document.querySelector('.styles-sky');

// On a phone the map is wider than the screen: show the part with the chosen one
function showChosen() {
    const spot = sky()?.querySelector('.is-chosen')?.getBoundingClientRect();
    const window_ = sky()?.getBoundingClientRect();
    if (!spot || (spot.left >= window_.left && spot.right <= window_.right)) return;
    sky().scrollLeft += spot.left + spot.width / 2 - window_.left - window_.width / 2;
}

document.addEventListener('htmx:beforeRequest', event => {
    const link = event.target.closest?.('#styles a');
    if (!link) return;
    left = sky().scrollLeft;
    isListOpen = document.querySelector('.styles-list').open;
    // From the map with a mouse or a finger, the map stays in view. Otherwise what is chosen is read out
    const isPointed = event.detail.requestConfig.triggeringEvent?.detail > 0;
    chosen = isPointed && link.closest('.styles-sky') ? link.id : 'chosen';
});

document.addEventListener('htmx:afterSettle', () => {
    if (!chosen) return;
    sky().scrollLeft = left;
    document.querySelector('.styles-list').open = isListOpen;
    showChosen();
    document.getElementById(chosen)?.focus({ preventScroll: chosen !== 'chosen' });
    chosen = null;
});

showChosen();

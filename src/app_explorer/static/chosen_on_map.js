// A map on which one is chosen, such as that of the styles. The server draws it, and htmx puts the one with
// another chosen in its place. This keeps what is in view, and the focus
export function keepMap({ page, map, list }) {
    let left = 0;
    let isListOpen = false;
    let chosen = null;

    const sky = () => document.querySelector(map);

    // On a small screen the map is wider than the screen: show the part with the chosen one
    function showChosen() {
        const spot = sky()?.querySelector('[aria-current]')?.getBoundingClientRect();
        const window_ = sky()?.getBoundingClientRect();
        if (!spot || (spot.left >= window_.left && spot.right <= window_.right)) return;
        sky().scrollLeft += spot.left + spot.width / 2 - window_.left - window_.width / 2;
    }

    document.addEventListener('htmx:beforeRequest', event => {
        const link = event.target.closest?.(`${page} a`);
        if (!link) return;
        left = sky().scrollLeft;
        isListOpen = document.querySelector(list).open;
        // From the map with a mouse or a finger, the map stays in view. Otherwise what is chosen is read out
        const { pointerType, detail } = event.detail.requestConfig.triggeringEvent ?? {};
        // Firefox counts a click with the keyboard too, and an older browser does not say what clicked
        const isPointed = pointerType === undefined ? detail > 0 : pointerType !== '';
        chosen = isPointed && link.closest(map) ? link.id : 'chosen';
    });

    document.addEventListener('htmx:afterSettle', () => {
        if (!chosen) return;
        sky().scrollLeft = left;
        document.querySelector(list).open = isListOpen;
        showChosen();
        document.getElementById(chosen)?.focus({ preventScroll: chosen !== 'chosen' });
        chosen = null;
    });

    showChosen();
}

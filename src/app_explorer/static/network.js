// The network around one artist. The server draws it, and htmx puts the next one in its place
let next = null;

// Who was in the middle last, to go back to from the start. In this browser only
const LAST = 'connections-last';

function remember() {
    const { artist, name } = document.getElementById('network')?.dataset ?? {};
    const back = document.getElementById('net-back');
    try {
        if (artist) localStorage.setItem(LAST, JSON.stringify({ artist, name }));
        const last = back && JSON.parse(localStorage.getItem(LAST));
        // Not who is there already, nor someone whom a load has taken out of the network
        if (!last || last.artist === back.dataset.not) return;
        const there = [...document.querySelectorAll('#connections-artists option')].find(option => option.dataset.artist === last.artist);
        if (!there) return;
        const address = new URL(back.href);
        address.searchParams.set('artist', last.artist);
        back.href = address;
        back.textContent = `Back to ${there.value}`;
        back.hidden = false;
    } catch {
        // A browser that keeps nothing has no way back, and the rest works
    }
}

remember();
document.addEventListener('htmx:historyRestore', remember);

document.addEventListener('keydown', event => {
    // A link that is a switch: the space bar works as on any other switch
    if (event.key !== ' ' || !event.target.matches('a[role="switch"]')) return;
    event.preventDefault();
    event.target.click();
});

document.addEventListener('htmx:beforeRequest', event => {
    const chosen = event.target.closest?.('#network a');
    // A switch keeps the focus, as it has an id. Who was chosen is now in the middle, and is read out
    if (chosen) next = chosen.id || 'network-who';
});

document.addEventListener('htmx:afterSettle', () => {
    remember();
    if (next) document.getElementById(next)?.focus({ preventScroll: true });
    // On a phone who was chosen can be far down the list
    const top = document.getElementById('network')?.getBoundingClientRect().top;
    if (next === 'network-who' && top < 0) document.getElementById('network').scrollIntoView();
    next = null;
});

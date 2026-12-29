// The network around one artist. The server draws it, and htmx puts the next one in its place
let next = null;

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
    if (next) document.getElementById(next)?.focus({ preventScroll: true });
    // On a phone who was chosen can be far down the list
    const top = document.getElementById('network')?.getBoundingClientRect().top;
    if (next === 'network-who' && top < 0) document.getElementById('network').scrollIntoView();
    next = null;
});

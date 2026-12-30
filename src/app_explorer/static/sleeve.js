// Another one in Records: the record goes back into its sleeve, and the next one comes out.
// `opener.css` says how it moves and for how long. Without that movement, as on a phone or when
// less motion is asked for, this does nothing and the next record is there at once
let picture = null;  // The one whose record is in its sleeve, or on its way there
let inside = 0;  // When it is in

const ANOTHER = '#another';

function movement(of) {
    const record = getComputedStyle(of, '::before');
    return record.content === 'none' ? 0 : parseFloat(record.transitionDuration) * 1000;
}

document.addEventListener('htmx:beforeRequest', event => {
    if (!event.target.matches(ANOTHER)) return;
    // The answer is there and waits for the movement, so a second one would be for what is about to go
    if (picture?.isConnected) return event.preventDefault();
    const of = document.querySelector('#today .is-record');
    const duration = of ? movement(of) : 0;
    if (!duration) return;
    picture = of;
    inside = performance.now() + duration;
    picture.classList.add('is-in');
});

document.addEventListener('htmx:beforeSwap', event => {
    if (!picture || event.detail.target.id !== 'today' || !event.detail.shouldSwap) return;
    const left = Math.max(Math.ceil(inside - performance.now()), 0);
    // Without settling, the new button works at once: pressed before that, it would open the page anew
    event.detail.swapOverride = `outerHTML swap:${left}ms settle:0ms`;
});

document.addEventListener('htmx:afterSwap', () => {
    if (!picture || picture.isConnected) return;
    picture = null;
    const next = document.querySelector('#today .is-record');
    if (!next) return;
    // It begins in its sleeve. The browser has to have seen it there, or it does not come out
    next.classList.add('is-in', 'is-still');
    movement(next);
    next.classList.remove('is-in', 'is-still');
});

// No answer, or not one to show: it is still the record of before
document.addEventListener('htmx:afterRequest', event => {
    if (!picture || event.detail.successful || !event.detail.elt.matches(ANOTHER)) return;
    picture.classList.remove('is-in');
    picture = null;
});

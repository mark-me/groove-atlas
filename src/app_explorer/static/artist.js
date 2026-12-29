// Shortens a long profile, with a button for the rest
const text = () => document.getElementById('profile');
const button = () => document.getElementById('profile-more');

function show(all) {
    text().classList.toggle('is-short', !all);
    button().setAttribute('aria-expanded', all);
    button().textContent = all ? 'Less' : 'More';
}

function measure() {
    if (!text() || button().getAttribute('aria-expanded') === 'true') return;
    show(false);
    button().hidden = text().scrollHeight <= text().clientHeight + 1;
}

// On the document, as going back to other work puts the whole page in anew
document.addEventListener('click', event => {
    if (event.target.id === 'profile-more') show(button().getAttribute('aria-expanded') !== 'true');
});
document.addEventListener('focusin', event => {
    // A link in the part that is not in view, reached with the keyboard
    if (event.target.closest('#profile') && !button().hidden) show(true);
});
// When the window changes, and when the styles are there again after going back
const size = new ResizeObserver(measure);

function watch() {
    size.disconnect();
    if (text()) size.observe(text());
}

document.addEventListener('htmx:historyRestore', watch);
watch();

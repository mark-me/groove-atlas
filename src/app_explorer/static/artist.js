// Shortens a long profile, with a button for the rest

const text = document.getElementById('profile');
const button = document.getElementById('profile-more');

function show(all) {
    text.classList.toggle('is-short', !all);
    button.setAttribute('aria-expanded', all);
    button.textContent = all ? 'Less' : 'More';
}

function measure() {
    if (button.getAttribute('aria-expanded') === 'true') return;
    show(false);
    button.hidden = text.scrollHeight <= text.clientHeight + 1;
}

if (text) {
    button.addEventListener('click', () => show(button.getAttribute('aria-expanded') !== 'true'));
    // A link in the part that is not in view, reached with the keyboard
    text.addEventListener('focusin', () => { if (!button.hidden) show(true); });
    window.addEventListener('resize', measure);
    measure();
}

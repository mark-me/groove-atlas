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

// The work at a glance: a line below the picture says what you point at. With the keyboard the
// picture is one stop, and the arrows go through the releases in time
const works = [...document.querySelectorAll('.works-plot a')];
const about = document.getElementById('works-about');
let byFinger = false;

function choose(work) {
    works.forEach(other => {
        other.classList.toggle('is-chosen', other === work);
        other.tabIndex = other === work ? 0 : -1;
    });
    about.textContent = work.getAttribute('aria-label');
}

works.forEach((work, place) => {
    work.tabIndex = place ? -1 : 0;
    // The line below says it already
    work.removeAttribute('title');
    work.addEventListener('pointerdown', event => { byFinger = event.pointerType === 'touch'; });
    work.addEventListener('pointerenter', event => { if (event.pointerType !== 'touch') choose(work); });
    work.addEventListener('focus', () => { if (!byFinger) choose(work); });
    work.addEventListener('click', event => {
        // A finger cannot point first: one tap says what it is, the next opens it
        if (byFinger && !work.classList.contains('is-chosen')) {
            event.preventDefault();
            choose(work);
            about.textContent += ' · tap again to open';
        }
        byFinger = false;
    });
    work.addEventListener('keydown', event => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
        const next = step && works[place + step];
        if (next) {
            event.preventDefault();
            next.focus();
        }
    });
});

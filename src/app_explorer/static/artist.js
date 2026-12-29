import { oneStop } from './one_stop.js';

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
    works.forEach(other => other.classList.toggle('is-chosen', other === work));
    about.textContent = work.getAttribute('aria-label');
}

oneStop(works, work => { if (!byFinger) choose(work); });
works.forEach(work => {
    // The line below says it already
    work.removeAttribute('title');
    work.addEventListener('pointerdown', event => { byFinger = event.pointerType === 'touch'; });
    work.addEventListener('click', event => {
        // A finger cannot point first: one tap says what it is, the next opens it
        if (byFinger && !work.classList.contains('is-chosen')) {
            event.preventDefault();
            choose(work);
            about.textContent += ' · tap again to open';
        }
        byFinger = false;
    });
});

// The tabs. The part after the # says which one is open, so it can be shared and the back button works.
// It can also be that of something in a tab, which then opens
const nav = document.getElementById('artist-tabs');

function openTab(scroll) {
    const tabs = [...document.querySelectorAll('.artist-tab')];
    const target = document.getElementById(location.hash.slice(1));
    const open = target?.closest('.artist-tab');
    // Something above the tabs leaves them as they are
    if (target && !open && tabs.some(tab => tab.hidden)) return;
    const chosen = open ?? tabs[0];
    const wasHidden = chosen.hidden;
    tabs.forEach(tab => { tab.hidden = tab !== chosen; });
    nav.querySelectorAll('a').forEach(link => {
        if (link.hash === `#${chosen.id}`) link.setAttribute('aria-current', 'true');
        else link.removeAttribute('aria-current');
    });
    // The browser could not go to what was hidden, or went there before the other tab was
    if (open && scroll(wasHidden)) target.scrollIntoView();
}

if (nav) {
    nav.hidden = false;
    nav.addEventListener('click', event => {
        const link = event.target.closest('a');
        if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
        // Without moving the page, as the tabs are in view already
        event.preventDefault();
        if (link.hash !== location.hash) history.pushState(null, '', link.hash);
        openTab(() => false);
    });
    window.addEventListener('hashchange', () => openTab(wasHidden => wasHidden && !location.hash.match(/^#(miss|others)$/)));
    // Going back to this page, the browser knows where you were
    const isBack = performance.getEntriesByType('navigation')[0]?.type === 'back_forward';
    openTab(() => !isBack);
}

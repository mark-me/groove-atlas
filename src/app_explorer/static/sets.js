// The sets: the window to choose a track in, dragging a track to another place, and the list at the turntable
const panel = document.getElementById('set-window');
let isOpening = false;

if (panel?.showModal) {
    document.addEventListener('click', event => {
        const button = event.target.closest('[data-set-window]');
        if (!button) return;
        // What is in it from the time before would show when the new one cannot be had
        if (!panel.open) panel.replaceChildren();
        isOpening = true;
        htmx.ajax('GET', button.dataset.setWindow, { target: panel, swap: 'innerHTML' }).then(() => {
            isOpening = false;
            if (!panel.open) panel.showModal();
            (panel.querySelector('[name=place]:checked') ?? panel.querySelector('[name=place]') ?? panel.querySelector('[data-close]'))?.focus();
        });
    });
    panel.addEventListener('click', event => {
        if (event.target === panel || event.target.closest('[data-close]')) panel.close();
    });
    // What was chosen is in the set: on the page of the set itself it shows there
    panel.addEventListener('htmx:afterSwap', () => {
        // With a problem the button that was pressed is a new one: on to what solves it
        if (panel.querySelector('.set-problem')) (panel.querySelector('[name=allow]') ?? panel.querySelector('[name=place]:checked') ?? panel.querySelector('[name=place]'))?.focus();
        if (!panel.querySelector('[data-added]')) return;
        if (document.getElementById('set')) panel.close();
        else panel.querySelector('[data-close]').focus();
    });
}

// A problem is said where the change was made. The set is as it was
document.body.addEventListener('htmx:responseError', event => {
    const place = panel?.open || isOpening ? panel : document.getElementById('set') ?? document.querySelector('[data-sets]');
    if (!place) return;
    let text = place.querySelector('.set-problem');
    if (!text) place.prepend(text = Object.assign(document.createElement('p'), { className: 'set-problem' }));
    text.setAttribute('role', 'alert');
    text.textContent = event.detail.xhr.responseText.startsWith('<') ? 'That did not work. Load the page again.' : event.detail.xhr.responseText;
    text.hidden = false;
    // The window has nothing else then, and has to close with a finger too
    if (place === panel && !panel.querySelector('[data-close]')) {
        panel.append(Object.assign(document.createElement('button'), { type: 'button', className: 'pill', textContent: 'Close' }));
        panel.lastElementChild.dataset.close = '';
    }
});

// The button that was pressed is a new one after a change: that gets the focus, or the other one at an end of the list.
// After Take out it is the track that came in its place, and the search when there is none
let pressed = null, place = 0;
document.body.addEventListener('htmx:beforeRequest', event => {
    pressed = event.detail.elt.dataset?.focus ?? null;
    place = Number(event.detail.elt.closest?.('.set-track')?.dataset.place ?? 0);
});
document.body.addEventListener('htmx:afterSettle', () => {
    if (!pressed) return;
    const button = document.querySelector(`[data-focus="${pressed}"]`) ?? [...document.querySelectorAll('[data-focus^=out-]')].slice(0, place + 1).pop();
    (button?.disabled ? button.parentElement.querySelector('button:not(:disabled)') : button ?? document.querySelector('.set-search input'))?.focus();
    pressed = null;
});

// With the mouse, a finger or a pen by the dots in front. With the keyboard there are Earlier and Later
document.addEventListener('pointerdown', event => {
    const grip = event.target.closest('.set-grip');
    if (!grip || event.button) return;
    event.preventDefault();
    const row = grip.closest('.set-track'), set = row.closest('#set');
    const others = [...set.querySelectorAll('.set-track')].filter(one => one !== row);
    const start = event.clientY + scrollY;
    let to = Number(row.dataset.place), edge = 0, last = event.clientY;
    row.classList.add('is-dragged');
    grip.setPointerCapture(event.pointerId);

    function show() {
        const moved = last + scrollY - start;
        row.style.transform = `translateY(${moved}px)`;
        to = others.filter(one => { const box = one.getBoundingClientRect(); return box.top + box.height / 2 < last; }).length;
        others.forEach((one, place) => {
            one.classList.toggle('is-after', place === to);
            one.classList.toggle('is-before', to === others.length && place === to - 1);
        });
    }
    // At the top and the bottom of the window the page goes along
    const timer = setInterval(() => { if (edge) { scrollBy(0, edge); show(); } }, 16);
    const follow = moved => {
        last = moved.clientY;
        edge = last < 90 ? -8 : last > innerHeight - 60 ? 8 : 0;
        show();
    };
    const stop = ended => {
        clearInterval(timer);
        grip.removeEventListener('pointermove', follow);
        for (const name of ['pointerup', 'pointercancel']) grip.removeEventListener(name, stop);
        row.classList.remove('is-dragged');
        row.style.transform = '';
        others.forEach(one => one.classList.remove('is-after', 'is-before'));
        if (ended.type === 'pointercancel' || to === Number(row.dataset.place)) return;
        htmx.ajax('POST', set.dataset.move, {
            target: '#set', swap: 'outerHTML', select: '#set', values: { key: row.dataset.key, to }, headers: { 'X-Groove-Atlas': '1' },
        });
    };
    grip.addEventListener('pointermove', follow);
    for (const name of ['pointerup', 'pointercancel']) grip.addEventListener(name, stop);
});

const stage = document.querySelector('.set-stage');
if (stage) {
    const print = stage.querySelector('[data-print]'), copy = stage.querySelector('[data-copy]');
    print.hidden = false;
    print.addEventListener('click', () => window.print());
    // A browser only lets a page with https copy
    if (navigator.clipboard) {
        copy.hidden = false;
        copy.addEventListener('click', async () => {
            const lines = [...stage.querySelectorAll('ol label')].map(one => [...one.querySelectorAll('time, b, span > span')].map(part => part.textContent.trim()).filter(Boolean).join(' · '));
            await navigator.clipboard.writeText([stage.querySelector('h1').textContent, ...lines].join('\n'));
            copy.textContent = 'Copied';
        });
    }
    // The screen stays on next to the turntable, where the browser can do that
    const stayOn = () => { if (!document.hidden) navigator.wakeLock?.request('screen').catch(() => {}); };
    document.addEventListener('visibilitychange', stayOn);
    stayOn();
}

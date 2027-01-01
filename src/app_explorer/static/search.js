// The search over every page: the button in the bar, or the key /. Without this the button leads to the search on Home
const panel = document.getElementById('search');
const field = panel?.querySelector('input');
const found = document.getElementById('search-found');
// Enter was pressed before the answer to what was typed was there
let isWaiting = false;

const first = () => found.querySelector('[data-found]');
const isThere = () => (found.firstElementChild?.dataset.text ?? '') === field.value.trim();

function open() {
    if (panel.open) return;
    panel.showModal();
    field.select();
}

// What can be typed in gets the key itself
const isField = target => target.matches?.('input, textarea, select, [contenteditable]');

if (panel?.showModal) {
    // The explorer has no bar, only the key
    document.querySelector('.search-open')?.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        open();
    });
    document.addEventListener('keydown', event => {
        if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey || isField(event.target)) return;
        event.preventDefault();
        open();
    });
    // Escape closes the search only, and not a galaxy or a card below it as well. The browser gives the focus back
    addEventListener('keydown', event => {
        if (event.key !== 'Escape' || !panel.open) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        panel.close();
    }, true);
    panel.querySelector('.btn-close').addEventListener('click', () => panel.close());
    // Beside it
    panel.addEventListener('click', event => { if (event.target === panel) panel.close(); });
    panel.querySelector('form').addEventListener('submit', event => {
        event.preventDefault();
        if (isThere()) first()?.click();
        else isWaiting = true;
    });
    field.addEventListener('input', () => { isWaiting = false; });
    panel.addEventListener('keydown', event => {
        const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
        if (!step) return;
        const all = [field, ...found.querySelectorAll('[data-found]')];
        // From a heading it goes to what is next to it
        const at = all.indexOf(document.activeElement);
        const next = at >= 0 ? at + step : 1;
        event.preventDefault();
        all[Math.min(Math.max(next, 0), all.length - 1)].focus();
    });
    found.addEventListener('htmx:afterSwap', () => {
        document.getElementById('search-said').textContent = found.firstElementChild?.dataset.said ?? '';
        panel.scrollTop = 0;
        if (isWaiting && isThere()) first()?.click();
        isWaiting = false;
    });
    // Back from the page that was chosen, the browser can show this one as it was
    addEventListener('pagehide', () => panel.close());
}

// The ? at a part of a page: a panel with what the user guide says about that part. The text comes from
// the guide that is in the app. The ? stays a link to it, for when there is none or it cannot be fetched
const pages = new Map();
// The ? whose text is there, or on its way
let asked = null;

const get = id => document.getElementById(id);
const isOpen = () => get('help-panel')?.matches(':popover-open');

function fetchPage(address) {
    if (!pages.has(address)) {
        // Run from source the app leads to the guide on the web, and without a login to the page for that
        const page = fetch(address, { redirect: 'error' }).then(async answer => {
            if (!answer.ok) throw new Error(`The guide answers ${answer.status}`);
            return new DOMParser().parseFromString(await answer.text(), 'text/html');
        });
        page.catch(() => pages.delete(address));
        pages.set(address, page);
    }
    return pages.get(address);
}

// Of a heading the text up to the next one, and of a point in a list that point
function textOf(place) {
    if (!/^H[1-6]$/.test(place.tagName)) return [...place.closest('li, p').childNodes];
    const parts = [];
    for (let next = place.nextElementSibling; next && !/^H[1-6]$/.test(next.tagName); next = next.nextElementSibling) parts.push(next);
    return parts;
}

function fill(link, page) {
    const address = new URL(link.href);
    const place = page.getElementById(address.hash.slice(1));
    if (!place) throw new Error(`The guide has no ${address.hash}`);
    const text = document.createElement('div');
    text.append(...textOf(place).map(part => document.importNode(part, true)));
    // The pictures show the page that is behind the panel
    text.querySelectorAll('img').forEach(picture => (picture.closest('p') ?? picture).remove());
    text.querySelectorAll('[id]').forEach(part => part.removeAttribute('id'));
    text.querySelectorAll('a').forEach(to => {
        // In the guide they are relative to its page
        to.href = new URL(to.getAttribute('href'), address).href;
        to.target = link.target;
    });
    get('help-title').textContent = link.dataset.help;
    get('help-text').replaceChildren(...text.childNodes);
    get('help-more').href = link.href;
}

async function show(link) {
    asked = link;
    try {
        const page = await fetchPage(new URL(link.href).pathname);
        // Another one was chosen in the meantime
        if (asked !== link) return;
        fill(link, page);
    } catch {
        if (asked === link && !window.open(link.href, link.target)) location.assign(link.href);
        return;
    }
    const panel = get('help-panel');
    if (!isOpen()) panel.showPopover();
    panel.scrollTop = 0;
    panel.focus();
}

document.addEventListener('click', event => {
    const link = event.target.closest('[data-help]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !get('help-panel').showPopover) return;
    event.preventDefault();
    show(link);
});

// Escape closes the panel only, and not a galaxy or a card below it as well
window.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !isOpen()) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    get('help-panel').hidePopover();
}, true);

// Back to the ?, unless something else was chosen. This does not bubble, so it is caught on the way down
document.addEventListener('toggle', event => {
    if (event.target.id !== 'help-panel' || event.newState !== 'closed') return;
    const now = document.activeElement;
    if (!now || now === document.body || event.target.contains(now)) asked?.focus({ preventScroll: true });
}, true);

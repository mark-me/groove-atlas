// "Not for me": hides an album, and shows the part of the page with `data-missed` anew without it, with
// the other parts that this names.
// And "Look for it" and "Found it", which put an album on the shopping list and take it off
const html = document.documentElement;
const notice = document.createElement('div');
notice.className = 'notice';
notice.hidden = true;
notice.innerHTML = '<p role="status"></p><button type="button" class="pill" data-undo>Undo</button><button type="button" class="btn-close" aria-label="Close"></button>';
document.body.append(notice);
const [line, undo, close] = notice.children;
// Without this script the buttons would do nothing, so only now they are shown
html.classList.add('can-hide');

const region = () => document.querySelector('[data-missed]');
// Discover opens with one album, which stays when another one is hidden
const worth = () => document.querySelector('[data-worth]')?.dataset.worth;
const keyOf = address => address.split('/').slice(-2).join('-');
// Where the last one was hidden, for Undo
let from = {};

function say(text, address = '', action = 'bring_back') {
    // Going back can put in the page as it was before
    document.querySelectorAll('.notice').forEach(other => { if (other !== notice) other.remove(); });
    if (!notice.isConnected) document.body.append(notice);
    notice.hidden = false;
    line.textContent = text;
    undo.hidden = !address;
    undo.dataset.undo = address;
    undo.dataset.action = action;
}

async function refresh(first) {
    const open = [...region().querySelectorAll('details[id][open]')].map(part => part.id);
    const target = `#${region().id}`;
    const address = new URL(location.href);
    if (first) address.searchParams.set('worth', first);
    // Only then the new part is as it should be
    const settled = new Promise(done => {
        document.addEventListener('htmx:afterSettle', done, { once: true });
        setTimeout(done, 5000);
    });
    await htmx.ajax('GET', address.pathname + address.search, { target, select: target, selectOOB: region().dataset.missed || undefined, swap: 'outerHTML' });
    await settled;
    open.forEach(id => document.getElementById(id)?.setAttribute('open', ''));
}

// Whether it worked. If not, the page says why
async function send(address, action) {
    let problem = 'The app cannot be reached, so nothing has changed.';
    try {
        const answer = await fetch(`${address}/${action}`, { method: 'POST', headers: { 'X-Groove-Atlas': '1' } });
        if (answer.ok) return true;
        problem = (await answer.json()).problem;
    } catch { /* What it says already fits */ }
    say(problem);
    return false;
}

async function change(address, action, first = worth()) {
    const done = await send(address, action);
    if (done) await refresh(first);
    return done;
}

// The page with the list shows it anew. Elsewhere only the buttons of the album change, as it can be there twice
async function list(address, title, isOn, isWanted = false) {
    if (!await send(address, isOn ? 'look_for' : 'found')) return;
    const inShop = region()?.hasAttribute('data-shop');
    if (inShop) await refresh();
    document.querySelectorAll(`[data-look-for="${address}"]`).forEach(button => {
        button.classList.toggle('is-on-list', isOn);
        button.firstElementChild.textContent = isOn ? 'On your list' : 'Look for it';
    });
    document.dispatchEvent(new CustomEvent('shop:changed'));
    undo.dataset.title = title;
    say(isOn ? `${title} is on your list.` : isWanted ? `${title} is off your own list. It is still on your wantlist at Discogs.` : `${title} is off your list.`,
        address, isOn ? 'found' : 'look_for');
    // The button that had the focus can be gone
    if (inShop) undo.focus({ preventScroll: true });
}

document.addEventListener('click', async event => {
    const button = event.target.closest('[data-hide], [data-bring-back], [data-look-for], [data-found], [data-undo], .notice .btn-close');
    if (!button || button.getAttribute('aria-disabled')) return;
    if (button === close) {
        notice.hidden = true;
        return;
    }
    // A second click while the first is on its way would come out on another album
    button.setAttribute('aria-disabled', 'true');
    const { lookFor, found, title, action } = button.dataset;
    if (lookFor) {
        await list(lookFor, title, !button.classList.contains('is-on-list'));
    } else if (found) {
        await list(found, title, false, 'wanted' in button.dataset);
    } else if (button === undo && action !== 'bring_back') {
        await list(button.dataset.undo, title, action === 'look_for');
    } else if (button.dataset.hide) {
        const address = button.dataset.hide;
        const now = { part: button.closest('#today, #radar, #covers, #nearly, #second, #spots, #missing')?.id, isFirst: worth() === keyOf(address) };
        if (await change(address, 'hide')) {
            from = now;
            say(`${title} is hidden.`, address);
            // The button that had the focus is gone
            undo.focus({ preventScroll: true });
        }
    } else {
        const address = button.dataset.undo || button.dataset.bringBack;
        const isUndo = button === undo;
        const first = isUndo && from.isFirst ? keyOf(address) : worth();
        if (await change(address, 'bring_back', first)) {
            say('It is back.');
            if (isUndo && from.part === 'radar') document.dispatchEvent(new CustomEvent('missed:back', { detail: address }));
            const part = isUndo && from.part ? `#${from.part} ` : '';
            const again = isUndo ? `[data-hide="${address}"]` : '[data-bring-back]';
            const places = [...document.querySelectorAll(part + again), ...document.querySelectorAll(again)];
            (places.find(place => place.offsetParent) ?? close).focus({ preventScroll: isUndo });
        }
    }
    button.removeAttribute('aria-disabled');
});

// "Not for me": hides an album, and shows the part of the page with `data-missed` anew without it, with
// the other parts that this names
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

function say(text, address = '') {
    // Going back can put in the page as it was before
    document.querySelectorAll('.notice').forEach(other => { if (other !== notice) other.remove(); });
    if (!notice.isConnected) document.body.append(notice);
    notice.hidden = false;
    line.textContent = text;
    undo.hidden = !address;
    undo.dataset.undo = address;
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
async function change(address, action, first = worth()) {
    let problem = 'The app cannot be reached, so nothing has changed.';
    try {
        const answer = await fetch(`${address}/${action}`, { method: 'POST', headers: { 'X-Groove-Atlas': '1' } });
        if (answer.ok) {
            await refresh(first);
            return true;
        }
        problem = (await answer.json()).problem;
    } catch { /* What it says already fits */ }
    say(problem);
    return false;
}

document.addEventListener('click', async event => {
    const button = event.target.closest('[data-hide], [data-bring-back], [data-undo], .notice .btn-close');
    if (!button || button.getAttribute('aria-disabled')) return;
    if (button === close) {
        notice.hidden = true;
        return;
    }
    // A second click while the first is on its way would come out on another album
    button.setAttribute('aria-disabled', 'true');
    if (button.dataset.hide) {
        const address = button.dataset.hide;
        const title = button.dataset.title;
        const now = { part: button.closest('#today, #radar, #covers, #nearly, #missing')?.id, isFirst: worth() === keyOf(address) };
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

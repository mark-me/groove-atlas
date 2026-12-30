// "Not for me": hides an album, and shows the part of the page with `data-missed` anew without it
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

function say(text, address = '') {
    notice.hidden = false;
    line.textContent = text;
    undo.hidden = !address;
    undo.dataset.undo = address;
}

async function refresh() {
    const open = [...region().querySelectorAll('details[id][open]')].map(part => part.id);
    const target = `#${region().id}`;
    await htmx.ajax('GET', location.href, { target, select: target, swap: 'outerHTML' });
    open.forEach(id => document.getElementById(id)?.setAttribute('open', ''));
}

// Whether it worked. If not, the page says why
async function change(address, action) {
    let problem = 'The app cannot be reached, so nothing has changed.';
    try {
        const answer = await fetch(`${address}/${action}`, { method: 'POST', headers: { 'X-Groove-Atlas': '1' } });
        if (answer.ok) {
            await refresh();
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
        if (await change(button.dataset.hide, 'hide')) {
            say(`${button.dataset.title} is hidden.`, button.dataset.hide);
            // The button that had the focus is gone
            undo.focus({ preventScroll: true });
        }
    } else {
        const address = button.dataset.undo || button.dataset.bringBack;
        if (await change(address, 'bring_back')) {
            say('It is back.');
            const next = button === undo ? `[data-hide="${address}"]` : '[data-bring-back]';
            (document.querySelector(next) ?? close).focus({ preventScroll: button === undo });
        }
    }
    button.removeAttribute('aria-disabled');
});

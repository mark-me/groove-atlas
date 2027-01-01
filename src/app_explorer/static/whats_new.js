// What is new, after an update: a window with what the changelog in the app says of the version that runs, and of those
// since the one that was seen. Closing it is kept for all devices. On About it opens when it is asked for
import { copyOf, fetchPage } from './guide.js';

const panel = document.getElementById('whats-new');
const text = document.getElementById('whats-new-text');
const { version, since, page, seen } = panel.dataset;
const TARGET = 'groove-atlas-help';
const LOAD = 'Load your collection again';
let isNew = 'isNew' in panel.dataset;
let isFilled = false;

const numbers = of => of.split('.').map(Number);
const order = (one, other) => numbers(one).map((part, place) => part - numbers(other)[place]).find(Boolean) ?? 0;
const element = (tag, words, ...inside) => {
    const made = document.createElement(tag);
    made.append(words, ...inside);
    return made;
};

// The releases in the changelog, the newest first, each divided into what the window has a place for
function releasesOf(changelog, address) {
    const found = [];
    for (const head of changelog.querySelectorAll('h2')) {
        const name = head.textContent.match(/v(\d+\.\d+\.\d+)/)?.[1];
        if (!name) continue;
        const release = { version: name, load: [], about: [], parts: [] };
        let part = null;
        for (let next = head.nextElementSibling; next && next.tagName !== 'H2'; next = next.nextElementSibling) {
            if (next.tagName === 'H3') release.parts.push(part = { name: next.firstChild.textContent.trim(), text: [] });
            else if (part) part.text.push(next);
            else if (next.matches('.admonition') && next.querySelector('.admonition-title')?.textContent === LOAD) release.load = [...next.children].slice(1);
            // The line that says it is a release, and the date
            else if (!/^\s*(Release$|🗓)/u.test(next.textContent.trim())) release.about.push(next);
        }
        found.push(release);
    }
    const copy = parts => [...copyOf(parts, address, TARGET).childNodes];
    return found.map(one => ({ ...one, load: copy(one.load), about: copy(one.about), parts: one.parts.map(part => ({ ...part, text: copy(part.text) })) }));
}

const isNote = part => part.name.includes('Update notes');
const isMain = part => /Added|Changed/.test(part.name);

// What was added and changed, or the rest when a release has neither
function partsOf(release) {
    const main = release.parts.filter(isMain);
    return main.length ? main : release.parts.filter(part => !isNote(part));
}

const shown = (parts, level) => parts.flatMap(part => [element(level, part.name), ...part.text]);

function notesOf(release, title) {
    return release.parts.filter(isNote).flatMap(part => [element('h3', title), ...part.text]);
}

function loadBlock(releases) {
    const block = element('section', '');
    block.className = 'whats-new-load';
    block.append(element('h3', LOAD));
    // One load is enough for all, so they are together
    if (releases.length > 1) block.append(element('p', 'One load is enough for all of these.'));
    for (const one of releases) {
        if (releases.length > 1) block.append(element('h4', `v${one.version}`));
        block.append(...one.load);
    }
    const go = Object.assign(element('a', 'Go to the load'), { href: panel.dataset.load, className: 'pill' });
    go.addEventListener('click', markSeen);
    block.append(element('p', go));
    return block;
}

function fill(changelog) {
    const all = releasesOf(changelog, new URL(page, location.href));
    const now = all.find(one => one.version === version);
    if (!now) throw new Error(`The changelog has no ${version}`);
    const between = since ? all.filter(one => order(one.version, since) > 0 && order(one.version, version) < 0) : [];
    const loads = [now, ...between].filter(one => one.load.length);
    const parts = [];
    if (loads.length) parts.push(loadBlock(loads));
    parts.push(...notesOf(now, 'Update notes'), ...between.flatMap(one => notesOf(one, `Update notes of v${one.version}`)));
    parts.push(...now.about, ...shown(partsOf(now), 'h3'));
    if (between.length) {
        parts.push(element('h3', `Also new since v${since}`));
        for (const one of between) parts.push(element('details', element('summary', `v${one.version}`), ...one.about, ...shown(partsOf(one), 'h4')));
    }
    text.replaceChildren(...parts);
    isFilled = true;
}

async function open() {
    if (!isFilled) fill(await fetchPage(page));
    // Something else came up in the meantime, such as the search. The next page shows it
    if (document.querySelector('dialog[open]')) return;
    panel.showModal();
    panel.scrollTop = 0;
    document.getElementById('whats-new-title').focus();
}

// Also when the page is left for the load right after
function markSeen() {
    if (!isNew) return;
    isNew = false;
    fetch(seen, { method: 'POST', headers: { 'X-Groove-Atlas': '1' }, body: new URLSearchParams({ version }), keepalive: true }).catch(() => { isNew = true; });
}

if (panel.showModal) {
    panel.addEventListener('close', markSeen);
    panel.querySelectorAll('[data-close]').forEach(button => button.addEventListener('click', () => panel.close()));
    // Escape closes the window only, and not a galaxy below it as well. And the key / opens no search over it
    addEventListener('keydown', event => {
        if (!panel.open || !['Escape', '/'].includes(event.key)) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        if (event.key === 'Escape') panel.close();
    }, true);
    document.querySelector('[data-whats-new]')?.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const link = event.currentTarget;
        open().catch(() => { if (!window.open(link.href, link.target)) location.assign(link.href); });
    });
    // Without the changelog, as when the app runs from source, there is nothing to show
    if (isNew) open().catch(() => {});
}

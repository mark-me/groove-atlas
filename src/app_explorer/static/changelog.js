// Reads the changelog in the guide of the app, for the window with what is new and for what a new load brings
import { copyOf } from './guide.js';

const TARGET = 'groove-atlas-help';
export const LOAD = 'Load your collection again';

const numbers = of => of.split('.').map(Number);
// Below zero when the one version came before the other
export const order = (one, other) => numbers(one).map((part, place) => part - numbers(other)[place]).find(Boolean) ?? 0;

export function element(tag, words, ...inside) {
    const made = document.createElement(tag);
    made.append(words, ...inside);
    return made;
}

// The releases in the changelog, the newest first, each divided into what the window has a place for
export function releasesOf(changelog, address) {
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

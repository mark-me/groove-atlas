// Takes text out of the guide that is in the app, for what shows a part of it on a page: the panel of a ? and what is new
const pages = new Map();

export function fetchPage(address) {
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

// A copy of parts of the page at an address, to put on this one. Its links open in the tab of the guide
export function copyOf(parts, address, target) {
    const text = document.createElement('div');
    text.append(...parts.map(part => document.importNode(part, true)));
    text.querySelectorAll('[id]').forEach(part => part.removeAttribute('id'));
    text.querySelectorAll('a').forEach(to => {
        // In the guide they are relative to its page
        to.href = new URL(to.getAttribute('href'), address).href;
        to.target = target;
    });
    return text;
}

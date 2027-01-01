// What a new load brings, on the tab for loading: the releases since the last load that need one, in the words of the
// changelog. It is there until a load is done, however often the window with what is new was closed
import { element, order, releasesOf } from './changelog.js';
import { fetchPage } from './guide.js';

const place = document.getElementById('load-brings');
const { version, since, page } = place.dataset;

async function fill() {
    const releases = releasesOf(await fetchPage(page), new URL(page, location.href))
        .filter(one => one.load.length && order(one.version, since) > 0 && order(one.version, version) <= 0);
    if (!releases.length) return;
    place.append(element('h3', 'A new load brings more'));
    for (const one of releases) place.append(element('h4', `v${one.version}`), ...one.load);
    if (releases.length > 1) place.append(element('p', 'One load is enough for all of these.'));
    place.hidden = false;
}

// Without the changelog, as when the app runs from source, there is nothing to say
fill().catch(() => {});

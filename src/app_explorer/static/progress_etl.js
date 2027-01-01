// Starts a load and shows how far it is, in `load_card.html`
import { drawLoad } from './load_picture.js';

const ASK_EVERY = 2000;  // Milliseconds
const INTERRUPTED = 150000;  // The worker looks every minute for a load that was cut off
const QUIET = 60000;  // Without a change for this long, the load may have stopped, or have another id
const STEPS = ['value', 'records', 'releases', 'pictures', 'albums', 'connections', 'wikidata'];

const byId = id => document.getElementById(id);
const wikidataStep = document.querySelector('[data-step="wikidata"]');
const count = number => number.toLocaleString('en');
const plural = (number, word) => `${count(number)} ${word}${number === 1 ? '' : 's'}`;

// `failure` says how the last load ended, when that was with an error
export function showLoads(failure) {
    for (const button of document.querySelectorAll('[data-start-load]')) {
        button.addEventListener('click', () => {
            button.disabled = true;
            // The app refuses a POST without this header: a page elsewhere cannot send it
            ask('/discogs_etl', { method: 'POST', headers: { 'X-Groove-Atlas': '1' } })
                .then(({ task_id: id, problem }) => problem ? sayAtStart(problem) : follow(id))
                .catch(() => sayAtStart('The app does not answer. Try again in a moment.'))
                .finally(() => { button.disabled = false; });
        });
    }
    if (failure) showFailure(failure);
    // A load that runs already, for instance after opening the page again
    ask('/task_etl_id').catch(() => ({})).then(({ task_id: id }) => {
        for (const button of document.querySelectorAll('[data-start-load]')) button.disabled = false;
        // Only now, as a load that runs is not finished either
        if (id) follow(id);
        else byId('load-unfinished')?.classList.remove('d-none');
    });
}

// Next to the button, which is above the card, or in it after a load that stopped
function sayAtStart(text) {
    for (const id of ['start-problem', 'load-time']) byId(id).textContent = text;
}

async function ask(address, options) {
    const response = await fetch(address, options);
    // Not logged in any more: the page itself leads to the login
    if (response.status === 401) location.reload();
    if (!response.ok) throw new Error(`${address} gives ${response.status}`);
    return response.json();
}

const pause = () => new Promise(resolve => setTimeout(resolve, ASK_EVERY));
let following = null;

async function follow(id) {
    if (following === id) return;
    following = id;
    let last = '';
    let changed = Date.now();
    showProgress({ step: 'start' });
    while (following === id) {
        try {
            const load = await ask(`/check_task/${id}`);
            if (following !== id) return;
            if (load.interrupted) {
                byId('load-time').textContent = 'The load was interrupted. It goes on by itself in a moment.';
                byId('load-now').textContent = '';
                const { task_id: running } = await ask('/task_etl_id');
                if (running && running !== id) return follow(running);
                if (Date.now() - changed > INTERRUPTED) location.reload();
                await pause();
                continue;
            }
            // Another load runs, or has done this one's work: the page finds it
            if (load.skipped) return location.reload();
            if (load.status === 'SUCCESS' || load.status === 'FAILURE') {
                following = null;
                if (load.status === 'SUCCESS') showDone(load);
                else showFailure(load.failure);
                return;
            }
            const now = JSON.stringify(load);
            if (now !== last) {
                last = now;
                changed = Date.now();
            } else if (Date.now() - changed > QUIET) {
                changed = Date.now();
                const { task_id: running } = await ask('/task_etl_id');
                // After a restart the load goes on under another id. When none runs, the page says why
                if (!running) location.reload();
                else if (running !== id) return follow(running);
            }
            // Before the worker has begun, there is nothing to tell yet
            if (load.step) showProgress(load);
        } catch {
            byId('load-time').textContent = 'The app does not answer, trying again';
        }
        await pause();
    }
}

function duration(seconds) {
    const minutes = Math.round(seconds / 60);
    if (minutes < 1) return 'less than a minute';
    if (minutes < 60) return `${minutes} min`;
    return `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

// Roughly, as it is a guess
function timeLeft(seconds) {
    const minutes = seconds / 60;
    if (minutes < 9) return 'Less than 10 minutes left';
    if (minutes < 85) return `About ${Math.ceil(minutes / 10) * 10} minutes left`;
    const halves = Math.round(minutes / 30);
    const hours = Math.floor(halves / 2);
    return halves === 2 ? 'About an hour left' : `About ${hours}${halves % 2 ? ' and a half' : ''} hours left`;
}

function timeText(load) {
    if (load.waiting) return 'Discogs does not answer. The load tries again for about a quarter of an hour.';
    if (load.step === 'start' || load.step === 'value') return 'The first load can take hours. You can close this page.';
    if (load.step === 'connections' || load.step === 'wikidata') return 'Almost done';
    const left = load.seconds_left === null ? 'Working out how long it takes' : timeLeft(load.seconds_left);
    const running = duration(load.seconds_running);
    return load.continued ? `${left}. The load went on where it had stopped, ${running} ago.` : `${left}, running for ${running}`;
}

function showProgress(load) {
    const records = load.total ? `Record ${count(load.record)} of ${count(load.total)}` : 'Getting ready';
    // The stars stay tied together while Wikidata is asked
    const connected = load.step === 'connections' || load.step === 'wikidata';
    // After the records, a part of the lists, the pictures and the albums
    const extra = { releases: 'New releases, artist', pictures: 'Pictures, person', albums: 'Albums you miss, album', wikidata: 'Asking Wikidata, question' }[load.step];
    // Before the worker has begun, there is none yet
    const { share = 0 } = load;
    show({
        title: extra && load.artists ? `${extra} ${count(load.artist)} of ${count(load.artists)}` : { connections: 'Making the connections', wikidata: 'Asking Wikidata' }[load.step] ?? records,
        // The connections tie the stars together, so all of them have to be there
        share: connected ? 1 : share,
        percentage: Math.min(Math.floor(share * 100), 99),
        time: timeText(load),
        now: load.now ? `Now: ${load.now}` : '',
        step: load.step,
        connected,
        withWikidata: load.with_wikidata,
    });
}

function showDone({ records, artists, seconds, with_wikidata: withWikidata, wikidata_missing: wikidataMissing }) {
    show({
        title: 'Your collection is ready',
        share: 1,
        percentage: 100,
        time: `${plural(records, 'record')} by ${plural(artists, 'artist')}${seconds === null ? '' : `, in ${duration(seconds)}`}${wikidataMissing ? '. Wikidata did not answer everything: the next load asks again' : ''}`,
        step: 'done',
        connected: true,
        ended: 'done',
        withWikidata,
        wikidataMissing,
    });
}

function showFailure({ record = 0, total = 0, share = 0, no_answer: noAnswer = false, with_wikidata: withWikidata, problem } = {}) {
    const why = noAnswer ? 'Discogs did not answer, also not after trying again.' : 'Something went wrong. The log of the worker says what.';
    show({
        title: problem ? 'The load did not begin' : total ? `Stopped at record ${count(record)} of ${count(total)}` : 'The load has stopped',
        share,
        percentage: Math.floor(share * 100),
        time: problem ?? `${why} What was loaded is kept, and Continue goes on from there.`,
        step: total ? 'records' : 'value',
        ended: 'stopped',
        withWikidata,
    });
}

function show({ title, share, percentage, time, now = '', step, connected = false, ended = '', withWikidata = false, wikidataMissing = false }) {
    const card = byId('load-card');
    byId('load-start').classList.add('d-none');
    // What a new load brings is on its way, or there. One that stopped has not brought it
    byId('load-brings')?.classList.toggle('d-none', ended !== 'stopped');
    card.classList.remove('d-none');
    card.classList.toggle('load-still', ended !== '');
    card.classList.toggle('load-stopped', ended === 'stopped');
    byId('load-title').textContent = title;
    byId('load-percentage').textContent = `${percentage}%`;
    byId('load-bar').setAttribute('aria-valuenow', percentage);
    byId('load-bar-fill').style.width = `${percentage}%`;
    byId('load-time').textContent = time;
    byId('load-now').textContent = now;
    byId('load-continue').classList.toggle('d-none', ended !== 'stopped');
    byId('load-open').classList.toggle('d-none', ended !== 'done');
    if (withWikidata) card.querySelector('.load-steps').append(wikidataStep);
    else wikidataStep.remove();
    const at = step === 'done' ? STEPS.length : STEPS.indexOf(step);
    for (const item of card.querySelectorAll('[data-step]')) {
        const place = STEPS.indexOf(item.dataset.step);
        const isBusy = place === at && !ended;
        item.className = wikidataMissing && item === wikidataStep ? 'missed' : place < at ? 'done' : isBusy ? 'busy' : '';
        if (isBusy) item.setAttribute('aria-current', 'step');
        else item.removeAttribute('aria-current');
    }
    drawLoad(share, connected);
}

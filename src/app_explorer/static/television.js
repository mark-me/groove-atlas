// The television in the place of the turntable: it plays the videos of the record, and goes on by itself when asked.
// Nothing is asked of YouTube before someone chooses a video
import { playerOf, silence } from './player.js';

const KEPT = 'keep-playing';
// So many that do not play, one after the other, and it stops
const FAILED = 5;
// So many of the record that plays are named in what comes next
const NAMED = 5;

const turntable = document.querySelector('.turntable');
const tv = document.querySelector('.tv');
const part = name => tv.querySelector(name);
// In the order of the page. One that is hosted elsewhere stays a link
const links = [...document.querySelectorAll('.turntable [data-video]')];
const inOrder = links.filter(link => link.hasAttribute('data-in-order'));
const albums = JSON.parse(document.getElementById('goes-on')?.textContent ?? '[]');

const asItem = link => ({ link, id: link.dataset.video, title: link.title || link.textContent });

// What plays: an item of this page, which has a `link`, or one of an album that is close, with its place in that
let playing = null;
let album = null;
let place = 0;
// The first of the albums that has not had its turn
let nextAlbum = 0;
let failed = 0;
let turned = 0;
// Counts what is chosen, so an answer that comes too late is left alone
let turn = 0;
let showLink = () => {};
const silent = silence(say);

// Which position is chosen. A page without albums that are close does not have the last one
function mode() {
    return part('[name="keep-playing"]:checked').value;
}

// What follows of the record that plays
function following() {
    if (album) return album.items.slice(place + 1);
    const row = playing.link.closest('li');
    return inOrder.filter(link => !row.contains(link) && playing.link.compareDocumentPosition(link) & Node.DOCUMENT_POSITION_FOLLOWING).map(asItem);
}

const albumsLeft = () => (mode() === 'close' ? albums.slice(nextAlbum) : []);

function show(item) {
    turn += 1;
    playing?.link?.removeAttribute('aria-current');
    playing = item;
    if (item.link) {
        album = null;
        item.link.setAttribute('aria-current', 'true');
        showLink(item.link);
    }
    const mine = turn;
    const ifMine = what => () => { if (mine === turn) what(); };
    const player = playerOf(item.id, item.title, {
        onPlaying: ifMine(() => {
            failed = 0;
            silent.plays();
        }),
        // It stays, as pressing play can be enough
        onSilent: ifMine(silent.silent),
        onEnded: ifMine(goOn),
        onFailed: ifMine(() => {
            if (mode() === 'off') return;
            failed += 1;
            if (failed >= FAILED) say(`${FAILED} videos in a row did not play here, so it stops. If you use a VPN, turning it off can help.`);
            else goOn();
        }),
    });
    const wasHidden = tv.hidden;
    // Before the player is in it, as a video does not start in what is hidden
    tv.hidden = false;
    turntable.classList.add('is-watching');
    part('.tv-screen').replaceChildren(player);
    part('.tv-now').textContent = item.title;
    part('.tv-elsewhere a').href = `https://www.youtube.com/watch?v=${encodeURIComponent(item.id)}`;
    say('');
    showRecord();
    showNext();
    prepareAlbum();
    const at = tv.getBoundingClientRect();
    // When it goes on by itself, the page stays where someone is reading
    if (wasHidden && (at.top < 0 || at.bottom > innerHeight)) tv.scrollIntoView({ block: 'start' });
}

function say(text) {
    part('.tv-said').textContent = text;
}

// Of another record: which one, with a link, and why it is there
function showRecord() {
    const from = part('.tv-from');
    from.hidden = !album;
    if (!album) return;
    const link = document.createElement('a');
    // Only the path, so it always stays in the app
    link.href = '/';
    link.pathname = album.address;
    link.textContent = album.title;
    from.replaceChildren('From ', link, ` by ${album.by}. ${album.why}`);
}

function row(text, about, cover, choose) {
    const button = document.createElement('button');
    button.type = 'button';
    if (cover) {
        const picture = document.createElement('img');
        Object.assign(picture, { src: cover, width: 48, height: 48, alt: '', loading: 'lazy' });
        button.append(picture);
    }
    const words = document.createElement('span');
    const name = document.createElement('b');
    name.textContent = text;
    words.append(name);
    about.filter(Boolean).forEach(line => {
        const small = document.createElement('small');
        small.textContent = line;
        words.append(small);
    });
    button.append(words);
    button.addEventListener('click', () => {
        failed = 0;
        choose();
    });
    const item = document.createElement('li');
    item.append(button);
    return item;
}

function rest(qty) {
    const item = document.createElement('li');
    item.className = 'tv-rest';
    item.textContent = `And ${qty} more of this record`;
    return item;
}

function showNext() {
    const next = document.querySelector('.tv-next');
    const list = next.querySelector('ol');
    const at = [...list.children].findIndex(item => item.contains(document.activeElement));
    const items = mode() === 'off' ? [] : following();
    const left = albumsLeft();
    const rows = [
        ...items.slice(0, NAMED).map((item, number) => row(item.title, [], null, () => {
            if (album) place += number + 1;
            show(item);
        })),
        ...(items.length > NAMED ? [rest(items.length - NAMED)] : []),
        ...left.map((one, number) => row(one.title, [one.by, one.why], one.cover, () => playAlbum(nextAlbum + number))),
    ];
    list.replaceChildren(...rows);
    next.hidden = !rows.length;
    const knob = part('[data-next]');
    knob.hidden = !rows.length && (album ? album.items : links).length < 2;
    // The row that had the focus is gone
    if (at >= 0) (knob.hidden ? part('[data-off]') : knob).focus({ preventScroll: true });
}

// Its videos, asked of the app once. None when it cannot be reached
function videosOf(one) {
    one.asked ??= fetch(one.videos).then(answer => (answer.ok ? answer.json() : [])).catch(() => {
        one.asked = undefined;
        return [];
    });
    return one.asked;
}

// So the first video of the next album starts without waiting
function prepareAlbum() {
    if (albumsLeft().length && following().length < 2) videosOf(albums[nextAlbum]);
}

// Plays an album that is close, or the first after it that has something to play. Whether there was one
async function playAlbum(number) {
    turn += 1;
    const mine = turn;
    for (let at = number; at < albums.length; at += 1) {
        const items = await videosOf(albums[at]);
        // Something else was chosen, or it was switched off
        if (mine !== turn) return true;
        if (items.length) {
            nextAlbum = at + 1;
            album = { ...albums[at], items };
            place = 0;
            show(items[0]);
            return true;
        }
    }
    nextAlbum = albums.length;
    showNext();
    say('There is nothing more to play.');
    return false;
}

function goOn() {
    if (mode() === 'off') return;
    const [item] = following();
    if (item) {
        place += 1;
        show(item);
    } else if (albumsLeft().length) {
        playAlbum(nextAlbum);
    } else {
        say(mode() === 'close' ? 'That was the last one that is close to this record.' : 'That was the last one of this record.');
    }
}

// The button goes on in any position, and at the end it begins again with this record
function pressNext() {
    turned += 45;
    part('[data-next] svg').style.rotate = `${turned}deg`;
    failed = 0;
    if (mode() !== 'off' && (following().length || albumsLeft().length)) {
        goOn();
    } else if (album) {
        place = (place + 1) % album.items.length;
        show(album.items[place]);
    } else {
        show(asItem(links[(links.indexOf(playing.link) + 1) % links.length]));
    }
}

function switchOff(last, otherwise) {
    turn += 1;
    part('.tv-screen').replaceChildren();
    tv.hidden = true;
    document.querySelector('.tv-next').hidden = true;
    turntable.classList.remove('is-watching');
    playing.link?.removeAttribute('aria-current');
    playing = album = null;
    nextAlbum = failed = 0;
    // The record can have been turned since
    (last.offsetParent ? last : otherwise())?.focus();
}

// Makes the links to videos play in the page. `shown` is called with the link that plays, and `otherwise` gives what
// gets the focus when that link is not in view as the television goes off. Gives what a track on the record does
// when it is chosen: whether it changed the channel
export function television(shown, otherwise) {
    if (!links.length) return () => false;
    let last = links[0];
    showLink = link => {
        last = link;
        shown(link);
    };
    try {
        const kept = localStorage.getItem(KEPT);
        // Without albums that are close, that choice is as good as this record, and stays for the next page
        const choice = part(`[name="keep-playing"][value="${kept === 'close' && !albums.length ? 'record' : kept}"]`);
        if (choice) choice.checked = true;
    } catch { /* A browser that keeps nothing begins with off */ }
    tv.querySelectorAll('[name="keep-playing"]').forEach(choice => choice.addEventListener('change', () => {
        try {
            localStorage.setItem(KEPT, choice.value);
        } catch { /* Then it counts for this page only */ }
        say('');
        showNext();
        prepareAlbum();
    }));
    links.forEach(link => link.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        failed = 0;
        show(asItem(link));
    }));
    part('[data-next]').addEventListener('click', pressNext);
    part('[data-off]').addEventListener('click', () => switchOff(last, otherwise));
    return track => {
        const link = playing && track && !(playing.link && track.contains(playing.link)) && links.find(one => track.contains(one));
        if (!link) return false;
        failed = 0;
        show(asItem(link));
        return true;
    };
}

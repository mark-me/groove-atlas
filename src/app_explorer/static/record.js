// The page of a record: one side of the turntable at a time, the television, and the first of the people on it
const sides = [...document.querySelectorAll('.turntable-side')];
const turns = document.querySelector('.turntable-turn');

function choose(side, track) {
    side.querySelectorAll('[data-track]').forEach(button => {
        const on = button.dataset.track === track;
        button.setAttribute('aria-pressed', on);
        button.closest('li').classList.toggle('is-on', on);
        if (on) side.querySelector('.turntable-arm').setAttribute('d', button.dataset.arm);
    });
    side.querySelectorAll('[data-ring]').forEach(ring => ring.classList.toggle('is-on', ring.dataset.ring === track));
}

function turn(place) {
    sides.forEach(side => { side.hidden = side.dataset.side !== place; });
    turns.querySelectorAll('[data-turn]').forEach(button => { button.hidden = button.dataset.turn === place; });
}

sides.forEach(side => side.addEventListener('click', event => {
    const part = event.target.closest('[data-track], [data-ring]');
    if (!part) return;
    // With the television on, a track is a channel
    const row = part.closest('li');
    const video = playing && row && !row.contains(playing) && videos.find(link => row.contains(link));
    if (video) play(video);
    else choose(side, part.dataset.track ?? part.dataset.ring);
}));

if (turns) {
    turns.hidden = false;
    turn('0');
    turns.addEventListener('click', event => {
        const place = event.target.closest('[data-turn]')?.dataset.turn;
        if (!place) return;
        turn(place);
        // The button that had the focus is gone
        const side = sides[place];
        (side.querySelector('[data-track]') ?? turns.querySelector('button:not([hidden])')).focus({ preventScroll: true });
    });
}

const turntable = document.querySelector('.turntable');
const tv = document.querySelector('.tv');
// In the order of the page. One that is hosted elsewhere stays a link
const videos = [...document.querySelectorAll('.record-listen, .record-videos a')].filter(idOf);
let playing = null;
let turned = 0;

function idOf(link) {
    const url = new URL(link.href);
    const id = /^(www\.|m\.)?youtube\.com$/.test(url.hostname) ? url.searchParams.get('v')
        : url.hostname === 'youtu.be' ? url.pathname.slice(1) : '';
    return /^[\w-]{11}$/.test(id) ? id : null;
}

function play(link) {
    const track = link.closest('li').querySelector('[data-track]');
    const side = link.closest('.turntable-side');
    if (side?.hidden) turn(side.dataset.side);
    if (track) choose(side, track.dataset.track);
    playing?.removeAttribute('aria-current');
    playing = link;
    link.setAttribute('aria-current', 'true');

    const player = document.createElement('iframe');
    player.src = `https://www.youtube-nocookie.com/embed/${idOf(link)}?autoplay=1`;
    player.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
    // YouTube refuses to play for a page that does not say which site it is on
    player.referrerPolicy = 'strict-origin-when-cross-origin';
    player.title = link.title || link.textContent;
    // Before the player is in it, as a video does not start in what is hidden
    tv.hidden = false;
    turntable.classList.add('is-watching');
    tv.querySelector('.tv-screen').replaceChildren(player);
    tv.querySelector('.tv-now').textContent = player.title;
    tv.querySelector('.tv-elsewhere a').href = link.href;

    const place = tv.getBoundingClientRect();
    if (place.top < 0 || place.bottom > innerHeight) tv.scrollIntoView({ block: 'start' });
}

function switchOff() {
    tv.querySelector('.tv-screen').replaceChildren();
    tv.hidden = true;
    turntable.classList.remove('is-watching');
    playing.removeAttribute('aria-current');
    // The record can have been turned since
    (playing.offsetParent ? playing : turns.querySelector('button:not([hidden])')).focus();
    playing = null;
}

if (videos.length) {
    videos.forEach(link => link.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        play(link);
    }));
    const next = tv.querySelector('[data-next]');
    next.hidden = videos.length === 1;
    next.addEventListener('click', () => {
        turned += 45;
        next.querySelector('svg').style.rotate = `${turned}deg`;
        play(videos[(videos.indexOf(playing) + 1) % videos.length]);
    });
    tv.querySelector('[data-off]').addEventListener('click', switchOff);
}

const players = document.querySelector('.players');
const all = document.querySelector('[data-all]');
if (all) {
    // How many are first is in record.css, as it differs on a phone
    players.classList.add('is-short');
    all.hidden = false;
    all.addEventListener('click', () => {
        const next = [...players.children].find(person => !person.offsetParent);
        players.classList.remove('is-short');
        all.hidden = true;
        next?.querySelector('a').focus({ preventScroll: true });
    });
}

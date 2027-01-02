// The sound of the explorer: what you hear where you are, on a screen of YouTube. How loud it is, is in crossing.js
import { Crossing } from './crossing.js';
import { NO_TRUST, PRESS_PLAY, playerOf, tell } from './player.js';
import { narrow } from './sheets.js';

const STEP = 60;
const [QUIET, LOUD] = ['explorer-quiet', 'explorer-loud'];
// The address of the window to choose the track in that a video is of
const windowFor = ({ type, id_album: id, title, seconds }) => `/set_track?${new URLSearchParams({ type, id, heard: title, ...(seconds && { seconds }) })}`;
const PROBLEMS = { late: PRESS_PLAY, fails: 'No track of this one plays here.', refuses: NO_TRUST };

function element(kind, text) {
    return Object.assign(document.createElement(kind), { textContent: text });
}

// Whom you hear, and which track of which album it is
function wordsOf({ title, album, by, who, is_new: isNew }, isQuiet) {
    const words = [isQuiet ? 'With the sound on you hear ' : 'You hear ', element('b', who)];
    if (who !== by) words.push(', on a record by ', element('b', by));
    if (isNew) words.push(', new to you');
    return [...words, element('small', `${title} · ${isNew ? '' : 'your own '}${album}`)];
}

export class Sound {
    // `flying` gives the flight that is under way
    constructor(root, flying) {
        this.root = root;
        this.screen = root.querySelector('.sound-screen');
        this.asked = 0;
        const loud = root.querySelector('input'), kept = localStorage.getItem(LOUD);
        loud.value = kept ?? 80;
        this.crossing = new Crossing({
            make: (track, hooks) => this._player(track, hooks), flying, onChange: state => this._show(state),
            loud: Number(loud.value), isQuiet: localStorage.getItem(QUIET) === '1',
        });
        loud.addEventListener('input', () => {
            this.crossing.loud = Number(loud.value);
            localStorage.setItem(LOUD, loud.value);
        });
        root.querySelector('[data-next]').addEventListener('click', () => this.crossing.next());
        root.querySelector('[data-quiet]').addEventListener('click', () => {
            localStorage.setItem(QUIET, this.crossing.isQuiet ? '0' : '1');
            this.crossing.setQuiet(!this.crossing.isQuiet);
        });
        narrow.addEventListener('change', () => this.state && this._show(this.state));
        let last = performance.now();
        setInterval(() => {
            const now = performance.now();
            this.crossing.step(now - last);
            last = now;
        }, STEP);
    }

    // The window for an album, when what you hear is of that. Null when it is of another one
    windowOf({ type, id }) {
        const track = this.state?.isQuiet || this.isSecret ? null : this.state?.track;
        return track && track.type === type && String(track.id_album) === id ? windowFor(track) : null;
    }

    // You go somewhere else
    leave() {
        this.asked += 1;
        this.hasLanded = false;
        this.crossing.leave();
    }

    goBack() {
        this.asked += 1;
        this.isSecret = false;
        this.crossing.goBack();
    }

    // Asks what there is to hear at an album. An answer for a place that you have left again does not count. Gives whether it
    // tells what who you travel along with did there
    async go({ type, id, person, isAlbum, isSecret = false }) {
        const mine = ++this.asked;
        const more = new URLSearchParams({ ...(person && { person }), ...(isAlbum && { album: 1 }) });
        let tracks = [], tells = false;
        try {
            const answer = await fetch(`/explore/sound/${type}/${id}?${more}`, { headers: { 'X-Groove-Atlas': '1' } });
            if (answer.ok) ({ tracks, tells } = await answer.json());
        } catch { /* Then there is nothing to hear */ }
        if (mine !== this.asked) return;
        // Who an unknown signal is, shows on arrival
        this.isSecret = isSecret && !this.hasLanded;
        this.crossing.give(tracks);
        return tells;
    }

    land() {
        this.hasLanded = true;
        this.isSecret = false;
        if (this.state) this._show(this.state);
    }

    _player(track, { onPlaying, onEnded, onFailed }) {
        const player = playerOf(track.id, this.isSecret ? 'What you hear' : track.title, { onPlaying, onEnded, onFailed }, { mute: 1, start: track.start, playsinline: 1 });
        // Before the player is in it, as a video does not start in what is hidden
        this.root.hidden = false;
        this.screen.append(player);
        return { volume: loud => tell(player, 'setVolume', loud), unmute: () => tell(player, 'unMute'), remove: () => player.remove() };
    }

    _show(state) {
        this.state = state;
        const { track, problem, isQuiet, hasNext } = state;
        this.root.hidden = false;
        const words = this.isSecret ? [isQuiet ? 'On your way to an unknown signal' : 'You hear the unknown signal'] : track ? wordsOf(track, isQuiet) : ['There is nothing to hear here'];
        this.root.querySelector('.sound-track').replaceChildren(...words);
        this.root.querySelector('.sound-problem').textContent = PROBLEMS[problem] ?? '';
        this.root.querySelector('[data-next]').hidden = !hasNext;
        const add = this.root.querySelector('[data-add]');
        add.hidden = isQuiet || !track || this.isSecret;
        if (track) add.dataset.setWindow = windowFor(track);
        this.root.classList.toggle('is-quiet', isQuiet);
        // On a phone the video takes the room of the sky, so there it goes too. YouTube allows no sound without it
        const [off, on] = narrow.matches ? ['Close video', 'Show video'] : ['Quiet', 'Sound on'];
        this.root.querySelector('[data-quiet]').textContent = isQuiet ? on : off;
        add.textContent = narrow.matches ? 'To a set' : 'Add to set';
    }
}

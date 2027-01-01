// What you hear of the explorer: how loud each track is, from where the ship is. It knows nothing of the page, of YouTube
// or of a clock: sound.js gives it the time, and something that makes a player

// In milliseconds: how long two tracks cross without a flight, how long the last one fades when the sound goes off, and
// how long a track may take to start
const [CROSSING, FADING, PATIENCE] = [3800, 1500, 9000];
// A track changes by at most this part of its strength each millisecond, so one that comes late does not burst in
const SLOPE = .0005;
// What you leave stays this loud until the next track plays, and a track that goes on at the next place this loud
const [FLOOR, GOES_ON] = [.2, .35];
const MOST_TRIES = 5;

export const waning = part => (1 - part) ** 1.4;
export const rising = part => part ** 1.4;

export class Crossing {
    // `make` gives a player for a track that begins without sound, with `volume`, `unmute` and `remove`, and calls `onPlaying`,
    // `onEnded` and `onFailed`. `flying` gives the flight that is under way, null without one. `onChange` hears what there is to show
    constructor({ make, flying = () => null, onChange = () => {}, loud = 80, isQuiet = false }) {
        Object.assign(this, { make, flying, onChange, loud, isQuiet });
        // The track of where you are, and those that are on their way out
        this.now = null;
        this.old = [];
        this.list = [];
        this.track = null;
        this.problem = null;
        this.isAsking = false;
        this.heard = new Set();
        // So many tracks of this place failed, and so many places after each other stayed silent
        this.tries = 0;
        this.silent = 0;
    }

    // You go somewhere else. What plays there is asked for, and a flight waits for it a little
    leave() {
        this.isAsking = true;
        const flight = this.flying();
        if (flight) flight.isWaiting = !this.isQuiet && this.silent < 2;
    }

    // You are still where you were
    goBack() {
        this.isAsking = false;
        if (this.now) Object.assign(this.now, { left: null, by: null, from: this.now.volume, passed: 0 });
    }

    // The tracks of where you go, the best known first. None when there is nothing to hear
    give(tracks) {
        this.isAsking = false;
        this.list = tracks;
        this.tries = 0;
        this.problem = null;
        this.track = this._choose();
        const flight = this.flying();
        if (this.track && this.track.id === this.now?.track.id) {
            // The same track goes on, or stays as silent as it was
            if (this.now.isDead) this.problem = 'late';
            if (flight && this.now.by !== flight) this.now.stays = flight;
            this._settled();
        } else if (this.track && !this.isQuiet) {
            this._play(this.track);
        } else {
            this._fade(CROSSING);
            this._settled();
        }
        this._changed();
    }

    next() {
        if (!this.list.length) return;
        this.tries = 0;
        this._next();
    }

    setQuiet(isQuiet) {
        if (isQuiet === this.isQuiet) return;
        this.isQuiet = isQuiet;
        this.problem = null;
        this.silent = 0;
        if (isQuiet) {
            this._fade(FADING);
            this._settled();
        } else if (this.track) {
            this._play(this.track);
        }
        this._changed();
    }

    // So many milliseconds later
    step(time) {
        const flight = this.flying();
        for (const voice of [this.now, ...this.old]) {
            if (!voice) continue;
            if (!voice.isOn) {
                voice.waited += time;
                if (voice === this.now && !voice.isDead && voice.waited >= PATIENCE) this._giveUp('late');
                continue;
            }
            // From the moment you go, it is what you leave
            if (flight && voice.by !== flight && !voice.fades && (voice === this.now || !voice.left)) voice.left = flight;
            this._loudness(voice, time, flight);
            const loud = Math.round(voice.volume * this.loud);
            if (loud !== voice.sent) voice.player.volume(voice.sent = loud);
            const isOver = voice.fades ? voice.passed >= voice.fades : voice !== this.now && voice.left && voice.left !== flight && voice.volume < .01;
            if (isOver) this._remove(voice);
        }
    }

    _loudness(voice, time, flight) {
        // A flight that was broken off is over
        const partOf = one => one === flight ? one.part : 1;
        if (voice.fades) {
            voice.passed += time;
            voice.volume = voice.from * Math.cos(Math.min(1, voice.passed / voice.fades) * Math.PI / 2);
            return;
        }
        if (!voice.left && !voice.by) {
            // A quarter of a sine, as the one that fades, so together they stay about as loud
            if (voice === this.now && voice.passed < CROSSING) {
                voice.passed += time;
                voice.volume = voice.from + (1 - voice.from) * Math.sin(Math.min(1, voice.passed / CROSSING) * Math.PI / 2);
            }
            return;
        }
        let wanted;
        if (!voice.left) wanted = rising(partOf(voice.by));
        else {
            const part = partOf(voice.left);
            if (voice.stays === voice.left) wanted = Math.max(GOES_ON, waning(part), rising(part));
            else wanted = Math.min(voice.volume, Math.max(waning(part), this._isExpecting(voice) ? FLOOR : 0));
        }
        voice.volume += Math.max(-time * SLOPE, Math.min(time * SLOPE, wanted - voice.volume));
    }

    // Whether another track is still to come
    _isExpecting(voice) {
        return this.isAsking || voice === this.now || Boolean(this.now && !this.now.isOn && !this.now.isDead);
    }

    // One you have not heard yet, or else the one after what plays
    _choose() {
        const at = this.list.findIndex(track => track.id === this.now?.track.id);
        return this.list.find(track => !this.heard.has(track.id)) ?? this.list[(at + 1) % this.list.length] ?? null;
    }

    _play(track) {
        const voice = { track, by: this.flying(), left: null, stays: null, isOn: false, isDead: false, volume: 0, from: 0, passed: 0, fades: 0, waited: 0 };
        if (this.now?.isOn) this.old.push(this.now);
        else if (this.now) this._remove(this.now);
        this.now = voice;
        this.track = track;
        this.heard.add(track.id);
        voice.player = this.make(track, {
            onPlaying: () => this._plays(voice),
            onEnded: () => {
                if (voice !== this.now) return;
                // On the way to another place it is not followed by one of the place you left
                if (this.isAsking) this._remove(voice);
                else this._next();
            },
            onFailed: () => {
                if (voice !== this.now || voice.isDead) return;
                this.tries += 1;
                if (this.tries < Math.min(MOST_TRIES, this.list.length)) this._next();
                else this._giveUp('fails');
            },
        });
    }

    _plays(voice) {
        if (voice.isOn || voice.isGone) return;
        voice.isOn = true;
        voice.player.volume(voice.sent = 0);
        voice.player.unmute();
        if (voice !== this.now) return;
        voice.isDead = false;
        this.tries = this.silent = 0;
        this.problem = null;
        this._settled();
        if (!voice.by) this._fadeOld(CROSSING);
        this._changed();
    }

    _next() {
        const at = this.list.findIndex(track => track.id === this.now?.track.id);
        this._play(this.list[(at + 1) % this.list.length]);
        this._changed();
    }

    // Nothing to hear here: what you left does not stay with you
    _giveUp(problem) {
        this.silent += 1;
        this.now.isDead = true;
        this.problem = this.silent > 1 ? 'refuses' : problem;
        this._settled();
        this._fadeOld(CROSSING);
        this._changed();
    }

    _fade(time) {
        if (this.now?.isOn) this.old.push(this.now);
        else if (this.now) this._remove(this.now);
        this.now = null;
        this._fadeOld(time);
    }

    _fadeOld(time) {
        for (const voice of [...this.old]) {
            if (!voice.isOn) this._remove(voice);
            else if (!voice.fades) Object.assign(voice, { from: voice.volume, passed: 0, fades: time });
        }
    }

    _settled() {
        const flight = this.flying();
        if (flight) flight.isWaiting = false;
    }

    _remove(voice) {
        voice.isGone = true;
        voice.player.remove();
        this.old = this.old.filter(one => one !== voice);
        if (voice === this.now) this.now = null;
    }

    _changed() {
        this.onChange({ track: this.track, problem: this.problem, isQuiet: this.isQuiet, hasNext: !this.isQuiet && this.list.length > 1 });
    }
}

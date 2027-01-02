// The road travelled: the list of a journey or a set, next to its line through the stars. The list and the map go together, and nothing
// of where you are changes, so going on is exactly that
const ASK = { 'X-Groove-Atlas': '1' };

function element(kind, text = '', more = {}) {
    return Object.assign(document.createElement(kind), { textContent: text, ...more });
}

export class Road {
    // `fly` goes to a stop, `onOpen` and `onClose` hear that it opens, and that it closes, with whether you go on where you were
    constructor(root, sky, { fly, onOpen, onClose, say }) {
        Object.assign(this, { root, sky, fly, onOpen, onClose, say });
        this.isOpen = false;
        this.asked = 0;
        // What is on your list is in the stops too, so after a change those are asked for again
        document.addEventListener('shop:changed', () => { this.isOld = true; });
        root.addEventListener('click', event => {
            const line = event.target.closest('[data-stop]');
            if (line) this.choose(Number(line.dataset.stop));
            else if (event.target.closest('[data-step]')) this._step(Number(event.target.closest('[data-step]').dataset.step));
            else if (event.target.closest('[data-go-on]')) this.close(true);
            else if (event.target.closest('[data-show]')) this.show(event.target.closest('[data-show]').dataset.show);
        });
        root.addEventListener('change', event => { if (event.target.matches('[data-road-of]')) this.open(event.target.value, true); });
    }

    // With a number it is the line of that set
    async open(set = '', isOther = false, part = 'stops') {
        const mine = ++this.asked;
        try {
            const answer = await fetch(`/explore/road?${new URLSearchParams(set ? { set } : {})}`, { headers: ASK });
            if (answer.status === 401) return location.reload();
            if (!answer.ok) throw new Error(`The app answers ${answer.status}`);
            const text = await answer.text();
            // You left meanwhile, or chose another one
            if (mine !== this.asked || this.sky.isFlying) return;
            this.root.innerHTML = text;
        } catch {
            if (mine === this.asked) this.say('The road cannot be had now. You are still where you were.');
            return;
        }
        const { stops, isSet } = JSON.parse(this.root.querySelector('#road-stops').textContent);
        this.stops = stops;
        this.at = null;
        this.isOld = false;
        this.isSet = isSet;
        if (!this.isOpen) this.onOpen();
        this.isOpen = true;
        this.root.hidden = false;
        this.root.scrollTop = 0;
        this.sky.showRoad(stops, isSet, this.root, at => this.choose(at));
        this._steps();
        if (part !== 'stops') this.show(part);
        else this.root.querySelector(isOther ? '[data-road-of]' : '[data-go-on]').focus({ preventScroll: true });
    }

    // The stops, or the albums you came by and do not have
    show(part) {
        // Without any there is only the one list
        if (!this.root.querySelector(`[data-show="${part}"]`)) return;
        if (this.isOld && part === 'stops') {
            this.open().then(() => this.root.querySelector('[data-show=stops]')?.focus({ preventScroll: true }));
            return;
        }
        for (const list of this.root.querySelectorAll('[data-part]')) list.hidden = list.dataset.part !== part;
        for (const button of this.root.querySelectorAll('[data-show]')) {
            const isOn = button.dataset.show === part;
            button.setAttribute('aria-pressed', isOn);
            button.classList.toggle('is-on', isOn);
            if (isOn) button.focus({ preventScroll: true });
        }
    }

    choose(at) {
        const stop = this.stops[at], isHere = stop.place !== null && stop.place === this.sky.here.star.nth;
        this.at = at;
        // An album that is new to you is in both lists, and one of them is in view
        for (const line of this.root.querySelectorAll('[data-stop]')) {
            if (Number(line.dataset.stop) !== at) line.removeAttribute('aria-current');
            else {
                line.setAttribute('aria-current', 'true');
                line.scrollIntoView({ block: 'nearest' });
            }
        }
        const qty = this.stops.filter(one => one.place === stop.place).length;
        const words = element('span');
        words.append(element('b', stop.name), element('small', isHere && !this.isSet ? 'You are here' : stop.why), ...(stop.says ? [element('small', `“${stop.says}”`)] : []), element('small', stop.title));
        if (qty > 1) words.append(element('small', this.isSet ? `${qty} tracks from here` : `You were here ${qty} times`));
        // For who has no mouse the same two are below the list
        const go = () => isHere ? this.close(true) : this.fly(stop, this.isSet);
        this.sky.chooseStop(at, [words, element('button', isHere ? 'Go on' : 'Fly', { type: 'button', className: 'pill is-main', tabIndex: -1, onclick: go })]);
        const button = this.root.querySelector('[data-fly]');
        button.hidden = isHere || stop.place === null;
        button.setAttribute('aria-label', `Fly to ${stop.name}`);
        button.onclick = go;
        this.root.querySelector('[data-said]').textContent = `${at + 1} of ${this.stops.length}: ${stop.name}${stop.place === null ? ', no star any more' : ''}`;
        this._steps();
    }

    // Goes back to what you left, or only makes room for where you go
    close(isBack) {
        this.asked += 1;
        if (!this.isOpen) return;
        this.isOpen = false;
        this.root.hidden = true;
        this.root.replaceChildren();
        this.sky.endRoad(isBack);
        this.onClose(isBack);
    }

    _step(by) {
        // Without a choice yet, the last stop is where it begins
        this.choose(this.at === null ? this.stops.length - 1 : this.at + by);
    }

    _steps() {
        const at = this.at ?? this.stops.length;
        for (const button of this.root.querySelectorAll('[data-step]')) {
            const to = at + Number(button.dataset.step), hadFocus = document.activeElement === button;
            button.disabled = to < 0 || to >= this.stops.length;
            // At an end of the road the other one goes on
            if (hadFocus && button.disabled) this.root.querySelector('[data-step]:not(:disabled)')?.focus();
        }
    }
}

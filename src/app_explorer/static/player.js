// The player of YouTube in the page, and what it says about itself.
// Its library is not needed: with `enablejsapi` the player sends messages to the page, once that has said that it
// listens. YouTube does not document these, so nothing here is certain to come
const PLAYER = 'https://www.youtube-nocookie.com';
// In milliseconds: how often the page says that it listens, until the player answers, and for how long
const [ASK, ASKING] = [250, 15000];
// And how long a video may take to start, before it counts as silent
const SILENT = 10000;
const ENDED = 0;
const PLAYING = 1;

// Gives an iframe that plays the video. `onPlaying`, `onEnded` and `onFailed` are called when it says so. `onSilent` is
// called once when it has not started after a while and gave no error. It can still start then: a browser that does not
// let a video start by itself looks the same as YouTube refusing to play for the whole connection. `more` is what else the
// player gets to know, such as the second to start at
export function playerOf(id, title, { onPlaying, onEnded, onFailed, onSilent = () => {} }, more = {}) {
    const player = document.createElement('iframe');
    player.src = `${PLAYER}/embed/${encodeURIComponent(id)}?${new URLSearchParams({ autoplay: 1, enablejsapi: 1, origin: location.origin, ...more })}`;
    player.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
    // YouTube refuses to play for a page that does not say which site it is on
    player.referrerPolicy = 'strict-origin-when-cross-origin';
    player.title = title;

    let isOver = false;
    let hasStarted = false;
    let asking;
    let waiting;
    const stop = () => {
        clearInterval(asking);
        clearTimeout(waiting);
        removeEventListener('message', hear);
    };
    // It says each thing several times, and the end counts once
    const over = say => {
        if (isOver) return;
        isOver = true;
        stop();
        say();
    };
    function hear(event) {
        // Taken off the screen, so what it says does not count any more
        if (!player.isConnected) return stop();
        if (event.origin !== PLAYER || event.source !== player.contentWindow) return;
        let said;
        try {
            said = JSON.parse(event.data);
        } catch {
            return;
        }
        clearInterval(asking);
        const state = said?.event === 'onStateChange' ? said.info : said?.info?.playerState;
        if (said?.event === 'onError') over(onFailed);
        else if (state === ENDED) over(onEnded);
        else if (state === PLAYING) {
            hasStarted = true;
            clearTimeout(waiting);
            onPlaying();
        }
    }
    addEventListener('message', hear);
    player.addEventListener('load', () => {
        const until = Date.now() + ASKING;
        clearInterval(asking);
        asking = setInterval(() => {
            if (!player.isConnected || Date.now() > until) clearInterval(asking);
            else player.contentWindow.postMessage(JSON.stringify({ event: 'listening', id: 1, channel: 'widget' }), PLAYER);
        }, ASK);
        clearTimeout(waiting);
        if (!hasStarted && !isOver) waiting = setTimeout(() => { if (player.isConnected) onSilent(); }, SILENT);
    });
    return player;
}

// Gives the player an order, such as `setVolume`
export function tell(player, order, ...values) {
    player.contentWindow?.postMessage(JSON.stringify({ event: 'command', func: order, args: values }), PLAYER);
}

export const PRESS_PLAY = 'Does it not start by itself? Then press play on the screen.';
export const NO_TRUST = 'Does nothing play? YouTube may not trust your connection. Turning a VPN off can help.';

// What to say of videos that stay silent, one after the other. `say` gets the text, and nothing once one plays
export function silence(say) {
    let qty = 0;
    return {
        silent() {
            qty += 1;
            say(qty === 1 ? PRESS_PLAY : NO_TRUST);
        },
        plays() {
            if (qty) say('');
            qty = 0;
        },
    };
}

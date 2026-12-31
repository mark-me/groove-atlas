// The player of YouTube in the page, and what it says about itself.
// Its library is not needed: with `enablejsapi` the player sends messages to the page, once that has said that it
// listens. YouTube does not document these, so nothing here is certain to come
const PLAYER = 'https://www.youtube-nocookie.com';
// In milliseconds: how often the page says that it listens, until the player answers, and for how long
const [ASK, ASKING] = [250, 15000];
const ENDED = 0;
const PLAYING = 1;

// Gives an iframe that plays the video. `onPlaying`, `onEnded` and `onFailed` are called when it says so
export function playerOf(id, title, { onPlaying, onEnded, onFailed }) {
    const player = document.createElement('iframe');
    player.src = `${PLAYER}/embed/${encodeURIComponent(id)}?autoplay=1&enablejsapi=1&origin=${encodeURIComponent(location.origin)}`;
    player.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
    // YouTube refuses to play for a page that does not say which site it is on
    player.referrerPolicy = 'strict-origin-when-cross-origin';
    player.title = title;

    let isOver = false;
    let asking;
    const stop = () => {
        clearInterval(asking);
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
        else if (state === PLAYING) onPlaying();
    }
    addEventListener('message', hear);
    player.addEventListener('load', () => {
        const until = Date.now() + ASKING;
        clearInterval(asking);
        asking = setInterval(() => {
            if (!player.isConnected || Date.now() > until) clearInterval(asking);
            else player.contentWindow.postMessage(JSON.stringify({ event: 'listening', id: 1, channel: 'widget' }), PLAYER);
        }, ASK);
    });
    return player;
}

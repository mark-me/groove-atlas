// The musicians as tracks on a tape. Choosing a record marks everyone on it, and says below the tape
// what it is. The search replaces the tape, so all of this listens to the whole page
const blocksOf = tape => [...tape.querySelectorAll('.tape-block')];

function choose(block) {
    const tape = block.closest('.tape');
    const record = block.dataset.record;
    const same = blocksOf(tape).filter(other => {
        const isSame = other.dataset.record === record;
        other.classList.toggle('is-chosen', isSame);
        other.setAttribute('aria-pressed', isSame);
        return isSame;
    });
    tape.classList.add('has-chosen');
    tape.querySelectorAll('.tape-track').forEach(track => {
        track.classList.toggle('is-on', same.some(other => track.contains(other)));
    });
    const link = document.createElement('a');
    link.href = block.href;
    link.textContent = block.dataset.title;
    // On a career a track is no musician, so the block says what there is to tell
    const about = block.dataset.about
        ?? same.map(other => `${other.closest('.tape-track').dataset.name} (${other.dataset.roles})`).join(', ');
    const text = document.createElement('p');
    text.append(link, ` · ${block.dataset.by}`, document.createElement('br'), about);
    const parts = [text];
    if (block.dataset.cover) {
        const cover = document.createElement('img');
        Object.assign(cover, { src: block.dataset.cover, width: 88, height: 88, alt: '' });
        parts.unshift(cover);
    }
    document.getElementById('tape-about').replaceChildren(...parts);
}

// With the keyboard the tape is one stop: the arrows go along a track, and up and down to the
// nearest record of another one
function stop(block) {
    blocksOf(block.closest('.tape')).forEach(other => { other.tabIndex = other === block ? 0 : -1; });
}

function next(block, key) {
    const along = { ArrowRight: 1, ArrowLeft: -1 }[key];
    if (along) {
        const track = blocksOf(block.closest('.tape-track'));
        return track[track.indexOf(block) + along];
    }
    const across = { ArrowDown: 1, ArrowUp: -1 }[key];
    if (!across) return null;
    const tracks = [...block.closest('.tape').querySelectorAll('.tape-track')].filter(track => blocksOf(track).length);
    const track = tracks[tracks.indexOf(block.closest('.tape-track')) + across];
    const away = other => Math.abs(other.offsetLeft - block.offsetLeft);
    return track && blocksOf(track).reduce((one, other) => (away(other) < away(one) ? other : one));
}

function prepare() {
    document.querySelectorAll('.tape').forEach(tape => {
        const blocks = blocksOf(tape);
        blocks.forEach(block => {
            block.setAttribute('role', 'button');
            block.setAttribute('aria-pressed', block.classList.contains('is-chosen'));
        });
        // The page can open with one that is chosen, which is further along than a phone is wide
        const chosen = blocks.find(block => block.classList.contains('is-chosen'));
        if (blocks.length) stop(chosen ?? blocks[0]);
        if (chosen) {
            const name = tape.querySelector('.tape-track .tape-name').offsetWidth;
            const middle = name + (tape.clientWidth - name) / 2;
            tape.scrollLeft += chosen.getBoundingClientRect().left - tape.getBoundingClientRect().left - middle;
        }
    });
}

document.addEventListener('click', event => {
    const block = event.target.closest('.tape-block');
    // With such a key, someone asks for the page of the record in a tab
    if (!block || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    stop(block);
    choose(block);
});

document.addEventListener('keydown', event => {
    const block = event.target.closest?.('.tape-block');
    if (!block) return;
    if (event.key === ' ') {
        event.preventDefault();
        choose(block);
        return;
    }
    const other = next(block, event.key);
    if (other) {
        event.preventDefault();
        stop(other);
        other.focus();
    }
});

document.addEventListener('htmx:afterSwap', prepare);
document.addEventListener('htmx:after:swap', prepare);  // As a later version of htmx calls it
prepare();

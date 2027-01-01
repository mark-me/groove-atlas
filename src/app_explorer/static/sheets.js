// The explorer on a phone: the sky fills the screen, and one sheet at a time comes over it, by the four buttons at the bottom
export const NARROW = '(max-width: 760px), (max-height: 480px)';
export const narrow = matchMedia(NARROW);

// What has the focus when a sheet opens
const FIRST = { record: 'star', ways: 'ways-of', menu: 'leave' };

export class Sheets {
    // `onChoose` hears which one was chosen
    constructor(root, video, onChoose) {
        this.root = root;
        this.buttons = [...root.querySelectorAll('.explorer-tabs button')];
        for (const button of this.buttons) {
            button.addEventListener('click', () => {
                onChoose();
                this.show(button.dataset.sheet, true);
            });
        }
        // They stay clear of the video, which has more or fewer lines below it
        new ResizeObserver(() => root.style.setProperty('--below-video', `${Math.round(video.getBoundingClientRect().bottom)}px`)).observe(video);
        this.show('sky');
    }

    get isOpen() {
        return narrow.matches && this.root.dataset.sheet !== 'sky';
    }

    show(name, hasFocus = false) {
        this.root.dataset.sheet = name;
        for (const button of this.buttons) button.setAttribute('aria-pressed', button.dataset.sheet === name);
        if (!hasFocus || !narrow.matches) return;
        const panel = this.root.querySelector('.explorer-panel'), log = document.getElementById('log');
        // There is nothing else on that sheet
        if (log && name === 'menu') log.open = true;
        if (panel) panel.scrollTop = 0;
        document.getElementById(FIRST[name])?.focus({ preventScroll: true });
    }

    // Back to the sky, with the focus on the button of what was open
    close() {
        const button = this.buttons.find(one => one.dataset.sheet === this.root.dataset.sheet);
        this.show('sky');
        button.focus();
    }
}

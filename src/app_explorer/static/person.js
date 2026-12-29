// The page of a person: the first covers of each part, and the next ones with a button.
// Without this script all of them are there
const step = matchMedia('(min-width: 576px)').matches ? 24 : 12;

document.querySelectorAll('.person-covers').forEach(list => {
    const covers = [...list.children];
    const more = list.nextElementSibling;
    if (covers.length <= step) return;
    let shown = step;
    const show = () => {
        covers.forEach((cover, place) => { cover.hidden = place >= shown; });
        more.hidden = shown >= covers.length;
    };
    more.querySelector('button').addEventListener('click', () => {
        const next = covers[shown];
        shown += step;
        show();
        // The button can be gone, and what is new starts here
        next.querySelector('a').focus({ preventScroll: true });
    });
    show();
});

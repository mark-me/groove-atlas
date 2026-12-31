// On a narrow screen the shelf slides sideways: puts the year you are at in the middle of it
function showNow() {
    const shelf = document.querySelector('.trip-shelf');
    const now = shelf?.querySelector('.is-now');
    if (now) {
        const place = now.getBoundingClientRect(), room = shelf.getBoundingClientRect();
        shelf.scrollLeft += place.left - room.left - (room.width - place.width) / 2;
    }
}

showNow();
document.body.addEventListener('htmx:afterSettle', showNow);

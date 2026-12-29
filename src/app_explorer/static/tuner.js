// The tuner. On a phone the genres are in a row that moves sideways: brings the one that is on in view
function showGenre() {
    const row = document.querySelector('.tuner-genres');
    const on = row?.querySelector('[aria-current]');
    if (on) row.scrollLeft = on.offsetLeft - (row.clientWidth - on.offsetWidth) / 2;
}

document.body.addEventListener('htmx:afterSettle', showGenre);
showGenre();

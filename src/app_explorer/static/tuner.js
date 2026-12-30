// The rows of buttons move sideways on a phone: brings the one that is on in view
function showChosen() {
    document.querySelectorAll('.tuner-genres').forEach(row => {
        const on = row.querySelector('[aria-current]');
        if (on) row.scrollLeft = on.offsetLeft - (row.clientWidth - on.offsetWidth) / 2;
    });
}

document.body.addEventListener('htmx:afterSettle', showChosen);
showChosen();

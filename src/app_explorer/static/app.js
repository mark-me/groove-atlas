// The service worker shows a page of its own when the app cannot be reached
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/service-worker.js')
        .catch(err => console.error('Unable to register service worker.', err));
}

function showConnection() {
    document.querySelector('.offline-notification').classList.toggle('d-none', navigator.onLine);
}

window.addEventListener('online', showConnection);
window.addEventListener('offline', showConnection);
showConnection();

// The tab you are on is in view, where they do not fit next to each other. Only the row moves: with
// scrollIntoView the page would leave the part that an address leads to
for (const row of document.querySelectorAll('.part-tabs')) {
    const tab = row.querySelector('[aria-current]');
    if (tab) row.scrollLeft = tab.offsetLeft - row.offsetLeft - (row.clientWidth - tab.offsetWidth) / 2;
}

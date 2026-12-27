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

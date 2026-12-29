// Says so when a form could not be sent, or got no answer that can be shown. What the app does not
// accept comes back in the form itself
const settings = document.querySelector('.settings');

function say(event, why) {
    const { target } = event.detail;
    // A form is replaced as a whole. The button for a test message has a place for its answer
    const isForm = target.matches('form');
    const place = isForm ? target.querySelector('.settings-answer') : target;
    const text = document.createElement('span');
    text.className = 'text-warning';
    text.textContent = `${isForm ? 'Nothing is saved' : 'Nothing is sent'}: ${why}`;
    place.replaceChildren(text);
}

settings.addEventListener('htmx:sendError', event => say(event, 'the app does not answer. Try again in a moment.'));
settings.addEventListener('htmx:responseError', event => say(event, event.detail.xhr.status === 503
    ? 'settings.yml has a mistake. Open this page again to see which.'
    : 'something went wrong. The log of the app says what.'));

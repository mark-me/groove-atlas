// The button is only there once the app is connected to Discogs
const btnStart = document.getElementById('btn_start_etl');

if (btnStart) {
    btnStart.addEventListener('click', () =>
        // The app refuses a POST without this header: a page elsewhere cannot send it
        followTask('/discogs_etl', { method: 'POST', headers: { 'X-Groove-Atlas': '1' } })
    );
    // A load that runs already, for instance after opening the page again
    followTask('/task_etl_id');
}

function readAnswer(response) {
    // Not logged in any more: the page itself leads to the login
    if (response.status === 401) location.reload();
    return response.json();
}

function followTask(url, options) {
    btnStart.disabled = true;
    fetch(url, options)
        .then(readAnswer)
        .then(data => {
            if (data.task_id) {
                showProgress(data.task_id);
            } else {
                btnStart.disabled = false;
            }
        })
        .catch(() => { btnStart.disabled = false; });
}

function showProgress(taskId) {
    btnStart.classList.replace('btn-primary', 'btn-secondary');
    btnStart.textContent = 'Data retrieval in progress...';
    document.getElementById('load_unfinished')?.remove();
    statusDiv.textContent = 'This can take hours for a large collection.';
    loadingCard.style.display = 'block';

    let isFetching = false;  // Only send a new request when the previous one has completed
    const intervalId = setInterval(() => {
        if (isFetching) return;
        isFetching = true;
        fetch(`/check_task/${taskId}`)
            .then(readAnswer)
            .then(data => {
                const time = new Date().toLocaleTimeString('nl-NL', { hour12: false });
                statusDiv.textContent = `${time}: ${data.status}`;
                showStage(data.collection_items, 'Collection item', collectionItemDiv, progressCollectionDiv);
                showStage(data.collection_artists, 'Collection artist data for', collectionArtistDiv, progressArtistDiv);
                if (data.status === 'SUCCESS') {
                    finish(intervalId, 'Start');
                    Swal.fire('Discogs ETL done!', 'Your collection information has been collected!', 'success');
                } else if (data.status === 'FAILURE') {
                    finish(intervalId, 'Continue');
                    Swal.fire('Discogs ETL failed', 'The log of the worker says what went wrong. Continue goes on where the load stopped.', 'error');
                }
            })
            .catch(() => { statusDiv.textContent = 'The app does not answer, trying again...'; })
            .finally(() => { isFetching = false; });
    }, 500);
}

function showStage(stage, label, labelDiv, progressDiv) {
    if (!stage) return;
    labelDiv.textContent = `${label}: ${stage.item}`;
    const bar = document.createElement('progress');
    bar.className = 'w-100';
    bar.max = stage.total;
    bar.value = stage.current;
    progressDiv.replaceChildren(bar);
}

function finish(intervalId, nextStep) {
    clearInterval(intervalId);
    btnStart.disabled = false;
    btnStart.classList.replace('btn-secondary', 'btn-primary');
    btnStart.textContent = nextStep;
    loadingCard.style.display = 'none';
}

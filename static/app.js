document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-export]');
    if (!button) return;
    const report = button.closest('article').querySelector('[data-report]').value;
    const url = URL.createObjectURL(new Blob([report], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'dokslifernia-report.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
});

document.addEventListener('htmx:responseError', (event) => {
    if (event.detail.target.id === 'results') {
        event.detail.target.textContent = event.detail.xhr.responseText;
    }
});

document.addEventListener('htmx:sendError', (event) => {
    if (event.detail.target.id === 'results') {
        event.detail.target.textContent = 'Could not reach the investigation service.';
    }
});

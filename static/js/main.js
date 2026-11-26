document.addEventListener('DOMContentLoaded', () => {
    const loadBtn = document.getElementById('loadDataBtn');
    const clearBtn = document.getElementById('clearBtn');
    const filterStatus = document.getElementById('filterStatus');
    const filterReading = document.getElementById('filterReading');
    const filterGenre = document.getElementById('filterGenre');
    const sortOrder = document.getElementById('sortOrder');
    const limitResults = document.getElementById('limitResults');
    const manhwaContainer = document.getElementById('manhwaContainer');
    const loadingStatus = document.getElementById('loadingStatus');
    const messageBox = document.getElementById('messageBox');
    const statsBar = document.getElementById('statsBar');
    const resultsCount = document.getElementById('resultsCount');
    const activeApiUrl = document.getElementById('activeApiUrl');
    const rawApiLink = document.getElementById('rawApiLink');

    const totalCountEl = document.getElementById('totalCount');
    const completedCountEl = document.getElementById('completedCount');
    const readingCountEl = document.getElementById('readingCount');

    const manhwaForm = document.getElementById('manhwa-form');
    const formMessage = document.getElementById('form-message');
    const submitManhwaBtn = document.getElementById('submitManhwaBtn');

    function buildApiUrl() {
        const url = new URL('/api/manhwa/', window.location.origin);

        if (filterStatus.value !== 'all') {
            url.searchParams.set('status', filterStatus.value);
        }
        if (filterReading.value !== 'all') {
            url.searchParams.set('reading_status', filterReading.value);
        }
        if (filterGenre.value !== 'all') {
            url.searchParams.set('genre', filterGenre.value);
        }
        if (sortOrder.value && sortOrder.value !== '-rating') {
            url.searchParams.set('sort', sortOrder.value);
        }
        if (limitResults.value !== 'all') {
            url.searchParams.set('limit', limitResults.value);
        }

        return url;
    }

    function updateUrlDisplay() {
        const targetUrl = buildApiUrl();
        const displayPath = targetUrl.pathname + targetUrl.search;
        activeApiUrl.textContent = displayPath;
        rawApiLink.href = displayPath;
        rawApiLink.textContent = `Endpoint JSON (${displayPath})`;
    }

    // === PUNKT 6 (Bezpieczny DOM): Komunikat wstawiany przez textContent zamiast innerHTML (ochrona XSS) ===
    function showFormMessage(text, type) {
        formMessage.textContent = text;
        formMessage.className = `form-message form-message-${type}`;
    }

    async function loadManhwaData() {
        const apiUrl = buildApiUrl();
        updateUrlDisplay();

        loadingStatus.style.display = 'flex';
        messageBox.style.display = 'none';
        messageBox.className = 'status-box';
        statsBar.style.display = 'none';
        manhwaContainer.replaceChildren();

        try {
            const response = await fetch(apiUrl.toString(), {
                method: 'GET',
                headers: {
                    'Accept': 'application/json'
                }
            });

            if (!response.ok) {
                throw new Error(`Błąd HTTP: ${response.status}`);
            }

            const data = await response.json();
            const items = data.items || [];

            if (typeof data.total_manhwa === 'number' && totalCountEl) {
                totalCountEl.textContent = String(data.total_manhwa);
            }
            if (typeof data.completed_count === 'number' && completedCountEl) {
                completedCountEl.textContent = String(data.completed_count);
            }
            if (typeof data.reading_count === 'number' && readingCountEl) {
                readingCountEl.textContent = String(data.reading_count);
            }

            if (items.length === 0) {
                showEmptyState();
                return;
            }

            renderManhwaCards(items);
            statsBar.style.display = 'flex';
            resultsCount.textContent = `Wyświetlono pozycji: ${items.length}`;
        } catch (error) {
            showErrorState(error.message);
        } finally {
            loadingStatus.style.display = 'none';
        }
    }

    // === PUNKT 6 (Bezpieczny DOM): Renderowanie kart przez createElement + textContent (bez innerHTML) ===
    function renderManhwaCards(items) {
        manhwaContainer.replaceChildren();

        items.forEach(item => {
            const card = document.createElement('article');
            card.className = 'manhwa-card';

            const topDiv = document.createElement('div');
            topDiv.className = 'card-top';

            const tagsDiv = document.createElement('div');
            tagsDiv.className = 'card-tags';

            const genreTag = document.createElement('span');
            genreTag.className = 'tag tag-genre';
            genreTag.textContent = item.genre || 'Inny';
            tagsDiv.appendChild(genreTag);

            if (item.publisher) {
                const pubTag = document.createElement('span');
                pubTag.className = 'tag tag-publisher';
                pubTag.textContent = item.publisher;
                tagsDiv.appendChild(pubTag);
            }

            const statusTag = document.createElement('span');
            if (item.is_completed) {
                statusTag.className = 'tag tag-completed';
                statusTag.textContent = 'Zakończona';
            } else {
                statusTag.className = 'tag tag-ongoing';
                statusTag.textContent = 'W trakcie';
            }
            tagsDiv.appendChild(statusTag);

            if (item.reading_status_display) {
                const readTag = document.createElement('span');
                readTag.className = 'tag tag-reading';
                readTag.textContent = item.reading_status_display;
                tagsDiv.appendChild(readTag);
            }

            topDiv.appendChild(tagsDiv);

            const titleEl = document.createElement('h3');
            titleEl.className = 'card-title';
            titleEl.textContent = item.title;
            topDiv.appendChild(titleEl);

            const authorEl = document.createElement('p');
            authorEl.className = 'card-author';
            authorEl.textContent = `Autor: ${item.author || 'Nieznany'}`;
            topDiv.appendChild(authorEl);

            card.appendChild(topDiv);

            const descEl = document.createElement('p');
            descEl.className = 'card-desc';
            descEl.textContent = item.description || '';
            card.appendChild(descEl);

            if (item.notes) {
                const notesEl = document.createElement('p');
                notesEl.className = 'card-notes';
                notesEl.textContent = `Notatka: ${item.notes}`;
                card.appendChild(notesEl);
            }

            const footerDiv = document.createElement('div');
            footerDiv.className = 'card-footer';

            const ratingDiv = document.createElement('div');
            ratingDiv.className = 'card-rating';
            ratingDiv.textContent = `Ocena: ${item.rating}/10`;
            footerDiv.appendChild(ratingDiv);

            const chaptersDiv = document.createElement('div');
            chaptersDiv.className = 'card-chapters';
            chaptersDiv.textContent = `${item.chapters_count} rozdz.`;
            footerDiv.appendChild(chaptersDiv);

            card.appendChild(footerDiv);
            manhwaContainer.appendChild(card);
        });
    }

    function showEmptyState() {
        messageBox.className = 'status-box empty-box';
        messageBox.style.display = 'flex';
        messageBox.textContent = 'Brak rekordów spełniających wybrane kryteria.';
    }

    function showErrorState(errorMessage) {
        messageBox.className = 'status-box error-box';
        messageBox.style.display = 'flex';
        messageBox.textContent = `Błąd podczas pobierania danych: ${errorMessage}`;
    }

    function resetFilters() {
        filterStatus.value = 'all';
        filterReading.value = 'all';
        filterGenre.value = 'all';
        sortOrder.value = '-rating';
        limitResults.value = 'all';
        updateUrlDisplay();
        loadManhwaData();
    }

    // === PUNKT 1 (Zad. 1): Przechwycenie zdarzenia submit i blokada przeładowania strony (preventDefault) ===
    if (manhwaForm) {
        manhwaForm.addEventListener('submit', async (event) => {
            event.preventDefault();

            // === PUNKT 3 (Zad. 4): Przygotowanie obiektu z wartości formularza ===
            const formData = new FormData(manhwaForm);
            const data = Object.fromEntries(formData.entries());
            data.is_completed = manhwaForm.querySelector('[name="is_completed"]').checked;
            delete data.csrfmiddlewaretoken;

            // === PUNKT 6 (Zad. 3 – CSRF): Odczyt tokenu CSRF z ukrytego pola formularza ===
            const csrfInput = manhwaForm.querySelector('[name="csrfmiddlewaretoken"]');
            const csrfToken = csrfInput ? csrfInput.value : '';

            submitManhwaBtn.disabled = true;
            showFormMessage('Wysyłanie danych do serwera...', 'info');

            try {
                // === PUNKT 3 & PUNKT 6 (Zad. 3, 4): Wysłanie JSON przez fetch() metodą POST z nagłówkiem X-CSRFToken ===
                const response = await fetch('/api/manhwa/dodaj/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken,
                        'Accept': 'application/json'
                    },
                    body: JSON.stringify(data)
                });

                const contentType = response.headers.get('content-type') || '';
                let result = {};
                if (contentType.includes('application/json')) {
                    result = await response.json();
                }

                // === PUNKT 5 (Zad. 4, 5): Sprawdzenie response.ok (fetch nie odrzuca Promise dla HTTP 400/500) ===
                if (!response.ok) {
                    const errText = result.error || `Żądanie odrzucone przez serwer (HTTP ${response.status}).`;
                    throw new Error(errText);
                }

                // === PUNKT 5 (Zad. 4, 5): Komunikat sukcesu, wyczyszczenie formularza i odświeżenie listy bez przeładowania ===
                showFormMessage(result.message || 'Rekord został pomyślnie dodany.', 'success');
                manhwaForm.reset();
                await loadManhwaData();
            } catch (error) {
                // === PUNKT 5 (Zad. 4, 5): Obsługa wyjątków i wyświetlenie komunikatu o błędzie ===
                showFormMessage(`Błąd: ${error.message}`, 'error');
            } finally {
                submitManhwaBtn.disabled = false;
            }
        });
    }

    loadBtn.addEventListener('click', loadManhwaData);
    clearBtn.addEventListener('click', resetFilters);
    [filterStatus, filterReading, filterGenre, sortOrder, limitResults].forEach(el => {
        el.addEventListener('change', () => {
            updateUrlDisplay();
            loadManhwaData();
        });
    });

    updateUrlDisplay();
    loadManhwaData();
});

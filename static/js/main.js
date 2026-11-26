document.addEventListener('DOMContentLoaded', () => {
    // Elementy filtrowania i listy (Lab 5)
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

    // Liczniki w nagłówku (aktualizowane dynamicznie po dodaniu rekordu)
    const totalCountEl = document.getElementById('totalCount');
    const completedCountEl = document.getElementById('completedCount');
    const readingCountEl = document.getElementById('readingCount');

    // [LAB 6 - ZADANIE 1] Elementy formularza dodawania nowej manhwy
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

    // [LAB 6 - ZADANIE 5: BEZPIECZNY DOM]
    // Komunikaty ustawiane są wyłącznie przez textContent (ochrona przed XSS).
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

            // Aktualizacja liczników w nagłówku bez przeładowania strony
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

    // [LAB 6 - BEZPIECZNY DOM] Tworzenie kart przez createElement + textContent (bez innerHTML)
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

    // =========================================================================
    // [LAB 6 - ZADANIA 3, 4 i 5] OBSŁUGA FORMULARZA PRZEZ fetch() + JSON + CSRF
    // =========================================================================
    if (manhwaForm) {
        manhwaForm.addEventListener('submit', async (event) => {
            // [LAB 6 - ZADANIE 1 & 4] Zapobiegamy domyślnemu przeładowaniu strony
            event.preventDefault();

            // [LAB 6 - ZADANIE 4] Odczyt wartości z formularza do obiektu JS
            const formData = new FormData(manhwaForm);
            const data = Object.fromEntries(formData.entries());
            // Checkbox nie występuje w FormData gdy jest odznaczony -> jawna wartość bool
            data.is_completed = manhwaForm.querySelector('[name="is_completed"]').checked;
            // Usuwamy pole tokenu CSRF z samego JSON-a (przekazujemy go w nagłówku HTTP)
            delete data.csrfmiddlewaretoken;

            // [LAB 6 - ZADANIE 3] Odczyt tokenu CSRF z ukrytego pola formularza
            const csrfInput = manhwaForm.querySelector('[name="csrfmiddlewaretoken"]');
            const csrfToken = csrfInput ? csrfInput.value : '';

            submitManhwaBtn.disabled = true;
            showFormMessage('Wysyłanie danych do serwera...', 'info');

            try {
                // [LAB 6 - ZADANIE 4] Asynchroniczne żądanie POST z JSON i nagłówkiem X-CSRFToken
                const response = await fetch('/api/manhwa/dodaj/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken,
                        'Accept': 'application/json'
                    },
                    body: JSON.stringify(data)
                });

                // Bezpieczne odczytanie odpowiedzi (np. przy 403 CSRF Django zwraca HTML, nie JSON)
                const contentType = response.headers.get('content-type') || '';
                let result = {};
                if (contentType.includes('application/json')) {
                    result = await response.json();
                }

                // [LAB 6 - ZADANIE 5] fetch() nie odrzuca Promise dla HTTP 400/403/500 -> sprawdzamy response.ok
                if (!response.ok) {
                    const errText = result.error || `Żądanie odrzucone przez serwer (HTTP ${response.status}).`;
                    throw new Error(errText);
                }

                // Sukces: komunikat przez textContent, wyczyszczenie formularza i odświeżenie listy
                showFormMessage(result.message || 'Rekord został pomyślnie dodany.', 'success');
                manhwaForm.reset();

                // Odświeżenie listy rekordów bez przeładowania całej strony
                await loadManhwaData();
            } catch (error) {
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

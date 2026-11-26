import json
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from .models import Manhwa


def serialize_manhwa(item):
    """Zamiana obiektu modelu Manhwa na słownik gotowy do zwrócenia jako JSON."""
    return {
        'id': item.id,
        'title': item.title,
        'author': item.author,
        'genre': item.genre,
        'publisher': item.publisher,
        'reading_status': item.reading_status,
        'reading_status_display': item.get_reading_status_display(),
        'chapters_count': item.chapters_count,
        'rating': item.rating,
        'is_completed': item.is_completed,
        'release_date': item.release_date.strftime('%Y-%m-%d') if item.release_date else None,
        'description': item.description,
        'notes': item.notes or '',
    }


def index(request):
    """Strona główna z formularzem dodawania (Lab 6) oraz listą i filtrami (Lab 5)."""
    # 1. pobranie wszystkich rekordow z sortowaniem (order_by)
    items = Manhwa.objects.all().order_by('title')

    # 2. filtrowanie wedlug wybranego pola (filter)
    completed_items = Manhwa.objects.filter(is_completed=True)
    reading_items = Manhwa.objects.filter(reading_status='czytane')

    # 3. ograniczenie wynikow ([:N]) oraz pobranie pojedynczego rekordu (first)
    latest_items = Manhwa.objects.order_by('-id')[:5]
    top_item = Manhwa.objects.order_by('-rating', '-chapters_count').first()

    return render(request, 'katalog/index.html', {
        'total_manhwa': items.count(),
        'completed_count': completed_items.count(),
        'reading_count': reading_items.count(),
        'latest_items': latest_items,
        'top_item': top_item,
        'status_choices': Manhwa.STATUS_CHOICES,
    })


def api_manhwa_list(request):
    """Endpoint GET zwracający listę manhw w formacie JSON z filtrowaniem i sortowaniem ORM."""
    # pobranie wszystkich rekordow z sortowaniem domyslnym
    queryset = Manhwa.objects.all().order_by('-rating', 'title')

    # filtrowanie wedlug statusu zakonczenia serii
    status_param = request.GET.get('status')
    if status_param == 'completed':
        queryset = queryset.filter(is_completed=True)
    elif status_param == 'ongoing':
        queryset = queryset.filter(is_completed=False)

    # filtrowanie wedlug statusu czytania
    reading_param = request.GET.get('reading_status')
    if reading_param and reading_param != 'all':
        queryset = queryset.filter(reading_status=reading_param)

    # filtrowanie wedlug gatunku
    genre_param = request.GET.get('genre')
    if genre_param and genre_param != 'all':
        queryset = queryset.filter(genre=genre_param)

    # filtrowanie wedlug wydawcy
    publisher_param = request.GET.get('publisher')
    if publisher_param and publisher_param != 'all':
        queryset = queryset.filter(publisher=publisher_param)

    # sortowanie po stronie ORM
    sort_param = request.GET.get('sort', '-rating')
    allowed_sorts = {
        'title': ('title',),
        '-title': ('-title',),
        '-rating': ('-rating', 'title'),
        '-chapters': ('-chapters_count', 'title'),
        '-id': ('-id',),
        'release_date': ('release_date',),
    }
    if sort_param in allowed_sorts:
        queryset = queryset.order_by(*allowed_sorts[sort_param])

    # ograniczenie liczby wynikow ([:N])
    limit_param = request.GET.get('limit')
    if limit_param and limit_param.isdigit():
        limit_val = int(limit_param)
        if limit_val > 0:
            queryset = queryset[:limit_val]

    items = [serialize_manhwa(item) for item in queryset]

    return JsonResponse({
        'items': items,
        'count': len(items),
        'total_manhwa': Manhwa.objects.count(),
        'completed_count': Manhwa.objects.filter(is_completed=True).count(),
        'reading_count': Manhwa.objects.filter(reading_status='czytane').count(),
    })


def api_manhwa_detail(request, pk):
    """Endpoint GET zwracający pojedynczy rekord Manhwa na podstawie klucza głównego pk."""
    try:
        # pobranie pojedynczego rekordu przez get()
        item = Manhwa.objects.get(pk=pk)
        return JsonResponse({'item': serialize_manhwa(item)})
    except Manhwa.DoesNotExist:
        return JsonResponse({'error': 'Nie znaleziono rekordu o podanym ID.'}, status=404)


# ==============================================================================
# [LAB 6 - ZADANIE 2 & 3] WIDOK DJANGO OBSŁUGUJĄCY HTTP POST (ENDPOINT API)
# - @require_POST ogranicza widok wyłącznie do metody HTTP POST (GET daje 405).
# - Ochrona CSRF NIE JEST wyłączana (brak @csrf_exempt) – Django wymaga nagłówka
#   X-CSRFToken zgodnego z tokenem w formularzu (w razie braku/błędu zwraca 403).
# ==============================================================================
@require_POST
def api_manhwa_create(request):
    """Endpoint POST /api/manhwa/dodaj/ – odbiera JSON, waliduje i zapisuje nową manhwę."""

    # [LAB 6 - KROK 1] Odczytanie surowej treści żądania z request.body i dekodowanie JSON
    try:
        data = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {'ok': False, 'error': 'Niepoprawny format JSON w treści żądania.'},
            status=400,
        )

    # Upewnienie się, że przesłany JSON jest obiektem (słownikiem klucz-wartość)
    if not isinstance(data, dict):
        return JsonResponse(
            {'ok': False, 'error': 'Oczekiwano obiektu JSON z polami modelu.'},
            status=400,
        )

    # [LAB 6 - ZADANIE 5: WALIDACJA BACKENDU]
    # Nie ufamy walidacji przeglądarki – wszystkie pola są sprawdzane po stronie Django.
    title = str(data.get('title', '')).strip()
    author = str(data.get('author', '')).strip()
    genre = str(data.get('genre', '')).strip()
    description = str(data.get('description', '')).strip()
    publisher = str(data.get('publisher', 'KakaoPage')).strip() or 'KakaoPage'
    reading_status = str(data.get('reading_status', 'planowane')).strip() or 'planowane'
    notes = str(data.get('notes', '')).strip()

    # 1. Sprawdzenie obecności i niepustości wymaganych pól modelu
    if not title:
        return JsonResponse({'ok': False, 'error': 'Pole „Tytuł manhwy” jest wymagane.'}, status=400)
    if not author:
        return JsonResponse({'ok': False, 'error': 'Pole „Autor / Twórca” jest wymagane.'}, status=400)
    if not genre:
        return JsonResponse({'ok': False, 'error': 'Pole „Gatunek” jest wymagane.'}, status=400)
    if not description:
        return JsonResponse({'ok': False, 'error': 'Pole „Opis fabuły” jest wymagane.'}, status=400)

    # 2. Sprawdzenie maksymalnych długości pól (zgodnie z definicją w models.py)
    if len(title) > 200:
        return JsonResponse({'ok': False, 'error': 'Tytuł może mieć maksymalnie 200 znaków.'}, status=400)
    if len(author) > 150:
        return JsonResponse({'ok': False, 'error': 'Nazwa autora może mieć maksymalnie 150 znaków.'}, status=400)
    if len(genre) > 100:
        return JsonResponse({'ok': False, 'error': 'Gatunek może mieć maksymalnie 100 znaków.'}, status=400)
    if len(publisher) > 120:
        return JsonResponse({'ok': False, 'error': 'Wydawca może mieć maksymalnie 120 znaków.'}, status=400)
    if len(description) < 5:
        return JsonResponse({'ok': False, 'error': 'Opis fabuły musi mieć co najmniej 5 znaków.'}, status=400)

    # 3. Walidacja pola słownikowego reading_status (musi być jedną z opcji STATUS_CHOICES)
    allowed_statuses = {choice[0] for choice in Manhwa.STATUS_CHOICES}
    if reading_status not in allowed_statuses:
        return JsonResponse({'ok': False, 'error': 'Wybrano niepoprawny status czytania.'}, status=400)

    # 4. Walidacja formatu i zakresu pól liczbowych (chapters_count, rating)
    try:
        chapters_count = int(data.get('chapters_count', 1))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Liczba rozdziałów musi być liczbą całkowitą.'}, status=400)
    if chapters_count < 1 or chapters_count > 10000:
        return JsonResponse({'ok': False, 'error': 'Liczba rozdziałów musi mieścić się w przedziale 1–10000.'}, status=400)

    try:
        rating = int(data.get('rating', 10))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Ocena musi być liczbą całkowitą od 1 do 10.'}, status=400)
    if rating < 1 or rating > 10:
        return JsonResponse({'ok': False, 'error': 'Ocena musi mieścić się w przedziale od 1 do 10.'}, status=400)

    # 5. Bezpieczna interpretacja flagi logicznej is_completed
    raw_completed = data.get('is_completed', False)
    if isinstance(raw_completed, bool):
        is_completed = raw_completed
    elif isinstance(raw_completed, str):
        is_completed = raw_completed.lower() in ('true', '1', 'on', 'yes')
    else:
        is_completed = bool(raw_completed)

    # 6. Sprawdzenie unikalności tytułu (pole title ma unique=True w modelu Manhwa)
    if Manhwa.objects.filter(title__iexact=title).exists():
        return JsonResponse(
            {'ok': False, 'error': f'Manhwa o tytule „{title}” już istnieje w katalogu.'},
            status=400,
        )

    # [LAB 6 - KROK 2] Utworzenie nowego rekordu w bazie danych przez Django ORM
    try:
        item = Manhwa.objects.create(
            title=title,
            author=author,
            genre=genre,
            publisher=publisher,
            reading_status=reading_status,
            description=description,
            notes=notes,
            chapters_count=chapters_count,
            rating=rating,
            is_completed=is_completed,
        )
    except IntegrityError:
        return JsonResponse(
            {'ok': False, 'error': 'Nie udało się zapisać rekordu – naruszenie unikalności danych.'},
            status=400,
        )

    # [LAB 6 - KROK 3] Zwrot odpowiedzi JSON (HTTP 201 Created) z utworzonym obiektem
    return JsonResponse(
        {
            'ok': True,
            'message': f'Pomyślnie dodano pozycję „{item.title}” do katalogu.',
            'id': item.id,
            'item': serialize_manhwa(item),
        },
        status=201,
    )

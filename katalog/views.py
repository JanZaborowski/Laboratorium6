import json
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from .models import Manhwa


def serialize_manhwa(item):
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
    items = Manhwa.objects.all().order_by('title')
    completed_items = Manhwa.objects.filter(is_completed=True)
    reading_items = Manhwa.objects.filter(reading_status='czytane')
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
    queryset = Manhwa.objects.all().order_by('-rating', 'title')

    status_param = request.GET.get('status')
    if status_param == 'completed':
        queryset = queryset.filter(is_completed=True)
    elif status_param == 'ongoing':
        queryset = queryset.filter(is_completed=False)

    reading_param = request.GET.get('reading_status')
    if reading_param and reading_param != 'all':
        queryset = queryset.filter(reading_status=reading_param)

    genre_param = request.GET.get('genre')
    if genre_param and genre_param != 'all':
        queryset = queryset.filter(genre=genre_param)

    publisher_param = request.GET.get('publisher')
    if publisher_param and publisher_param != 'all':
        queryset = queryset.filter(publisher=publisher_param)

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
    try:
        item = Manhwa.objects.get(pk=pk)
        return JsonResponse({'item': serialize_manhwa(item)})
    except Manhwa.DoesNotExist:
        return JsonResponse({'error': 'Nie znaleziono rekordu o podanym ID.'}, status=404)


# === PUNKT 2 (Zad. 2): Widok Django ograniczony do metody POST (@require_POST) ===
# === PUNKT 6 (Zad. 3 – CSRF): Brak @csrf_exempt – ochrona CSRF jest aktywna (odrzuca błędny token kodem 403) ===
@require_POST
def api_manhwa_create(request):

    # === PUNKT 2 (Zad. 2): Odczyt request.body i dekodowanie JSON ===
    try:
        data = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {'ok': False, 'error': 'Niepoprawny format JSON w treści żądania.'},
            status=400,
        )

    if not isinstance(data, dict):
        return JsonResponse(
            {'ok': False, 'error': 'Oczekiwano obiektu JSON z polami modelu.'},
            status=400,
        )

    # === PUNKT 4 (Zad. 2, 5): Walidacja po stronie backendu (wymagane pola, puste wartości, długości, format i zakres) ===
    title = str(data.get('title', '')).strip()
    author = str(data.get('author', '')).strip()
    genre = str(data.get('genre', '')).strip()
    description = str(data.get('description', '')).strip()
    publisher = str(data.get('publisher', 'KakaoPage')).strip() or 'KakaoPage'
    reading_status = str(data.get('reading_status', 'planowane')).strip() or 'planowane'
    notes = str(data.get('notes', '')).strip()

    if not title:
        return JsonResponse({'ok': False, 'error': 'Pole „Tytuł manhwy” jest wymagane.'}, status=400)
    if not author:
        return JsonResponse({'ok': False, 'error': 'Pole „Autor / Twórca” jest wymagane.'}, status=400)
    if not genre:
        return JsonResponse({'ok': False, 'error': 'Pole „Gatunek” jest wymagane.'}, status=400)
    if not description:
        return JsonResponse({'ok': False, 'error': 'Pole „Opis fabuły” jest wymagane.'}, status=400)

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

    allowed_statuses = {choice[0] for choice in Manhwa.STATUS_CHOICES}
    if reading_status not in allowed_statuses:
        return JsonResponse({'ok': False, 'error': 'Wybrano niepoprawny status czytania.'}, status=400)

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

    raw_completed = data.get('is_completed', False)
    if isinstance(raw_completed, bool):
        is_completed = raw_completed
    elif isinstance(raw_completed, str):
        is_completed = raw_completed.lower() in ('true', '1', 'on', 'yes')
    else:
        is_completed = bool(raw_completed)

    if Manhwa.objects.filter(title__iexact=title).exists():
        return JsonResponse(
            {'ok': False, 'error': f'Manhwa o tytule „{title}” już istnieje w katalogu.'},
            status=400,
        )

    # === PUNKT 2 (Zad. 2): Utworzenie rekordu przez ORM i zwrot JsonResponse (HTTP 201) ===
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

    return JsonResponse(
        {
            'ok': True,
            'message': f'Pomyślnie dodano pozycję „{item.title}” do katalogu.',
            'id': item.id,
            'item': serialize_manhwa(item),
        },
        status=201,
    )

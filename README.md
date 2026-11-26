# Katalog Manhw i Komiksów (Laboratorium 6)

Aplikacja w Django przechowująca katalog manhw i komiksów, rozbudowana o dodawanie nowych rekordów przez formularz HTML, JavaScript `fetch()` (JSON), ochronę CSRF oraz walidację po stronie backendu bez przeładowania strony.

## Uruchomienie lokalne

```bash
python manage.py migrate
python manage.py runserver
```

- Strona główna (formularz + katalog): `http://127.0.0.1:8000/`
- Endpoint GET (lista JSON): `http://127.0.0.1:8000/api/manhwa/`
- Endpoint POST (dodawanie JSON): `http://127.0.0.1:8000/api/manhwa/dodaj/`
- Panel administracyjny: `http://127.0.0.1:8000/admin/`

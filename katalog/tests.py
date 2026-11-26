import json
from datetime import date
from django.test import TestCase, Client
from django.urls import reverse
from .models import Manhwa


class ManhwaModelAndOrmTests(TestCase):
    def setUp(self):
        self.m1 = Manhwa.objects.create(
            title="Solo Leveling",
            author="Chugong",
            genre="Akcja",
            publisher="KakaoPage",
            reading_status="ukonczone",
            description="Opis 1",
            notes="Notatka 1",
            chapters_count=179,
            rating=10,
            is_completed=True,
            release_date=date(2018, 3, 4),
        )
        self.m2 = Manhwa.objects.create(
            title="Tower of God",
            author="SIU",
            genre="Fantasy",
            publisher="Naver Webtoon",
            reading_status="wstrzymane",
            description="Opis 2",
            notes="Notatka 2",
            chapters_count=615,
            rating=9,
            is_completed=False,
            release_date=date(2010, 6, 30),
        )
        self.m3 = Manhwa.objects.create(
            title="Eleceed",
            author="Son Jaeho",
            genre="Akcja",
            publisher="Naver Webtoon",
            reading_status="czytane",
            description="Opis 3",
            notes="Notatka 3",
            chapters_count=290,
            rating=10,
            is_completed=False,
            release_date=date(2018, 10, 2),
        )

    def test_str_representation(self):
        self.assertIn("Solo Leveling", str(self.m1))
        self.assertIn("Przeczytane", str(self.m1))

    def test_api_orm_filter_and_sort(self):
        response = self.client.get(reverse('katalog:api_manhwa_list'), {'status': 'completed'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['items'][0]['title'], "Solo Leveling")
        self.assertEqual(data['items'][0]['publisher'], "KakaoPage")

    def test_api_orm_limit(self):
        response = self.client.get(reverse('katalog:api_manhwa_list'), {'sort': 'title', 'limit': '2'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['count'], 2)
        self.assertEqual(data['items'][0]['title'], "Eleceed")

    def test_api_detail_single_record(self):
        response = self.client.get(reverse('katalog:api_manhwa_detail', args=[self.m2.id]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['item']['title'], "Tower of God")


# ==============================================================================
# [LAB 6 - ZADANIE 6] TESTY AUTOMATYCZNE ENDPOINTU POST API I OCHRONY CSRF
# ==============================================================================
class ManhwaApiPostTests(TestCase):
    def setUp(self):
        self.create_url = reverse('katalog:api_manhwa_create')
        self.existing = Manhwa.objects.create(
            title="Solo Leveling",
            author="Chugong",
            genre="Akcja",
            publisher="KakaoPage",
            reading_status="ukonczone",
            description="Łowca rangi E zdobywa tajemniczy system.",
            chapters_count=179,
            rating=10,
            is_completed=True,
        )

    def test_1_valid_post_creates_record(self):
        """Przypadek 1: Poprawne dane JSON -> rekord zostaje zapisany (HTTP 201)."""
        payload = {
            "title": "Omniscient Reader's Viewpoint",
            "author": "Sing Shong",
            "genre": "Fantasy",
            "publisher": "Naver Webtoon",
            "reading_status": "czytane",
            "chapters_count": 210,
            "rating": 10,
            "is_completed": False,
            "description": "Świat zmienia się w fabułę powieści, którą zna tylko jeden czytelnik.",
            "notes": "Bardzo wciągająca fabuła",
        }
        response = self.client.post(
            self.create_url,
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["item"]["title"], "Omniscient Reader's Viewpoint")
        self.assertTrue(Manhwa.objects.filter(title="Omniscient Reader's Viewpoint").exists())

    def test_2_missing_required_field_returns_400(self):
        """Przypadek 2: Brak wymaganego pola (tytuł) -> błąd walidacji backendu (HTTP 400)."""
        payload = {
            "title": "   ",
            "author": "Sing Shong",
            "genre": "Fantasy",
            "description": "Opis fabuły bez tytułu.",
        }
        response = self.client.post(
            self.create_url,
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["ok"])
        self.assertIn("Tytuł", data["error"])

    def test_3_invalid_json_returns_400(self):
        """Przypadek 3a: Niepoprawny JSON -> błąd dekodowania (HTTP 400)."""
        response = self.client.post(
            self.create_url,
            data="{niepoprawny json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["ok"])
        self.assertIn("JSON", data["error"])

    def test_3b_invalid_rating_and_duplicate_title_return_400(self):
        """Przypadek 3b: Błędny zakres oceny oraz duplikat tytułu -> HTTP 400."""
        bad_rating = {
            "title": "Nowa seria testowa",
            "author": "Autor Testowy",
            "genre": "Akcja",
            "rating": 99,
            "description": "Opis o poprawnej długości.",
        }
        res_rating = self.client.post(
            self.create_url,
            data=json.dumps(bad_rating),
            content_type="application/json",
        )
        self.assertEqual(res_rating.status_code, 400)
        self.assertFalse(res_rating.json()["ok"])

        duplicate = {
            "title": "Solo Leveling",
            "author": "Chugong",
            "genre": "Akcja",
            "rating": 9,
            "description": "Duplikat istniejącego tytułu.",
        }
        res_dup = self.client.post(
            self.create_url,
            data=json.dumps(duplicate),
            content_type="application/json",
        )
        self.assertEqual(res_dup.status_code, 400)
        self.assertFalse(res_dup.json()["ok"])

    def test_4_missing_or_invalid_csrf_rejected_with_403(self):
        """Przypadek 4: Brak lub błędny token CSRF -> Django odrzuca żądanie (HTTP 403)."""
        csrf_client = Client(enforce_csrf_checks=True)
        payload = {
            "title": "Próba bez CSRF",
            "author": "Tester",
            "genre": "Akcja",
            "description": "To żądanie powinno zostać odrzucone przez CSRF.",
        }
        # Brak tokenu CSRF
        res_no_csrf = csrf_client.post(
            self.create_url,
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res_no_csrf.status_code, 403)

        # Błędny token CSRF w nagłówku X-CSRFToken
        res_bad_csrf = csrf_client.post(
            self.create_url,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN="niepoprawny-token-csrf-12345",
        )
        self.assertEqual(res_bad_csrf.status_code, 403)
        self.assertFalse(Manhwa.objects.filter(title="Próba bez CSRF").exists())

    def test_get_method_not_allowed_405(self):
        """Weryfikacja dekoratora @require_POST: metoda GET zwraca HTTP 405."""
        response = self.client.get(self.create_url)
        self.assertEqual(response.status_code, 405)

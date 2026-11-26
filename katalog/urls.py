from django.urls import path
from . import views

app_name = 'katalog'

urlpatterns = [
    path('', views.index, name='index'),
    path('api/manhwa/', views.api_manhwa_list, name='api_manhwa_list'),
    path('api/manhwa/<int:pk>/', views.api_manhwa_detail, name='api_manhwa_detail'),
    path('api/obiekty/', views.api_manhwa_list, name='api_obiekty'),

    # === PUNKT 2 (Zad. 2): Rejestracja adresu endpointu POST API w urls.py ===
    path('api/manhwa/dodaj/', views.api_manhwa_create, name='api_manhwa_create'),
    path('api/obiekty/dodaj/', views.api_manhwa_create, name='api_obiekty_dodaj'),
]

from django.urls import path
from . import views

app_name = 'katalog'

urlpatterns = [
    path('', views.index, name='index'),
    # Endpointy GET (Laboratorium 5)
    path('api/manhwa/', views.api_manhwa_list, name='api_manhwa_list'),
    path('api/manhwa/<int:pk>/', views.api_manhwa_detail, name='api_manhwa_detail'),
    path('api/obiekty/', views.api_manhwa_list, name='api_obiekty'),

    # [LAB 6 - ZADANIE 2] Endpoint POST API do dodawania nowych rekordów przez fetch()
    path('api/manhwa/dodaj/', views.api_manhwa_create, name='api_manhwa_create'),
    path('api/obiekty/dodaj/', views.api_manhwa_create, name='api_obiekty_dodaj'),
]

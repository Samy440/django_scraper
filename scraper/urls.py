"""
URLs pour l'application scraper
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('start-scraping/', views.start_scraping, name='start_scraping'),
    path('check-status/<int:session_id>/', views.check_status, name='check_status'),
    path('download/<int:session_id>/', views.download_excel, name='download_excel'),
    path('session/<int:session_id>/', views.session_detail, name='session_detail'),
]

